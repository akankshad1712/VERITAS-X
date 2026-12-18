
from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.db.session import SessionLocal
from app.ml import anomaly
from app.models.entities import AuditEvent, Transaction
from app.schemas.transaction import TransactionCreate
from app.services import audit, detection, ingestion
from app.services.ingestion import (
    DuplicateTransactionError,
    create_transaction,
)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def transaction_data(external_id="TX-TEST", **overrides):
    data = {
        "external_id": external_id,
        "amount": 1000,
        "currency": "INR",
        "merchant_id": "MERCHANT-1",
        "customer_id": "CUSTOMER-1",
        "country": "IN",
        "channel": "CARD",
        "occurred_at": datetime.now(timezone.utc),
    }
    data.update(overrides)
    return TransactionCreate(**data)


# ---------------------------------------------------------
# INGESTION SERVICE
# ---------------------------------------------------------

def test_ingestion_rejects_existing_transaction(db):
    data = transaction_data()

    create_transaction(db, data)

    with pytest.raises(DuplicateTransactionError):
        create_transaction(db, data)


def test_ingestion_rolls_back_on_integrity_error(db, monkeypatch):
    def fail_flush():
        raise IntegrityError(
            "INSERT INTO transactions",
            {},
            Exception("simulated database constraint failure"),
        )

    monkeypatch.setattr(db, "flush", fail_flush)

    with pytest.raises(DuplicateTransactionError):
        create_transaction(db, transaction_data("TX-INTEGRITY"))

    db.rollback()


def test_ingestion_rolls_back_on_unexpected_error(db, monkeypatch):
    def fail_audit(*args, **kwargs):
        raise RuntimeError("simulated audit service failure")

    monkeypatch.setattr(ingestion, "append_event", fail_audit)

    with pytest.raises(RuntimeError, match="simulated audit service failure"):
        create_transaction(db, transaction_data("TX-ROLLBACK"))

    db.rollback()

    assert db.query(Transaction).count() == 0


# ---------------------------------------------------------
# AUDIT SERVICE
# ---------------------------------------------------------

def test_empty_audit_chain_is_valid(db):
    result = audit.verify_chain(db)

    assert result == {
        "valid": True,
        "checked_events": 0,
        "failed_event_id": None,
    }


def test_multiple_audit_events_verify(db):
    audit.append_event(db, "EVENT_ONE", "test", "1", {"value": 1})
    audit.append_event(db, "EVENT_TWO", "test", "2", {"value": 2})
    audit.append_event(db, "EVENT_THREE", "test", "3", {"value": 3})
    db.commit()

    result = audit.verify_chain(db)

    assert result["valid"] is True
    assert result["checked_events"] == 3
    assert result["failed_event_id"] is None


def test_audit_detects_payload_tampering(db):
    event = audit.append_event(
        db, "PAYLOAD_TEST", "test", "1", {"amount": 100}
    )
    db.commit()

    event.payload = {"amount": 999999}
    db.commit()

    result = audit.verify_chain(db)

    assert result["valid"] is False
    assert result["failed_event_id"] == event.id


def test_audit_detects_broken_hash_link(db):
    audit.append_event(db, "FIRST", "test", "1", {"value": 1})
    second = audit.append_event(
        db, "SECOND", "test", "2", {"value": 2}
    )
    db.commit()

    second.previous_hash = "f" * 64
    db.commit()

    result = audit.verify_chain(db)

    assert result["valid"] is False
    assert result["failed_event_id"] == second.id


# ---------------------------------------------------------
# DETECTION SERVICE
# ---------------------------------------------------------

def add_transaction(
    db,
    external_id,
    amount,
    merchant_id,
    customer_id,
):
    row = Transaction(
        external_id=external_id,
        amount=amount,
        currency="INR",
        merchant_id=merchant_id,
        customer_id=customer_id,
        country="IN",
        channel="CARD",
        occurred_at=datetime.now(timezone.utc),
    )
    db.add(row)
    return row


def test_detection_covers_risk_rules_and_severity(db, monkeypatch):
    # Use a predictable threshold for this test.
    class TestSettings:
        high_value_threshold = 100

    monkeypatch.setattr(detection, "settings", TestSettings())

    # One low-risk transaction: no alert.
    add_transaction(db, "LOW-001", 10, "M-LOW", "C-LOW")

    # One high-value transaction: MEDIUM alert.
    add_transaction(db, "HIGH-001", 200, "M-HIGH", "C-HIGH")

    # Repeated transactions plus ML signal: HIGH alerts.
    add_transaction(db, "DUP-001", 200, "M-DUP", "C-DUP")
    add_transaction(db, "DUP-002", 200, "M-DUP", "C-DUP")

    # Ten transactions from one merchant trigger velocity.
    # They also trigger repeated-pattern and high-value rules.
    for index in range(10):
        add_transaction(
            db,
            f"VELOCITY-{index}",
            300,
            "M-VELOCITY",
            "C-VELOCITY",
        )

    db.commit()

    rows = db.query(Transaction).all()

    # Deterministic ML scores, independent of sklearn randomness.
    monkeypatch.setattr(
        detection,
        "anomaly_scores",
        lambda feature_rows: {
            row["id"]: (
                0.9
                if row["merchant_frequency"] == 1
                and row["amount"] == 200
                or row["merchant_frequency"] == 10
                else 0.0
            )
            for row in feature_rows
        },
    )

    result = detection.run_detection(db)

    assert result["evaluated"] == len(rows)
    assert result["alerts_created"] == 13
    assert len(result["alert_ids"]) == 13

    alerts = db.query(
        __import__("app.models.entities", fromlist=["Alert"]).Alert
    ).all()

    severities = {alert.severity for alert in alerts}

    assert "MEDIUM" in severities
    assert "HIGH" in severities
    assert "CRITICAL" in severities

    reason_codes = {
        reason
        for alert in alerts
        for reason in alert.reason_codes
    }

    assert "HIGH_VALUE" in reason_codes
    assert "REPEATED_TRANSACTION_PATTERN" in reason_codes
    assert "MERCHANT_BATCH_VELOCITY" in reason_codes
    assert "ML_ANOMALY_SIGNAL" in reason_codes


def test_detection_with_no_transactions(db):
    result = detection.run_detection(db)

    assert result["evaluated"] == 0
    assert result["alerts_created"] == 0
    assert result["alert_ids"] == []



def test_update_case_without_optional_fields(db):
    from app.models.entities import Alert, InvestigationCase
    from app.services.investigations import update_case

    transaction = add_transaction(
        db, "CASE-OPTIONAL-001", 100, "MERCHANT-CASE", "CUSTOMER-CASE"
    )
    db.flush()

    alert = Alert(
        transaction_id=transaction.id,
        risk_score=50,
        severity="HIGH",
        reason_codes=["HIGH_VALUE"],
    )
    db.add(alert)
    db.flush()

    case = InvestigationCase(alert_id=alert.id)
    db.add(case)
    db.flush()

    result = update_case(
        db,
        case.id,
        "NEW",
        owner=None,
        resolution_note=None,
    )

    assert result.status == "NEW"
    assert result.owner is None
    assert result.resolution_note is None
