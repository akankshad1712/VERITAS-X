from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import Authenticated, DbSession
from app.models.entities import Alert

router = APIRouter(prefix="/api/v1/alerts", tags=["alerts"])


@router.get("")
def list_alerts(db: DbSession, _: Authenticated, limit: int = 100):
    rows = db.scalars(select(Alert).order_by(Alert.id.desc()).limit(max(1, min(limit, 500)))).all()
    return [
        {
            "id": a.id,
            "transaction_id": a.transaction_id,
            "risk_score": a.risk_score,
            "severity": a.severity,
            "reason_codes": a.reason_codes,
            "status": a.status,
        }
        for a in rows
    ]
