import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import AuditEvent

GENESIS_HASH = "0" * 64


def _canonical(value: dict) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def append_event(
    db: Session, event_type: str, entity_type: str, entity_id: str, payload: dict
) -> AuditEvent:
    previous = db.scalar(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(1))
    previous_hash = previous.event_hash if previous else GENESIS_HASH
    created_at = datetime.now(timezone.utc)
    body = {
        "event_type": event_type,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "payload": payload,
        "previous_hash": previous_hash,
        "created_at": created_at.isoformat(),
    }
    event_hash = hashlib.sha256(_canonical(body).encode()).hexdigest()
    event = AuditEvent(
        event_type=event_type,
        entity_type=entity_type,
        entity_id=str(entity_id),
        payload=payload,
        previous_hash=previous_hash,
        event_hash=event_hash,
        created_at=created_at,
    )
    db.add(event)
    db.flush()
    return event


def verify_chain(db: Session) -> dict:
    events = db.scalars(select(AuditEvent).order_by(AuditEvent.id.asc())).all()
    expected_previous = GENESIS_HASH
    for event in events:
        body = {
            "event_type": event.event_type,
            "entity_type": event.entity_type,
            "entity_id": event.entity_id,
            "payload": event.payload,
            "previous_hash": event.previous_hash,
            "created_at": event.created_at.isoformat(),
        }
        calculated = hashlib.sha256(_canonical(body).encode()).hexdigest()
        if event.previous_hash != expected_previous or event.event_hash != calculated:
            return {"valid": False, "checked_events": len(events), "failed_event_id": event.id}
        expected_previous = event.event_hash
    return {"valid": True, "checked_events": len(events), "failed_event_id": None}
