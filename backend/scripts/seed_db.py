import sys
from pathlib import Path

# Ensure backend root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database.base import Base
from app.database.session import SessionLocal, engine
import app.models  # noqa: F401
from app.services.seed_service import seed_platform


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        result = seed_platform(db)
        print("FraudShield Seed Result:", result)
    finally:
        db.close()


if __name__ == "__main__":
    main()
