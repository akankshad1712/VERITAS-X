from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.ml.anomaly import anomaly_scores
from app.models.entities import Alert, Transaction
from app.services.audit import append_event


def run_detection(db: Session) -> dict:
    transactions = db.scalars(select(Transaction).order_by(Transaction.id.asc())).all()
    merchant_counts = Counter(t.merchant_id for t in transactions)
    fingerprints = Counter(
        (t.customer_id, t.merchant_id, round(t.amount, 2), t.currency) for t in transactions
    )
    feature_rows = [
        {"id": t.id, "amount": t.amount, "merchant_frequency": merchant_counts[t.merchant_id]}
        for t in transactions
    ]
    ml_scores = anomaly_scores(feature_rows)
    created = []

    for t in transactions:
        reasons: list[str] = []
        if t.amount >= settings.high_value_threshold:
            reasons.append("HIGH_VALUE")
        fingerprint = (t.customer_id, t.merchant_id, round(t.amount, 2), t.currency)
        if fingerprints[fingerprint] > 1:
            reasons.append("REPEATED_TRANSACTION_PATTERN")
        if merchant_counts[t.merchant_id] >= 10:
            reasons.append("MERCHANT_BATCH_VELOCITY")
        ml_score = ml_scores.get(t.id, 0.0)
        if ml_score >= 0.85:
            reasons.append("ML_ANOMALY_SIGNAL")

        score = min(100.0, len(reasons) * 22.0 + ml_score * 20.0)
        if score < 22:
            continue
        severity = "CRITICAL" if score >= 75 else "HIGH" if score >= 45 else "MEDIUM"
        alert = Alert(
            transaction_id=t.id,
            risk_score=round(score, 2),
            severity=severity,
            reason_codes=reasons,
        )
        db.add(alert)
        db.flush()
        append_event(
            db,
            "ALERT_CREATED",
            "alert",
            alert.id,
            {
                "transaction_id": t.id,
                "risk_score": alert.risk_score,
                "severity": severity,
                "reason_codes": reasons,
            },
        )
        created.append(alert.id)

    db.commit()
    return {"evaluated": len(transactions), "alerts_created": len(created), "alert_ids": created}
