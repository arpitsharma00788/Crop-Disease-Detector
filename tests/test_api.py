import glob
import os
import sys
import uuid

# the tests use their own database, so your real data is not touched
os.environ["CROP_DB"] = "test_app.db"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
if os.path.exists("test_app.db"):
    os.remove("test_app.db")

import io  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

import main  # noqa: E402

client = TestClient(main.app)
PW = "Test1234"


def make_user(password=PW):
    email = "t%s@test.com" % uuid.uuid4().hex[:8]
    r = client.post("/signup", json={"name": "Tester", "email": email, "password": password})
    assert r.status_code == 200
    token = client.post("/login", json={"email": email, "password": password}).json()["token"]
    return email, {"Authorization": "Bearer " + token}


def jpeg_bytes(img):
    buf = io.BytesIO()
    img.save(buf, "JPEG")
    return buf.getvalue()


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_weak_password_is_rejected():
    r = client.post("/signup", json={"name": "A", "email": "a@test.com", "password": "abc"})
    assert r.status_code == 400


def test_duplicate_email_is_rejected():
    email, _ = make_user()
    r = client.post("/signup", json={"name": "B", "email": email, "password": PW})
    assert r.status_code == 400


def test_wrong_password_gives_401():
    email, _ = make_user()
    r = client.post("/login", json={"email": email, "password": "Wrong1234"})
    assert r.status_code == 401


def test_protected_endpoint_needs_token():
    assert client.get("/history").status_code == 401
    assert client.post("/predict", files={"file": ("a.jpg", b"x", "image/jpeg")}).status_code == 401


def test_logout_invalidates_token():
    _, headers = make_user()
    assert client.get("/me", headers=headers).status_code == 200
    client.post("/logout", headers=headers)
    assert client.get("/me", headers=headers).status_code == 401


def test_change_password():
    email, headers = make_user()
    r = client.post("/change-password", json={"old": PW, "new": "NewPass123"}, headers=headers)
    assert r.status_code == 200
    assert client.post("/login", json={"email": email, "password": "NewPass123"}).status_code == 200


def test_non_leaf_image_is_rejected():
    _, headers = make_user()
    blank = jpeg_bytes(Image.new("RGB", (200, 200), (240, 240, 240)))
    r = client.post("/predict", files={"file": ("blank.jpg", blank, "image/jpeg")}, headers=headers)
    assert r.status_code == 200
    assert r.json()["rejected"] is True


def test_leaf_prediction_and_history():
    files = glob.glob("PlantVillage/train/Tomato___healthy/*")
    if not files:
        pytest.skip("sample leaf folder not found")
    _, headers = make_user()
    with open(files[0], "rb") as f:
        r = client.post("/predict", files={"file": ("leaf.jpg", f.read(), "image/jpeg")},
                        data={"note": "Field 1"}, headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert "disease" in body and 0 < body["confidence"] <= 100
    hist = client.get("/history", headers=headers).json()
    assert len(hist) == 1 and hist[0]["note"] == "Field 1"
    assert client.get("/stats", headers=headers).json()["total"] == 1