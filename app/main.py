from fastapi import FastAPI

from app.api.routes import alerts, audit, cases, detection, health, metrics, transactions
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine
from app.models import entities  # noqa: F401

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Financial transaction risk intelligence reference platform",
)
app.include_router(health.router)
app.include_router(transactions.router)
app.include_router(detection.router)
app.include_router(alerts.router)
app.include_router(cases.router)
app.include_router(audit.router)
app.include_router(metrics.router)


@app.get("/")
def root():
    return {"name": settings.app_name, "status": "running", "docs": "/docs"}
