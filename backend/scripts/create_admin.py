import sys
from pathlib import Path

# Add the backend directory to Python's module search path.
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from getpass import getpass

from app.database.connection import SessionLocal
from app.models.user import User
from app.core.security import hash_password

print("=== INITIAL ADMINISTRATOR SETUP ===")

email = input("Administrator email: ").strip().lower()

if "@" not in email or len(email) > 320:
    raise SystemExit("Invalid email address.")

password = getpass("Enter administrator password (hidden): ")
confirm = getpass("Confirm administrator password (hidden): ")

if password != confirm:
    raise SystemExit("Passwords do not match.")

if len(password) < 12:
    raise SystemExit("Password must contain at least 12 characters.")

if len(password.encode("utf-8")) > 72:
    raise SystemExit("Password exceeds bcrypt's 72-byte limit.")

db = SessionLocal()

try:
    if db.query(User).filter(User.role == "admin").first():
        raise SystemExit("An administrator already exists. No account created.")

    if db.query(User).filter(User.email == email).first():
        raise SystemExit("This email is already registered. No account created.")

    admin = User(
        email=email,
        password_hash=hash_password(password),
        role="admin",
        is_active=True,
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    print("\nAdministrator created successfully.")
    print("User ID:", admin.id)
    print("Email:", admin.email)
    print("Role:", admin.role)
    print("Active:", admin.is_active)

except Exception:
    db.rollback()
    raise

finally:
    db.close()
    password = None
    confirm = None
