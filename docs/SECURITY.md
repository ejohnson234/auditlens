# Demonstration boundary

Use synthetic records only in a private development environment. The seed creates a 256-bit random bearer key with owner-only file permissions and stores a SHA-256 digest scoped to a single engagement. This design assumes high entropy machine credentials. Human passwords would require a dedicated password hashing scheme. The key stays in React memory until refresh. Anyone with it acts as the same reviewer. Protect backend/demo.key and .env and keep them out of source control.

SQLAlchemy parameter binding, authenticated engagement lookups and joined ownership checks constrain datasets, reports, runs, entries and reviews. Tests try cross-engagement reads, analysis and writes. Review events are append-only through the API. Database operators can change them. There is no general tamper-resistant audit trail.

The raw upload endpoint checks a 32 MiB streamed limit, schema, file extension and content. XLSX processing checks archive member count, expanded size and binary members, uses read-only parsing and rejects formula/error cells. CSV text is rendered as text. Reports use JSON. Untrusted file processing still needs sandboxing, timeouts and quotas. No general malware scanning is performed.

Keep Vite private and terminate TLS before any remote use. Restrict access to docs and server ports. Production requires per-user identity, membership authorization, expiration, revocation, least-privileged DB users, encrypted storage, monitoring, rate limits and retention controls. No committed password or real financial records are required.
