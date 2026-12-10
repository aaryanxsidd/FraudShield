from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db, get_pool_status
from app.models.fraud import ModelVersion

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    active_model = db.query(ModelVersion).filter(ModelVersion.is_active.is_(True)).first()
    return {
        "status": "healthy" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": {
            "connected": db_ok,
            "pool": get_pool_status(),
        },
        "ml_model": {
            "loaded": active_model is not None,
            "active_version": active_model.version if active_model else None,
        },
    }
