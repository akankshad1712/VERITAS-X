# Operations runbook

## Health

- `/health/live`: process is responding.
- `/health/ready`: database connectivity is verified.
- `/metrics`: basic transaction and alert counters.

## Local diagnosis

1. Check application logs and environment configuration.
2. Call liveness and readiness endpoints.
3. Verify `DATABASE_URL` and database availability.
4. Call `/api/v1/audit/verify` to check the hash chain.
5. Inspect alert reason codes before changing thresholds.

## Recovery and resilience work required before production

- Define SLOs for ingestion latency, API availability, and alert processing delay.
- Add structured logs, trace IDs, OpenTelemetry traces, and service dashboards.
- Configure database backups and periodically test restores.
- Document RPO/RTO and perform recovery exercises.
- Add load tests, queue saturation tests, dependency-failure tests, and alerting.
- Define replay, poison-message, and dead-letter procedures for a future streaming pipeline.
