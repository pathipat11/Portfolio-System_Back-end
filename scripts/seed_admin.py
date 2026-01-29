import sys, os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

load_dotenv(BASE_DIR / ".env")

from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User
from app.models.enums import GlobalRole

ADMIN_EMAIL = os.getenv("SEED_ADMIN_EMAIL", "")
ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "")
ADMIN_FULL_NAME = os.getenv("SEED_ADMIN_FULL_NAME", "")

if not ADMIN_EMAIL or not ADMIN_PASSWORD:
    raise SystemExit(
        "❌ SEED_ADMIN_EMAIL and SEED_ADMIN_PASSWORD must be set and non-empty"
    )

if "@" not in ADMIN_EMAIL:
    raise SystemExit("❌ SEED_ADMIN_EMAIL is invalid")

def main():
    db: Session = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == ADMIN_EMAIL).first()
        
        
        if admin:
            print(f"✅ Admin already exists: {ADMIN_EMAIL}")
            return

        admin = User(
            email=ADMIN_EMAIL,
            password_hash=hash_password(ADMIN_PASSWORD),
            full_name=ADMIN_FULL_NAME,
            global_role=GlobalRole.admin,
            is_active=True,
        )
        db.add(admin)
        db.commit()

        print("🎉 Admin user created successfully")
        print(f"   Email: {ADMIN_EMAIL}")
        print(f"   Password: {ADMIN_PASSWORD}")
        print("⚠️  อย่าลืมเปลี่ยนรหัสผ่านหลังจาก login ครั้งแรก!")

    finally:
        db.close()


if __name__ == "__main__":
    main()
