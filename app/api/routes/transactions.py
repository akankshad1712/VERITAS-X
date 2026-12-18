import csv
import io

from fastapi import APIRouter, File, HTTPException, UploadFile
from sqlalchemy import select

from app.api.deps import Authenticated, DbSession
from app.models.entities import Transaction
from app.schemas.transaction import TransactionCreate
from app.services.ingestion import DuplicateTransactionError, create_transaction

router = APIRouter(prefix="/api/v1/transactions", tags=["transactions"])


@router.post("", status_code=201)
def ingest_transaction(payload: TransactionCreate, db: DbSession, _: Authenticated):
    try:
        row = create_transaction(db, payload)
        return {"id": row.id, "external_id": row.external_id, "status": "INGESTED"}
    except DuplicateTransactionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("")
def list_transactions(db: DbSession, _: Authenticated, limit: int = 100, offset: int = 0):
    limit = max(1, min(limit, 500))
    rows = db.scalars(
        select(Transaction).order_by(Transaction.id.desc()).offset(offset).limit(limit)
    ).all()
    return [
        {
            "id": r.id,
            "external_id": r.external_id,
            "amount": r.amount,
            "currency": r.currency,
            "merchant_id": r.merchant_id,
            "customer_id": r.customer_id,
            "occurred_at": r.occurred_at,
        }
        for r in rows
    ]


@router.post("/bulk")
async def bulk_upload(
    db: DbSession,
    _: Authenticated,
    file: UploadFile = File(...),  # noqa: B008
):  # noqa: B008
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=415, detail="CSV file required")
    raw = await file.read()
    if len(raw) > 5_000_000:
        raise HTTPException(status_code=413, detail="CSV exceeds 5 MB limit")
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        accepted, rejected = 0, []
        for line_number, item in enumerate(reader, start=2):
            try:
                payload = TransactionCreate.model_validate(item)
                create_transaction(db, payload)
                accepted += 1
            except Exception as exc:
                db.rollback()
                rejected.append({"line": line_number, "error": str(exc)})
        return {"accepted": accepted, "rejected_count": len(rejected), "rejected": rejected}
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded") from exc
