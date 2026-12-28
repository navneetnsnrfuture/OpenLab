# Security

OpenCostLab v0.1 is an experimental **single-user localhost** tool, not a cloud control plane. No claim of immunity to vulnerabilities. No cloud provider credentials are requested or processed by the web UI. Never paste secrets into billing rows or CSV source fields.

Report vulnerabilities privately using GitHub security advisories (if enabled) or request a confidential maintainer contact via a generic issue. Do not put exploit details, secrets or personal billing data in a public issue. No guaranteed response SLA.

Default controls: loopback-only web port; private API network; internal API token; allowlisted endpoints/origins/hosts, JSON validation and bounded bodies; no CORS, no arbitrary upstream forwarding; no telemetry; no provider SDK calls from web; no DB persistence of invoices; React-escaped text; formula-safe CSV export; non-root containers, dropped capabilities. Local malware or another local user may circumvent localhost isolation. This is not public user authentication. Do not put the service on a shared host or public reverse proxy. A browser Content Security Policy allows inline framework scripts, not an audited strict nonce policy.

Before hosted/multitenant production: independent review and penetration testing; proper auth, tenant authorization, secure sessions, CSRF testing, rate limits, safe dependency updates, data retention/deletion, authenticated HTTPS, documented data flows, audit logs with redaction. A future local agent must use scoped read-only provider IAM/SDK chains, explicit opt-in, encrypted secrets with OS keychain, signed binaries, proxy isolation and revocation. Destructive or write capabilities are explicitly out of scope.
