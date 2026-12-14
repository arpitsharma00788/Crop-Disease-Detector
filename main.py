import csv
import hashlib
import io
import json
import os
import re
import secrets
import sqlite3
import time

import matplotlib
import numpy as np
import tensorflow as tf
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel

from disease_info import get_info

app = FastAPI(title="Crop Disease Detector API")
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

DB_PATH = os.environ.get("CROP_DB", "app.db")
TOKEN_DAYS = 7                    # login token is valid for 7 days
MAX_FAILS, LOCK_SECONDS = 5, 600  # 5 wrong passwords -> locked for 10 minutes
FAILS = {}                        # email -> times of wrong password attempts
MODEL_STATS = {"overall_accuracy": 96.05, "v1": 95.10, "v3": 95.95, "val_images": 8688}

model = tf.keras.models.load_model("crop_model.keras")
model_b = tf.keras.models.load_model("crop_model_v3.keras")
W1 = 0.7           # weight of model v1 in the ensemble
REJECT_BELOW = 30  # confidence (%) below this: image is not accepted
WARN_BELOW = 60    # confidence (%) below this: low confidence warning

with open("class_names.json") as f:
    class_names = json.load(f)

# ---------- "Is this a leaf?" checks ----------
OOD_MULT = 1.0  # make it bigger (for example 1.5) if real leaf photos get rejected
ood = dict(np.load("ood.npz")) if os.path.exists("ood.npz") else None


def plant_fraction(img):
    # share of green / yellow-green pixels (leaves are mostly this colour)
    a = np.asarray(img.resize((128, 128)), dtype="int16")
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return float(((g > b + 15) & (g * 100 > r * 85)).mean())


def leaf_distance(x):
    # distance of the image features from normal leaf images (Mahalanobis)
    lys = [l for l in model.layers if not isinstance(l, tf.keras.layers.InputLayer)]
    f = tf.reduce_mean(lys[1](lys[0](tf.convert_to_tensor(x))), axis=(1, 2)).numpy()[0]
    d = f - ood["mu"]
    return float(d @ ood["prec"] @ d)


def pretty(raw):
    return raw.replace("___", " - ").replace("_", " ")


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


