from fastapi import APIRouter
from sqlalchemy import text

from app.api.deps import DbSession

router = APIRouter(tags=["health"])


@router.get("/health/live")
def liveness():
    return {"status": "UP"}


@router.get("/health/ready")
def readiness(db: DbSession):
    db.execute(text("SELECT 1"))
    return {"status": "READY", "database": "reachable"}
