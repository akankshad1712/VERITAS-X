from datetime import datetime, timezone
from app.db.session import SessionLocal
from app.services.audit import append_event, verify_chain


def test_audit_chain_verifies():
    db = SessionLocal()
    try:
        append_event(db, "TEST_EVENT", "test", "1", {"hello": "world"})
        db.commit()
        result = verify_chain(db)
        assert result["valid"] is True
        assert result["checked_events"] == 1
    finally:
        db.close()
