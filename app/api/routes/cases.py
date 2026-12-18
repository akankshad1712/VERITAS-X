from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.deps import Authenticated, DbSession
from app.models.entities import InvestigationCase
from app.schemas.transaction import CaseUpdate
from app.services.investigations import create_cases_for_unassigned_alerts, update_case

router = APIRouter(prefix="/api/v1/cases", tags=["investigations"])


@router.post("/sync")
def sync_cases(db: DbSession, _: Authenticated):
    return {"created": create_cases_for_unassigned_alerts(db)}


@router.get("")
def list_cases(db: DbSession, _: Authenticated):
    rows = db.scalars(select(InvestigationCase).order_by(InvestigationCase.id.desc())).all()
    return [
        {
            "id": c.id,
            "alert_id": c.alert_id,
            "owner": c.owner,
            "status": c.status,
            "resolution_note": c.resolution_note,
        }
        for c in rows
    ]


@router.patch("/{case_id}")
def patch_case(case_id: int, payload: CaseUpdate, db: DbSession, _: Authenticated):
    try:
        case = update_case(db, case_id, payload.status, payload.owner, payload.resolution_note)
        return {"id": case.id, "status": case.status, "owner": case.owner}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
