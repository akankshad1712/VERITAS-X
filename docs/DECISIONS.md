# Architecture decision records

## ADR-001: FastAPI for the API boundary

**Decision:** Use FastAPI with Pydantic schemas.  
**Reason:** Typed request contracts, generated OpenAPI docs, and efficient Python API development.  
**Trade-off:** Async route syntax alone does not make synchronous database operations non-blocking.

## ADR-002: SQLite default, PostgreSQL-compatible URL

**Decision:** Use SQLite for zero-dependency local setup and SQLAlchemy for database portability.  
**Reason:** Contributors can run the project quickly.  
**Trade-off:** SQLite is not a substitute for PostgreSQL concurrency, locking, operational, or performance testing.

## ADR-003: Rules plus unsupervised anomaly signal

**Decision:** Combine explicit reason codes with an Isolation Forest signal.  
**Reason:** Investigators need interpretable reasons and a way to prioritize unusual records.  
**Trade-off:** Anomaly scores are not fraud probabilities and require empirical evaluation.

## ADR-004: Hash-linked audit records

**Decision:** Store each event's predecessor hash and calculated event hash.  
**Reason:** Detect accidental or malicious modification of the persisted chain.  
**Trade-off:** A database administrator able to rewrite the entire chain can recompute hashes; stronger assurance needs external anchoring, signing, and independent storage.
