from datetime import datetime, timezone

HEADERS = {"X-API-Key": "test-key"}
PAYLOAD = {
    "external_id": "TX-001",
    "amount": 75000,
    "currency": "INR",
    "merchant_id": "M-1",
    "customer_id": "C-1",
    "country": "IN",
    "channel": "CARD",
    "occurred_at": datetime.now(timezone.utc).isoformat(),
}


def test_health(client):
    assert client.get("/health/live").json()["status"] == "UP"


def test_ingest_and_duplicate_conflict(client):
    first = client.post("/api/v1/transactions", json=PAYLOAD, headers=HEADERS)
    assert first.status_code == 201
    second = client.post("/api/v1/transactions", json=PAYLOAD, headers=HEADERS)
    assert second.status_code == 409


def test_auth_required(client):
    response = client.get("/api/v1/transactions")
    assert response.status_code == 401


def test_detection_alert_and_case_workflow(client):
    response = client.post("/api/v1/transactions", json=PAYLOAD, headers=HEADERS)
    assert response.status_code == 201
    result = client.post("/api/v1/detection/run", headers=HEADERS)
    assert result.status_code == 200
    assert result.json()["alerts_created"] >= 1
