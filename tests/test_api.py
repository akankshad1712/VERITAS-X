
from datetime import datetime, timezone
from io import BytesIO

from app.db.session import SessionLocal
from app.models.entities import Alert, InvestigationCase, Transaction

HEADERS = {"X-API-Key": "test-key"}


def payload(external_id="TX-001", **overrides):
    data = {
        "external_id": external_id,
        "amount": 75000,
        "currency": "INR",
        "merchant_id": "M-1",
        "customer_id": "C-1",
        "country": "IN",
        "channel": "CARD",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
    }
    data.update(overrides)
    return data


def ingest(client, external_id="TX-001", **overrides):
    return client.post(
        "/api/v1/transactions",
        json=payload(external_id, **overrides),
        headers=HEADERS,
    )


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoints(client):
    assert client.get("/health/live").json()["status"] == "UP"

    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["database"] == "reachable"


def test_ingest_and_duplicate_conflict(client):
    assert ingest(client).status_code == 201
    assert ingest(client).status_code == 409


def test_transaction_validation(client):
    response = client.post(
        "/api/v1/transactions",
        json=payload(amount=-10),
        headers=HEADERS,
    )
    assert response.status_code == 422


def test_transaction_list_and_pagination(client):
    assert ingest(client, "TX-001").status_code == 201
    assert ingest(client, "TX-002").status_code == 201

    response = client.get(
        "/api/v1/transactions?limit=1&offset=0",
        headers=HEADERS,
    )
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["external_id"] == "TX-002"

    response = client.get(
        "/api/v1/transactions?limit=0&offset=0",
        headers=HEADERS,
    )
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_bulk_csv_success(client):
    csv_data = (
        "external_id,amount,currency,merchant_id,customer_id,"
        "country,channel,occurred_at\n"
        "CSV-001,1000,INR,M-1,C-1,IN,CARD,"
        "2026-12-18T10:00:00+00:00\n"
    )

    response = client.post(
        "/api/v1/transactions/bulk",
        headers=HEADERS,
        files={
            "file": (
                "transactions.csv",
                BytesIO(csv_data.encode("utf-8")),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200
    assert response.json()["accepted"] == 1
    assert response.json()["rejected_count"] == 0


def test_bulk_csv_rejects_wrong_extension(client):
    response = client.post(
        "/api/v1/transactions/bulk",
        headers=HEADERS,
        files={"file": ("transactions.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 415


def test_bulk_csv_rejects_large_file(client):
    response = client.post(
        "/api/v1/transactions/bulk",
        headers=HEADERS,
        files={
            "file": (
                "large.csv",
                b"x" * 5_000_001,
                "text/csv",
            )
        },
    )
    assert response.status_code == 413


def test_bulk_csv_rejects_invalid_utf8(client):
    response = client.post(
        "/api/v1/transactions/bulk",
        headers=HEADERS,
        files={"file": ("invalid.csv", b"\xff\xfe\xfa", "text/csv")},
    )
    assert response.status_code == 400


def test_bulk_csv_reports_invalid_rows(client):
    csv_data = (
        "external_id,amount,currency,merchant_id,customer_id,"
        "country,channel,occurred_at\n"
        "BAD-001,-10,INR,M-1,C-1,IN,CARD,"
        "2026-12-18T10:00:00+00:00\n"
        "GOOD-001,1000,INR,M-1,C-1,IN,CARD,"
        "2026-12-18T10:00:00+00:00\n"
    )

    response = client.post(
        "/api/v1/transactions/bulk",
        headers=HEADERS,
        files={
            "file": (
                "transactions.csv",
                BytesIO(csv_data.encode("utf-8")),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200
    assert response.json()["accepted"] == 1
    assert response.json()["rejected_count"] == 1



def test_detection_alert_and_case_workflow(client):
    assert ingest(client).status_code == 201

    response = client.post("/api/v1/detection/run", headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["alerts_created"] >= 1
    assert response.json()["cases_created"] >= 1

    alerts = client.get("/api/v1/alerts", headers=HEADERS)
    assert alerts.status_code == 200
    assert len(alerts.json()) >= 1

    # Detection already created the case.
    # Running sync again must not create a duplicate.
    sync = client.post("/api/v1/cases/sync", headers=HEADERS)
    assert sync.status_code == 200
    assert sync.json()["created"] == 0

    cases = client.get("/api/v1/cases", headers=HEADERS)
    assert cases.status_code == 200
    assert len(cases.json()) >= 1

    case_id = cases.json()[0]["id"]
    update = client.patch(
        f"/api/v1/cases/{case_id}",
        headers=HEADERS,
        json={
            "status": "ASSIGNED",
            "owner": "analyst-01",
            "resolution_note": "Initial review",
        },
    )
    assert update.status_code == 200
    assert update.json()["status"] == "ASSIGNED"

def test_case_not_found(client):
    response = client.patch(
        "/api/v1/cases/9999",
        headers=HEADERS,
        json={"status": "CLOSED"},
    )
    assert response.status_code == 404


def test_invalid_case_transition(client):
    ingest(client)
    client.post("/api/v1/detection/run", headers=HEADERS)
    client.post("/api/v1/cases/sync", headers=HEADERS)

    cases = client.get("/api/v1/cases", headers=HEADERS).json()
    case_id = cases[0]["id"]

    response = client.patch(
        f"/api/v1/cases/{case_id}",
        headers=HEADERS,
        json={"status": "RESOLVED"},
    )
    assert response.status_code == 422


def test_audit_endpoints(client):
    ingest(client)

    verify = client.get("/api/v1/audit/verify", headers=HEADERS)
    assert verify.status_code == 200
    assert verify.json()["valid"] is True

    events = client.get("/api/v1/audit/events", headers=HEADERS)
    assert events.status_code == 200
    assert len(events.json()) >= 1


def test_metrics_endpoint(client):
    ingest(client)

    response = client.get("/metrics", headers=HEADERS)
    assert response.status_code == 200
    assert "veritas_transactions_total" in response.text
    assert "veritas_alerts_total" in response.text


def test_protected_routes_require_authentication(client):
    paths = [
        ("/api/v1/transactions", "GET"),
        ("/api/v1/alerts", "GET"),
        ("/api/v1/audit/verify", "GET"),
        ("/api/v1/audit/events", "GET"),
        ("/api/v1/cases", "GET"),
        ("/metrics", "GET"),
    ]

    for path, method in paths:
        response = client.request(method, path)
        assert response.status_code == 401