with db() as c:
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT,
        email TEXT UNIQUE, password TEXT, salt TEXT)""")
    c.execute("CREATE TABLE IF NOT EXISTS tokens(token TEXT PRIMARY KEY, user_id INTEGER)")
    c.execute("""CREATE TABLE IF NOT EXISTS predictions(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, image TEXT,
        disease TEXT, confidence REAL, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS reminders(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, pred_id INTEGER,
        due TEXT, done INTEGER DEFAULT 0)""")
    for sql in ("ALTER TABLE predictions ADD COLUMN feedback INTEGER",
                "ALTER TABLE predictions ADD COLUMN note TEXT",
                "ALTER TABLE tokens ADD COLUMN created TEXT"):
        try:
            c.execute(sql)
        except sqlite3.OperationalError:
            pass  # column already exists
    c.execute("UPDATE tokens SET created = datetime('now') WHERE created IS NULL")


def hash_pw(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100000).hex()


def check_password(pw):
    if len(pw) < 8 or not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        raise HTTPException(400, "Password must have at least 8 characters, a letter and a number")


bearer = HTTPBearer(auto_error=False)


def current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    if not creds:
        raise HTTPException(401, "Please login first")
    with db() as c:
        row = c.execute("SELECT user_id FROM tokens WHERE token=? AND created > datetime('now', ?)",
                        (creds.credentials.strip(), "-%d day" % TOKEN_DAYS)).fetchone()
    if not row:
        raise HTTPException(401, "Session expired, please login again")
    return row["user_id"]


def is_admin(uid):
    # the first registered user is the admin
    with db() as c:
        row = c.execute("SELECT MIN(id) AS m FROM users").fetchone()
    return row["m"] == uid


# ---------- Grad-CAM (shows where the AI looked) ----------
def make_gradcam(x, class_idx):
    lys = [l for l in model.layers if not isinstance(l, tf.keras.layers.InputLayer)]
    rescale, base, head = lys[0], lys[1], lys[2:]
    xt = tf.convert_to_tensor(x)
    with tf.GradientTape() as tape:
        conv = base(rescale(xt))
        tape.watch(conv)
        y = conv
        for l in head:
            y = l(y)
        score = y[:, class_idx]
    grads = tape.gradient(score, conv)
    weights = tf.reduce_mean(grads, axis=(1, 2))
    cam = tf.reduce_sum(conv * weights[:, None, None, :], axis=-1)[0]
    cam = tf.nn.relu(cam).numpy()
    return cam / (cam.max() + 1e-8)


def save_heatmap(img, cam, path):
    cam_img = Image.fromarray(np.uint8(255 * cam)).resize(img.size, Image.BILINEAR)
    heat = (matplotlib.colormaps["jet"](np.array(cam_img) / 255.0)[:, :, :3] * 255).astype("uint8")
    Image.blend(img, Image.fromarray(heat), 0.45).save(path)


class SignupIn(BaseModel):
    name: str
    email: str
    password: str


class LoginIn(BaseModel):
    email: str
    password: str


class FeedbackIn(BaseModel):
    id: int
    correct: bool


class PasswordIn(BaseModel):
    old: str
    new: str


@app.get("/")
def home():
    return FileResponse("frontend/index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/model-info")
def model_info():
    return {**MODEL_STATS, "classes": len(class_names), "w1": W1}


# ---------- Accounts ----------
@app.post("/signup")
def signup(d: SignupIn):
    if not d.name.strip():
        raise HTTPException(400, "Please enter your name")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", d.email.strip()):
        raise HTTPException(400, "Please enter a valid email")
    check_password(d.password)
    salt = secrets.token_hex(8)
    try:
        with db() as c:
            c.execute("INSERT INTO users(name,email,password,salt) VALUES(?,?,?,?)",
                      (d.name.strip(), d.email.strip().lower(), hash_pw(d.password, salt), salt))
    except sqlite3.IntegrityError:
        raise HTTPException(400, "Email already registered")
    return {"message": "Signup successful"}


@app.post("/login")
def login(d: LoginIn):
    email = d.email.strip().lower()
    now = time.time()
    recent = [t for t in FAILS.get(email, []) if now - t < LOCK_SECONDS]
    if len(recent) >= MAX_FAILS:
        raise HTTPException(429, "Too many wrong attempts. Please try again after 10 minutes")
    with db() as c:
        u = c.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if not u or u["password"] != hash_pw(d.password, u["salt"]):
            recent.append(now)
            FAILS[email] = recent
            raise HTTPException(401, "Wrong email or password")
        FAILS.pop(email, None)
        token = secrets.token_hex(16)
        c.execute("INSERT INTO tokens(token,user_id,created) VALUES(?,?,datetime('now'))",
                  (token, u["id"]))
    return {"token": token, "name": u["name"]}


@app.post("/logout")
def logout(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    if creds:
        with db() as c:
            c.execute("DELETE FROM tokens WHERE token=?", (creds.credentials.strip(),))
    return {"ok": True}


@app.get("/me")
def me(uid: int = Depends(current_user)):
    with db() as c:
        u = c.execute("SELECT name, email FROM users WHERE id=?", (uid,)).fetchone()
    return {"name": u["name"], "email": u["email"], "admin": is_admin(uid)}


@app.post("/change-password")
def change_password(d: PasswordIn, uid: int = Depends(current_user),
                    creds: HTTPAuthorizationCredentials = Depends(bearer)):
    with db() as c:
        u = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if u["password"] != hash_pw(d.old, u["salt"]):
            raise HTTPException(400, "Old password is wrong")
        check_password(d.new)
        salt = secrets.token_hex(8)
        c.execute("UPDATE users SET password=?, salt=? WHERE id=?",
                  (hash_pw(d.new, salt), salt, uid))
        c.execute("DELETE FROM tokens WHERE user_id=? AND token<>?",
                  (uid, creds.credentials.strip()))
    return {"changed": True}


# ---------- Prediction ----------
@app.post("/predict")
async def predict(file: UploadFile = File(...), note: str = Form(""),
                  uid: int = Depends(current_user)):
    try:
        img = Image.open(io.BytesIO(await file.read())).convert("RGB")
    except Exception:
        raise HTTPException(400, "Please upload a valid image file")

    x = np.expand_dims(np.array(img.resize((128, 128)), dtype="float32"), 0)

    # leaf checks: enough leaf colour, and features look like normal leaf images
    frac = plant_fraction(img)
    dist = leaf_distance(x) if ood is not None else 0.0
    limit = float(ood["thr"]) * OOD_MULT if ood is not None else 1e18
    print("leaf check -> green share: %.2f, distance: %.0f, limit: %.0f" % (frac, dist, limit))
    if frac < 0.04 or dist > limit:
        return {"rejected": True, "reason": "not_leaf"}

    probs = (W1 * model.predict(x, verbose=0)[0]
             + (1 - W1) * model_b.predict(x, verbose=0)[0])
    top = np.argsort(probs)[::-1][:3]
    best = int(top[0])
    conf = float(probs[best]) * 100
    top3 = [{"label": pretty(class_names[int(i)]),
             "confidence": round(float(probs[i]) * 100, 1)} for i in top]

    if conf < REJECT_BELOW:  # model is not sure at all
        return {"rejected": True, "reason": "unclear"}

    path = f"uploads/{int(time.time())}_{secrets.token_hex(3)}.jpg"
    img.save(path)
    label = pretty(class_names[best])
    with db() as c:
        cur = c.execute("""INSERT INTO predictions(user_id,image,disease,confidence,note)
                           VALUES(?,?,?,?,?)""",
                        (uid, path, label, conf, note.strip()[:120]))
        pid = cur.lastrowid

    cam_url = None
    try:
        cam = make_gradcam(x, best)
        cam_path = path.replace(".jpg", "_cam.jpg")
        save_heatmap(img, cam, cam_path)
        cam_url = "/" + cam_path
    except Exception as e:
        print("Grad-CAM failed:", e)

    return {
        "id": pid,
        "disease": label,
        "raw_label": class_names[best],
        "confidence": round(conf, 1),
        "low_confidence": conf < WARN_BELOW,
        "heatmap": cam_url,
        "info": get_info(class_names[best]),
        "top3": top3,
    }


@app.get("/history")
def history(uid: int = Depends(current_user)):
    with db() as c:
        rows = c.execute("SELECT * FROM predictions WHERE user_id=? ORDER BY id DESC",
                         (uid,)).fetchall()
    return [dict(r) for r in rows]


@app.delete("/history/{pid}")
def delete_history(pid: int, uid: int = Depends(current_user)):
    with db() as c:
        r = c.execute("SELECT image FROM predictions WHERE id=? AND user_id=?",
                      (pid, uid)).fetchone()
        if not r:
            raise HTTPException(404, "Record not found")
        c.execute("DELETE FROM predictions WHERE id=?", (pid,))
        c.execute("DELETE FROM reminders WHERE pred_id=?", (pid,))
    for p in (r["image"], r["image"].replace(".jpg", "_cam.jpg")):
        if os.path.exists(p):
            os.remove(p)
    return {"deleted": True}


@app.post("/feedback")
def feedback(d: FeedbackIn, uid: int = Depends(current_user)):
    with db() as c:
        cur = c.execute("UPDATE predictions SET feedback=? WHERE id=? AND user_id=?",
                        (1 if d.correct else 0, d.id, uid))
    if cur.rowcount == 0:
        raise HTTPException(404, "Record not found")
    return {"saved": True}


@app.get("/export.csv")
def export_csv(uid: int = Depends(current_user)):
    with db() as c:
        rows = c.execute("""SELECT id, created, disease, confidence, feedback, note
                            FROM predictions WHERE user_id=? ORDER BY id DESC""",
                         (uid,)).fetchall()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "date_utc", "disease", "confidence_percent", "feedback", "note"])
    for r in rows:
        fb = "" if r["feedback"] is None else ("correct" if r["feedback"] == 1 else "wrong")
        w.writerow([r["id"], r["created"], r["disease"], round(r["confidence"], 1), fb,
                    r["note"] or ""])
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="crop_history.csv"'})


# ---------- Reminders ----------
@app.post("/reminder/{pid}")
def add_reminder(pid: int, uid: int = Depends(current_user)):
    with db() as c:
        if not c.execute("SELECT 1 FROM predictions WHERE id=? AND user_id=?",
                         (pid, uid)).fetchone():
            raise HTTPException(404, "Record not found")
        c.execute("INSERT INTO reminders(user_id,pred_id,due) VALUES(?,?,date('now','+7 day'))",
                  (uid, pid))
        due = c.execute("SELECT date('now','+7 day') AS d").fetchone()["d"]
    return {"due": due}


@app.get("/reminders")
def reminders(uid: int = Depends(current_user)):
    with db() as c:
        rows = c.execute("""SELECT r.id, r.due, p.disease FROM reminders r
                            JOIN predictions p ON p.id = r.pred_id
                            WHERE r.user_id=? AND r.done=0 ORDER BY r.due""",
                         (uid,)).fetchall()
    return [dict(r) for r in rows]


@app.post("/reminders/{rid}/done")
def reminder_done(rid: int, uid: int = Depends(current_user)):
    with db() as c:
        c.execute("UPDATE reminders SET done=1 WHERE id=? AND user_id=?", (rid, uid))
    return {"done": True}


# ---------- Disease library (public) ----------
@app.get("/diseases")
def diseases():
    out = []
    for raw in class_names:
        crop, _, name = raw.partition("___")
        out.append({"crop": crop.replace("_", " "),
                    "name": (name or raw).replace("_", " "),
                    "info": get_info(raw)})
    return sorted(out, key=lambda d: (d["crop"], d["name"]))


# ---------- Dashboard stats ----------
@app.get("/stats")
def stats(uid: int = Depends(current_user)):
    with db() as c:
        rows = c.execute("SELECT disease, confidence, created, feedback FROM predictions WHERE user_id=?",
                         (uid,)).fetchall()
    total = len(rows)
    healthy = sum(1 for r in rows if "healthy" in r["disease"].lower())
    counts, days = {}, {}
    for r in rows:
        counts[r["disease"]] = counts.get(r["disease"], 0) + 1
        d = str(r["created"])[:10]
        days[d] = days.get(d, 0) + 1
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:5]
    avg = round(sum(r["confidence"] for r in rows) / total, 1) if total else 0
    rated = [r for r in rows if r["feedback"] is not None]
    return {
        "total": total, "healthy": healthy, "diseased": total - healthy,
        "avg_confidence": avg,
        "rated": len(rated), "correct": sum(1 for r in rated if r["feedback"] == 1),
        "top": [{"label": k, "count": v} for k, v in top],
        "daily": [{"day": k, "count": v} for k, v in sorted(days.items())[-7:]],
    }


# ---------- Admin ----------
@app.get("/admin/stats")
def admin_stats(uid: int = Depends(current_user)):
    if not is_admin(uid):
        raise HTTPException(403, "Admin only")
    with db() as c:
        users = c.execute("""SELECT u.name, u.email, COUNT(p.id) AS scans
                             FROM users u LEFT JOIN predictions p ON p.user_id = u.id
                             GROUP BY u.id ORDER BY scans DESC""").fetchall()
        top = c.execute("""SELECT disease, COUNT(*) AS n FROM predictions
                           GROUP BY disease ORDER BY n DESC LIMIT 5""").fetchall()
        tot = c.execute("""SELECT COUNT(*) AS n,
                           SUM(CASE WHEN feedback IS NOT NULL THEN 1 ELSE 0 END) AS rated,
                           SUM(CASE WHEN feedback = 1 THEN 1 ELSE 0 END) AS ok
                           FROM predictions""").fetchone()
    return {"users": [dict(u) for u in users], "top": [dict(t) for t in top],
            "total_scans": tot["n"], "rated": tot["rated"] or 0, "correct": tot["ok"] or 0}


# ---------- PDF report ----------
@app.get("/report/{pid}")
def report(pid: int, uid: int = Depends(current_user)):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader, simpleSplit
    from reportlab.pdfgen import canvas

    with db() as c:
        r = c.execute("""SELECT p.*, u.name AS uname FROM predictions p
                         JOIN users u ON u.id = p.user_id
                         WHERE p.id=? AND p.user_id=?""", (pid, uid)).fetchone()
    if not r:
        raise HTTPException(404, "Report not found")

    clean = lambda s: str(s).encode("latin-1", "replace").decode("latin-1")
    info = get_info(r["disease"])["en"]
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A4)
    W, H = A4

    pdf.setFillColorRGB(0.12, 0.30, 0.17)
    pdf.rect(0, H - 70, W, 70, fill=1, stroke=0)
    pdf.setFillColorRGB(1, 1, 1)
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(40, H - 45, "Crop Disease Detection Report")

    pdf.setFillColorRGB(0, 0, 0)
    pdf.setFont("Helvetica", 11)
    y = H - 100
    pdf.drawString(40, y, "Name: " + clean(r["uname"]))
    y -= 18
    pdf.drawString(40, y, "Date: " + str(r["created"]) + " (UTC)")
    y -= 22
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(40, y, "Result: " + clean(r["disease"]))
    y -= 20
    pdf.setFont("Helvetica", 12)
    pdf.drawString(40, y, "Confidence: %.1f%%" % r["confidence"])
    y -= 20
    if r["note"]:
        pdf.setFont("Helvetica", 11)
        pdf.drawString(40, y, "Note: " + clean(r["note"]))
        y -= 20

    def draw_img(path, x):
        if os.path.exists(path):
            pdf.drawImage(ImageReader(path), x, y - 180, width=240, height=180,
                          preserveAspectRatio=True, anchor="c")

    draw_img(r["image"], 40)
    draw_img(r["image"].replace(".jpg", "_cam.jpg"), 310)
    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(40, y - 192, "Uploaded leaf photo")
    pdf.drawString(310, y - 192, "AI focus (red = area used for the decision)")
    y -= 225

    for title, key in [("Type", "type"), ("Symptoms", "symptoms"), ("Cause", "cause"),
                       ("Chemical treatment", "chemical"), ("Organic treatment", "organic"),
                       ("Prevention", "prevention")]:
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(40, y, title + ":")
        y -= 15
        pdf.setFont("Helvetica", 10.5)
        for line in simpleSplit(info[key], "Helvetica", 10.5, W - 80):
            pdf.drawString(40, y, line)
            y -= 14
        y -= 6

    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(40, 40, "General advice only. Follow the label dose and consult a local agriculture officer.")
    pdf.save()
    return Response(buf.getvalue(), media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="crop_report_%d.pdf"' % pid})