from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.api.deps import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "loadmate-api",
        "version": "1.0.0"
    }


@router.get("/health/ready")
def readiness_check(db: Session = Depends(get_db)):
    """Verifies live MySQL database connectivity."""
    try:
        db.execute(text("SELECT 1"))
        return {
            "status": "ready",
            "service": "loadmate-api",
            "database": "connected"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "DATABASE_UNAVAILABLE", "message": "Database ping failed", "details": {"error": str(e)}}
        )
