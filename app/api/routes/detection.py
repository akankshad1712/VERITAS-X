from fastapi import APIRouter

from app.api.deps import Authenticated, DbSession
from app.services.detection import run_detection
from app.services.investigations import create_cases_for_unassigned_alerts

router = APIRouter(prefix="/api/v1/detection", tags=["detection"])


@router.post("/run")
def detect(db: DbSession, _: Authenticated):
    result = run_detection(db)
    result["cases_created"] = create_cases_for_unassigned_alerts(db)
    return result
