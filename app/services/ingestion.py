from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.entities import Transaction
from app.schemas.transaction import TransactionCreate
from app.services.audit import append_event


class DuplicateTransactionError(ValueError):
    pass


def create_transaction(db: Session, data: TransactionCreate) -> Transaction:
    existing = db.scalar(select(Transaction).where(Transaction.external_id == data.external_id))
    if existing:
        raise DuplicateTransactionError(f"external_id already exists: {data.external_id}")

    transaction = Transaction(**data.model_dump())
    db.add(transaction)
    try:
        db.flush()
        append_event(
            db,
            "TRANSACTION_INGESTED",
            "transaction",
            transaction.id,
            {
                "external_id": transaction.external_id,
                "amount": transaction.amount,
                "currency": transaction.currency,
            },
        )
        db.commit()
        db.refresh(transaction)
        return transaction
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateTransactionError("duplicate external_id") from exc
    except Exception:
        db.rollback()
        raise
