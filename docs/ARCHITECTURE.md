# Architecture

## Bounded responsibilities

- API layer: transport, validation, status codes, request-size constraints.
- Service layer: ingestion, detection, audit, investigation transitions.
- Persistence layer: SQLAlchemy entities and session lifecycle.
- ML layer: numeric feature matrix and unsupervised anomaly signal.
- Operations layer: health checks and Prometheus text exposition.

## Consistency boundaries

Transaction creation and its audit event are committed in the same database transaction. The database unique constraint is the final guard against duplicate external identifiers. In a distributed event-driven extension, use a transactional outbox written in the same transaction as the business record; publish asynchronously and make consumers idempotent.

## Detection semantics

Rules generate interpretable reasons. Isolation Forest adds a relative anomaly signal only after the minimum sample size. A risk score is a prioritization heuristic, not a calibrated probability. Thresholds must be tuned using representative, labeled, temporally separated data and investigator feedback.

## Scaling path

1. Move from SQLite to PostgreSQL and introduce Alembic migrations.
2. Add transactional outbox and Kafka publisher.
3. Add consumer groups, retry topics, dead-letter queue, and replay tooling.
4. Partition high-volume transaction/event tables by time or tenant after measuring query patterns.
5. Separate ingestion, scoring, and case management into independently deployable services only when operational ownership and scale justify it.
