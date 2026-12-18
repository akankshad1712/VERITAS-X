from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Alert, InvestigationCase
from app.services.audit import append_event

ALLOWED = {
    "NEW": {"ASSIGNED", "CLOSED"},
    "ASSIGNED": {"IN_REVIEW", "CLOSED"},
    "IN_REVIEW": {"ESCALATED", "RESOLVED", "CLOSED"},
    "ESCALATED": {"IN_REVIEW", "RESOLVED", "CLOSED"},
    "RESOLVED": {"CLOSED"},
    "CLOSED": set(),
}


def create_cases_for_unassigned_alerts(db: Session) -> int:
    alerts = db.scalars(select(Alert).order_by(Alert.id.asc())).all()
    created = 0
    for alert in alerts:
        exists = db.scalar(
            select(InvestigationCase).where(InvestigationCase.alert_id == alert.id)
        )
        if not exists:
            case = InvestigationCase(alert_id=alert.id)
            db.add(case)
            db.flush()
            append_event(db, "CASE_CREATED", "case", case.id, {"alert_id": alert.id})
            created += 1
    db.commit()
    return created


def update_case(db: Session, case_id: int, status: str, owner: str | None,
                resolution_note: str | None) -> InvestigationCase:
    case = db.get(InvestigationCase, case_id)
    if not case:
        raise LookupError("case not found")
    status = status.upper()
    if status != case.status and status not in ALLOWED.get(case.status, set()):
        raise ValueError(f"invalid transition: {case.status} -> {status}")
    old_status = case.status
    case.status = status
    if owner is not None:
        case.owner = owner
    if resolution_note is not None:
        case.resolution_note = resolution_note
    case.updated_at = datetime.now(timezone.utc)
    append_event(db, "CASE_UPDATED", "case", case.id,
                 {"from": old_status, "to": status, "owner": case.owner})
    db.commit()
    db.refresh(case)
    return case
