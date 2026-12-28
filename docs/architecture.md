# Architecture

Browser (Next.js React) → exact same-origin, allowlisted JSON endpoint → server-only token → private FastAPI calculation service. The token proves the private web process is authorized, not user identity. The browser never sees the token. Requests and results are held in memory. No persistent database is required for Phase 1; SQLite is the planned local store once retention and deletion controls are implemented, with optional PostgreSQL for future audited multi-user installations. CSV exports remain user-controlled local files.

The core cost calculation, parser and advice rules have no network dependence. Provider data is supplied manually, with explicitly recorded provenance. The future connector abstraction should expose provider capability metadata and a read-only import method yielding normalized records with source, time and currency. No generic URL fetcher, provider mutation or cloud credentials in the web UI. Provider integrations should run under a separate restricted local agent. No telemetry or third-party font/CDN assets.

Decision engine: deterministic Decimal and documented rule thresholds. It is not a live cost monitor, predictive model or auto-remediation system. See scoring.md for caveats.

GitHub Repo Explorer is a separate public metadata-only path. Explicit lookup allows at most five validated owner/repo names, exact api.github.com/repos endpoint, no redirect, eight-second timeout, bounded local rate and 100-entry fifteen-minute cache. No token/private repo or arbitrary fetch. Returned URL, stars, description, dates, archived/disabled and license are public API metadata, not verification of repository functionality. No code cloning or execution.
