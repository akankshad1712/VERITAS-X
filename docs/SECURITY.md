# Security notes

## Current implementation

- API routes use a shared API key for local demonstration.
- Pydantic validates request shape and bounds.
- CSV uploads have a 5 MB request limit and UTF-8 decoding.
- SQLAlchemy parameterizes database operations.
- Audit records are hash-linked for tamper-evidence.

## Not production-ready

The API key is not user identity. There is no OIDC provider, tenant isolation, per-user authorization, key rotation, CSRF model, rate limiting, or secret vault integration. The local configuration must not be exposed publicly.

## Production control plan

- OIDC authorization-code flow and server-side JWT validation.
- RBAC/ABAC policy enforcement on every resource.
- Tenant-scoped queries and database-level isolation where appropriate.
- TLS, encrypted storage, managed secrets, key rotation.
- Request quotas, payload limits, WAF/API gateway, dependency scanning.
- PII minimization, masking, retention schedules, access reviews.
- Threat model, penetration test, incident response runbooks.
