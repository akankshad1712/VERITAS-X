# VERITAS X
### Enterprise Financial Intelligence & Risk Operations Platform

**Author:** Akanksha Deshmukh  
**Project type:** Enterprise-style Python, data engineering, and applied AI/ML reference implementation  
**Status:** Runnable reference implementation; production hardening is documented separately.

VERITAS X is a financial-risk operations platform that ingests transaction data, validates and normalizes records, detects suspicious activity using explainable rules and machine-learning signals, creates investigation alerts, and maintains a verifiable audit trail.

It is designed to demonstrate the engineering concerns behind a real risk platform: data quality, idempotency, traceability, model evaluation, secure API boundaries, operational visibility, and failure-aware processing.

> **Engineering honesty:** This repository is a substantial portfolio implementation, not proof of Principal Engineer employment experience and not a production-certified banking system. It includes a working synchronous API and local persistence path. Kafka, Kubernetes, OIDC, distributed deployment, and production-grade controls are documented as extension/deployment tracks rather than falsely represented as already operational.

---

## 1. Product overview

Financial institutions receive transaction events from payment processors, banking systems, merchants, and internal ledgers. Risk teams need to identify unusual activity quickly while retaining enough evidence to explain why a transaction was flagged.

VERITAS X provides a single workflow:

1. Ingest transaction records through a REST API or CSV upload.
2. Validate fields and normalize monetary, timestamp, and counterparty data.
3. Enforce idempotency using a source-system transaction identifier.
4. Calculate deterministic risk signals.
5. Apply an Isolation Forest model when sufficient history is available.
6. Combine signals into a transparent risk score and severity.
7. Create alerts and investigation cases.
8. Record important operations in a hash-linked audit log.
9. Expose health, metrics, alert, case, and audit endpoints.

## 2. Architecture

```mermaid
flowchart LR
    A[Source systems / CSV] --> B[FastAPI ingestion API]
    B --> C[Validation & normalization]
    C --> D[(Relational database)]
    D --> E[Feature engineering]
    E --> F[Rules engine]
    E --> G[Isolation Forest]
    F --> H[Risk aggregation]
    G --> H
    H --> I[Alerts & cases]
    B --> J[Audit event chain]
    I --> J
    K[Operations / investigators] --> B
    L[Metrics & health] --> B
```

### Core design choices

- **Layered design:** API routes, schemas, domain services, persistence models, and infrastructure configuration are separated.
- **Idempotent ingestion:** a unique source transaction ID prevents the same source event from being inserted twice.
- **Explainability first:** rule findings are stored as reason codes; model output is an additional signal, not an opaque final decision.
- **Audit integrity:** audit events are linked using SHA-256 hashes. This detects modification of the stored chain; it does not prove that an original business assertion was truthful.
- **Graceful ML fallback:** rule-based detection remains available if the ML dependency is unavailable or the dataset is too small.
- **Portable local setup:** SQLite is the default for a quick local run; PostgreSQL is supported through `DATABASE_URL`.

## 3. Technology stack

| Layer | Technologies |
|---|---|
| Language / API | Python 3.11+, FastAPI, Pydantic |
| Persistence | SQLAlchemy 2, SQLite / PostgreSQL |
| Data processing | Pandas, NumPy |
| Machine learning | scikit-learn, Isolation Forest |
| Testing | Pytest, HTTPX |
| Quality | Ruff, mypy |
| Packaging | pyproject.toml |
| Runtime | Docker, Docker Compose |
| CI | GitHub Actions |
| API documentation | OpenAPI / Swagger UI |

## 4. Repository structure

```text
VERITAS-X/
├── app/
│   ├── api/
│   │   ├── deps.py
│   │   └── routes/
│   │       ├── alerts.py
│   │       ├── audit.py
│   │       ├── cases.py
│   │       ├── health.py
│   │       ├── metrics.py
│   │       └── transactions.py
│   ├── core/
│   │   ├── config.py
│   │   └── security.py
│   ├── db/
│   │   ├── base.py
│   │   └── session.py
│   ├── ml/
│   │   └── anomaly.py
│   ├── models/
│   │   └── entities.py
│   ├── schemas/
│   │   └── transaction.py
│   ├── services/
│   │   ├── audit.py
│   │   ├── detection.py
│   │   ├── ingestion.py
│   │   └── investigations.py
│   └── main.py
├── data/sample_transactions.csv
├── docs/
│   ├── ARCHITECTURE.md
│   ├── SECURITY.md
│   ├── OPERATIONS.md
│   └── DECISIONS.md
├── scripts/generate_sample_data.py
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_audit.py
│   └── test_detection.py
├── .env.example
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── Makefile
└── pyproject.toml
```

## 5. Quick start

### Prerequisites

- Python 3.11 or newer
- Git
- Optional: Docker Desktop

### Local setup

```bash
git clone https://github.com/akankshad1712/VERITAS-X.git
cd VERITAS-X

python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"

cp .env.example .env
uvicorn app.main:app --reload
```

Open:
- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health/live
- Readiness: http://127.0.0.1:8000/health/ready
- Metrics: http://127.0.0.1:8000/metrics

On Windows PowerShell, use `Copy-Item .env.example .env` instead of `cp` if needed.

### Docker

