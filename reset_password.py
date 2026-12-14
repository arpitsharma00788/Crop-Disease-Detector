import hashlib
import secrets
import sqlite3

conn = sqlite3.connect("app.db")
users = conn.execute("SELECT id, name, email FROM users ORDER BY id").fetchall()
print("Users (the first one is the admin):")
for u in users:
    print("  %d  %s  %s" % u)

email = input("\nEmail of the account to reset: ").strip().lower()
new = input("New password (8+ characters, a letter and a number): ")
if len(new) < 8 or not any(c.isalpha() for c in new) or not any(c.isdigit() for c in new):
    raise SystemExit("Password is too weak, nothing changed.")

row = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
if not row:
    raise SystemExit("Email not found, nothing changed.")

salt = secrets.token_hex(8)
pw = hashlib.pbkdf2_hmac("sha256", new.encode(), salt.encode(), 100000).hex()
conn.execute("UPDATE users SET password=?, salt=? WHERE id=?", (pw, salt, row[0]))
conn.execute("DELETE FROM tokens WHERE user_id=?", (row[0],))
conn.commit()
print("Done. Now login with the new password.")