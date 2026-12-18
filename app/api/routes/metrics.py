from fastapi import APIRouter, Response
from sqlalchemy import func, select

from app.api.deps import Authenticated, DbSession
from app.models.entities import Alert, Transaction

router = APIRouter(tags=["operations"])


@router.get("/metrics")
def metrics(db: DbSession, _: Authenticated):
    transaction_count = db.scalar(select(func.count()).select_from(Transaction)) or 0
    alert_count = db.scalar(select(func.count()).select_from(Alert)) or 0
    body = (
        "# HELP veritas_transactions_total Total ingested transactions\n"
        "# TYPE veritas_transactions_total counter\n"
        f"veritas_transactions_total {transaction_count}\n"
        "# HELP veritas_alerts_total Total generated alerts\n"
        "# TYPE veritas_alerts_total counter\n"
        f"veritas_alerts_total {alert_count}\n"
    )
    return Response(content=body, media_type="text/plain; version=0.0.4")