```bash
docker compose up --build
```

The API is exposed on port `8000`. The default compose configuration uses a local SQLite volume for a low-friction demo. Configure a PostgreSQL URL in `.env` for a PostgreSQL deployment.

## 6. Example API workflow

### Create a transaction

```bash
curl -X POST http://127.0.0.1:8000/api/v1/transactions \
  -H "Content-Type: application/json" \
  -H "X-API-Key: local-development-key" \
  -d '{
    "external_id": "PAY-10001",
    "amount": 98500.00,
    "currency": "INR",
    "merchant_id": "MERCHANT-42",
    "customer_id": "CUSTOMER-9",
    "country": "IN",
    "channel": "CARD",
    "occurred_at": "2026-12-18T10:30:00Z"
  }'
```

### Run detection

```bash
curl -X POST http://127.0.0.1:8000/api/v1/detection/run \
  -H "X-API-Key: local-development-key"
```

### List alerts

```bash
curl http://127.0.0.1:8000/api/v1/alerts \
  -H "X-API-Key: local-development-key"
```

### Verify audit chain

```bash
curl http://127.0.0.1:8000/api/v1/audit/verify \
  -H "X-API-Key: local-development-key"
```

For bulk ingestion, send a multipart CSV file to `POST /api/v1/transactions/bulk`. The expected headers are:

`external_id,amount,currency,merchant_id,customer_id,country,channel,occurred_at`

## 7. Risk methodology

### Deterministic signals

The initial rules identify:
- unusually high transaction amounts relative to a configurable threshold;
- repeated transaction fingerprints;
- high transaction frequency for a merchant within the evaluated batch;
- out-of-policy currency or country values when configured.

Rules produce explicit reason codes, for example `HIGH_VALUE`, `DUPLICATE_FINGERPRINT`, and `MERCHANT_VELOCITY`.

### Machine-learning signal

Isolation Forest is used as an unsupervised anomaly detector over numeric transaction features. It is only run when enough records are available. It is not a fraud classifier and does not establish that a transaction is fraudulent.

A real deployment must:
- train and evaluate on temporally separated data;
- compare against a baseline;
- track precision/recall at investigator capacity;
- monitor drift and false-positive rates;
- version datasets, features, and model artifacts;
- require human review for consequential decisions.

## 8. Data model

- **Transaction:** normalized source event and stable external identifier.
- **Alert:** risk score, severity, reason codes, and processing status.
- **InvestigationCase:** analyst-owned workflow linked to one or more alerts.
- **AuditEvent:** append-only event record linked to its predecessor hash.

## 9. Testing and quality

```bash
pytest -q
ruff check .
ruff format --check .
mypy app
```

The test suite covers API behavior, duplicate ingestion, deterministic detection, and audit-chain verification. Run the commands locally before making claims about test status in a portfolio or resume.

## 10. Security model and limitations

The local API-key dependency is intentionally a development convenience. The sample role header is not a production identity system. Do not expose this configuration to the public internet.

Before production use, implement:
- OIDC authorization-code flow with a trusted identity provider;
- server-validated JWT signatures, issuer, audience, expiry, and key rotation;
- policy-based authorization and tenant isolation;
- managed secrets and encryption at rest / in transit;
- rate limits, request size limits, and abuse protection;
- database migrations, backups, restore drills, and retention controls;
- privacy review, threat modeling, and independent penetration testing.

See [Security](docs/SECURITY.md), [Operations](docs/OPERATIONS.md), and [Architecture](docs/ARCHITECTURE.md).

## 11. Roadmap toward a production distributed platform

| Track | Next engineering increment | Acceptance evidence |
|---|---|---|
| Streaming | Kafka + transactional outbox + consumer offsets | Replay-safe integration tests |
| Reliability | DLQ, retry policy, circuit breaker | Fault-injection report |
| Persistence | PostgreSQL migrations, partitioning, indexes | Query plans and migration tests |
| Identity | OIDC, RBAC/ABAC, tenant boundaries | Authorization test matrix |
| ML lifecycle | MLflow, model registry, drift monitoring | Reproducible model evaluation |
| Observability | OpenTelemetry, Prometheus, Grafana | Dashboards and trace examples |
| Scale | Kubernetes, HPA, resource requests/limits | Load-test report |
| Recovery | Backup, restore, RPO/RTO procedures | Successful restore exercise |
| Governance | Data lineage, retention, evidence provenance | Audit and compliance review |

## 12. Resume-ready project description

**VERITAS X — Financial Risk Intelligence Platform**  
Built a Python/FastAPI platform for transaction ingestion, idempotent processing, explainable risk rules, anomaly detection, alert generation, investigation workflows, and tamper-evident audit events. Designed modular service boundaries, SQL persistence, API validation, automated tests, containerized execution, and CI checks.

Only include components you have personally run, tested, and can explain in an interview. Do not claim Kafka, Kubernetes, production scale, or performance figures until implemented and measured.

## 13. Responsible use

This is an educational engineering project. It must not be used as the sole basis for denying financial services, freezing funds, or accusing a person of wrongdoing. Risk signals require human review, appeal paths, and documented governance.

---

**Maintainer:** Akanksha Deshmukh  
**Repository name suggestion:** `VERITAS-X`
