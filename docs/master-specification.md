# OpenLab master specification v1.0 — 2026-12-29

**OpenLab — By NSNR_LAB**  
**One Platform. Every Cloud. Endless Possibilities.**  
Canonical: https://openlab.nsnrfuture.com/ • Source: https://github.com/navneetnsnrfuture/OpenLab

This document is the versioned product specification, not a claim of current functionality. It preserves the 15 engineering phases and release history while mapping them to six product macro phases. The verified local workspace and separate public static tools are documented in CHANGELOG.md and coverage-matrix.md. The project must never present placeholders, estimates or simulated behavior as a live working cloud capability.

## 1. Product and open-source principles

OpenLab aims to become a unified developer/cloud operating workspace: learn, compare, plan, estimate, analyze, connect approved resources and optimize responsibly. Project code public under Apache-2.0. Self-host via Docker or local installation; no mandatory proprietary database, paid AI, cloud SaaS, paid API, subscription, telemetry or vendor lock-in. Provide export/import and transparent local alternatives. Dependencies, external models/providers and trademarks retain their own licenses and terms; optional provider calls can incur fees and require explicit operator approval. Code cannot be declared unhackable. Public website exposes only safe browser-local functions and explicit constrained public data; private cost engine/agent must remain private until independently reviewed.

## 2. UX, accessibility and navigation target

Premium neutral white/black UI with approved OpenLab logo colors; accessible light/dark themes, responsive desktop sidebar and mobile bottom navigation/compact workspace access, keyboard/focus/large text, meaningful charts and empty/error states, global search, beginner/advanced guidance, English/Hindi/Hinglish. Prioritize genuinely functioning screens; do not add dead buttons. Target IA: Overview, Cloud Manager, Database Manager, Projects, Deployments, Cost Optimizer, Calculator, Architecture Builder, Technology Guides, Compare, Security, Personal Cloud, Developer Tools, Monitoring, Migration, Automations, Business Analytics, Community, Settings. Existing working screen names may remain during migration; map each feature in coverage matrix. Public/local scope must be visible.

## 3. Provider connector architecture and Cloud Manager

Modular official provider adapters: AWS, Google Cloud, Azure, Oracle, IBM Cloud, DigitalOcean, Cloudflare, Vercel, Supabase, Firebase, Railway, Render, Hetzner, Linode/Akamai, GitHub, Netlify, Fly.io and reviewed community providers. Capability discovery rather than identical API assumption. Read-only first: resources, available metrics, billing/credits, relevant logs/backup inventory, DNS/deployment/scaling/permissions metadata only when scoped and supported. Exact provider documentation, region/date/currency and units; pagination, timeout, error handling, rate/fee limits, user-authorized existing identity, never root. No real provider credentials in public UI, chat or GitHub. Approved write workflows are later, explicitly scoped and confirmed per action, audit trail, rollback/emergency disconnect, no destructive automation. Current optional AWS CE CLI only is read-only, existing local profile and explicit API fee acknowledgment; no live provider call verified. All other provider mappings initially manual CSV.

## 4. Cost and optimization engine

Model compute, databases, storage, networking/transfer, API, serverless, AI/token/GPU, deployment/build, logs/ monitoring, idle usage, credits/free tiers. Calculate daily/monthly/annual, cost/user/project, break-even; exact decimal, currency-separated and explicit units. Compare current vs alternative scenarios with verified rate data, source/date/region/tier, assumptions, suggested savings, performance/capacity/security/migration/reliability tradeoffs and confidence based on evidence; unknown remains unknown. Gross charges/credits/net costs, time range and missing periods; no invented pricing, utilization, free limits or forecasts. Zero-budget advisor: ₹0/100/500/1,000/5,000/custom (or currency equivalent only with verified exchange source, never silently convert); document quota/eligibility/expiry/fees, local/free alternatives/real constraints. No assumed guaranteed zero cost. Existing normalized CSV, long/wide mapping, budget/trend/hotspot/usage advisors, manual provenance and scenario/rate comparators are bounded local starters.

## 5. Universal database manager and knowledge encyclopedia

Database profiles/workloads: PostgreSQL, MySQL, MariaDB, MongoDB, Redis, SQLite, DynamoDB, Firestore, Cassandra, CockroachDB, ClickHouse, Elasticsearch, Neo4j, InfluxDB, DuckDB, Qdrant, Milvus, Oracle, SQL Server, Supabase, Neon, Turso, Upstash. Each adapter specifies supported functions under explicit grants, not a common unrestricted SQL layer: visual tables/collections, read-only query, schema/index/slow query and workload-aware optimization, import/export, backup inventory/recovery checks, migration and cost estimates. Later write operations require authorization/audit/rollback. No connection or query execution by current static SQL review.

Technology knowledge across cloud, databases, languages, frameworks/frontend/backend/mobile, AI, storage, auth, networking, observability, DevOps, editors, tooling. For each: purpose/when and when not, starter setup, beginner/advanced, safe code examples, current official pricing/free limits and dates where verified, security/optimization, alternatives/migration, official source links, realistic licensing. Never reproduce third-party protected content or invent current rates; link to official sources, avoid arbitrary source execution. Current catalog 59 summary entries and 20 deeper DB profiles, project playbooks and comparison; additional specific profiles and multilingual/advanced docs are planned.

## 6. Projects, Architecture Builder and GitHub intelligence

Architecture builder input: project idea/workload, budget, users/traffic/storage, languages/DB/AI preference, region, availability/latency and privacy constraints, realtime/offline. Generate explainable component diagrams, architecture candidates, cost assumptions, deployment/security/backup/scale plan, compare 100 / 1k / 10k / 100k / 1m users only from explicitly supplied per-user workload data, never capacity promises. Digital twin: declared dependency graph; separate simulations for failure, traffic, storage, API, caching, migration, outages, scaling and pricing (not live resource monitoring). Current deterministic architecture advisor, playbooks and manual dependency/cost graph are limited starters.

GitHub intelligence: public metadata stars/activity/archive/license/repo description and bounded keyword/topic search, custom repo list. User-provided static files: dependency/framework/source/license/build/Docker/env/paid vendor indicators; stale/outdated requires official/authorized current data; no fabricated score, CVE diagnosis without evidence or repository working claims. Sandbox untrusted code before any future execution; current tools parse static sanitized text, never execute/cloning arbitrary repos. OpenEdit agent is an optional separate proposed use case/resource guide, not a delivered editor agent.

## 7. Personal Cloud, AI/GPU and Developer Tools

Personal cloud: model hardware CPU/RAM/GPU/storage, electricity using measured watts/hours and actual electricity tariff, local internet/bandwidth and hosting cost, backup and availability; private-by-default, no broad machine discovery. AI/GPU/model directory with license, VRAM estimates and explicitly supplied token/runtime/fine-tuning assumptions, local model options, no mandatory paid AI. No guarantees model fits hardware, benchmark safely. Developer toolkit priorities: browser-local JSON validation/format, JWT header/payload decode only (not signature verification, avoid real sensitive tokens), UUID with browser crypto, bounded cron parsing/explanation, safe bounded regex if possible (avoid catastrophic backtracking). Later API test, DNS/SSL/HTTP, website performance, Docker/log/env/terminal/Git/webhook, uptime and authorized port checks only with scope/isolation, no arbitrary SSRF/network access or secrets. Current local static SQL/manifest checks separate.

## 8. Monitoring, Migration and Automations

Monitoring: opt-in approved read-only resource metrics and logs, source/date, budget/alert rules, redaction/retention, no imaginary metrics. Migration: compatibility/readiness, dependency graph, verified cost/downtime/rollback plan and backups; dry-run first, no automatic deletion or destructive cutover. Automation: policy simulation/audit, budget guardrails, human approval before supported writes, emergency stop/disconnect/revocation, no hidden schedule. Current policy and migration dry-run planning; no actual provider mutation or scheduler.

## 9. Business analytics and Community

Business model: actual revenue, expenses, subscriptions, payroll, marketing, infrastructure costs, profit/margin, break-even, runway and scenarios; don't conflate estimates with accounting records. No financial trades or investments. Community marketplace: declarative versioned reviewed plugins/recipes, license/provenance/security review and signed registry, permissions, no unrestricted arbitrary execution, paid purchases or automatic publishing. Current local recipe validator, export/report shelf and simple cost/ROI fields only; full marketplace/business analytics remain planned.

## 10. Security and local agent

Zero-trust design: short-lived scoped credentials, scoped identity, MFA/passkeys where appropriate, RBAC and tenant isolation, encrypted secrets (local OS keychain / reviewed vault), TLS, CSRF/XSS/SSRF/rate limits, sandboxed execution with no root, dependency and secret scanning, signed updates/releases/SBOM, audit/redaction/rotation, emergency disconnect, backup/restore and retention/delete. Independent ASVS Level 2 aligned review and threat modeling/penetration verification before public private-data product. No actual production secrets or cloud accounts in development tests.

Rust local agent target Windows/Linux/macOS. Credentials remain local, never web UI; approved operation scope validated independently, provider default credential chain or OS keychain, explicit cost and mutation acknowledgment, signed updates with provenance/revocation; no generic shell/browser command forwarding. Implement only after threat model and independent review. No complete Rust credential vault currently. Existing private FastAPI uses local token/origin allowlist, no CORS, bounded JSON/CSV, non-root loopback-only Compose, no app persistence unless explicit local SQLite CLI. Separate public static surface safe browser-only, not private dashboard.

## 11. Stack and monorepo migration

Current working: Next.js/TypeScript/Tailwind, Python/FastAPI Decimal engine, SQLite optional local snapshots, Docker. Target configurable Rust agent, Postgres optional and reviewed authentication; OpenTofu/Ansible dry-run planning (no actual provisioning until approved), Prometheus/Grafana/OpenTelemetry/OpenCost data integrations subject to scope, OpenBao vault evaluation, Trivy/Semgrep/Gitleaks/ZAP/Cosign/Syft/Grype for reviewed security/supply-chain tooling. Do not claim integrated tools simply because named. Target monorepo layout apps/web, apps/api, apps/local-agent; packages/ui, connectors, database-connectors, cost, optimization, security, architecture, devtools, automation, plugins; knowledge, infrastructure, docs, tests, scripts. Preserve tested current web/, backend/, public-lab/, tests and compose paths. Migrate additively via wrappers/module boundaries with compatibility validation before renaming paths.

## 12. Six macro phases map to existing 15 engineering phases

1. **Foundation:** knowledge/guides, calculator, comparison, zero-budget starter — engineering 1, 3, 6, 8.
2. **Read-only cloud + cost intelligence:** connectors/billing/metrics/cost optimizer — engineering 2, 6, 8, 9, 12 (read-only portion).
3. **Database/GitHub/architecture:** universal DB knowledge and scoped operations, static repo intelligence, architecture — engineering 3, 4, 5, 7, 10.
4. **Local agent/personal cloud/monitoring/dev tools:** safe local toolkit and actual scoped agent, personal hosting, monitoring — engineering 4, 9, 10, 12, 15.
5. **Approved operations/migration/automation:** scoped provider operations, dry-run, permissions, audit, rollback — engineering 11, 12, 13, 15.
6. **Digital twin/business/community marketplace:** richer simulations, business analytics and reviewed declarative marketplace — engineering 7, 9, 13, 14, 15.

Mapping is overlapping, not a reset of milestones. Detailed engineering roadmap [15 phases](roadmap-15-phases.md). Use [coverage matrix](coverage-matrix.md) to distinguish implemented local/public, partially implemented and planned.

## 13. Verification and release gates

For every incremental commit: unit/integration/E2E, provider/adapter contract mocks, exact decimal/cost tests, security negative cases (auth/permissions, CSRF, XSS, SSRF, injection, rate and body limits), mobile/responsive/accessibility/keyboard, performance budgets under synthetic load, backups/restore when applicable, signed artifact/SBOM and dependency/secret review. Public browser requests only explicit allowlisted data and observed failure paths. Test actual entry points and source versions. No critical unresolved security or data-integrity issue accepted for release; if a prerequisite is blocked, document it instead of claiming completion. Maintain changelog, source/date, scope/status, CI run and screenshots where useful, limits, findings and deployed vs staged state. Local green CI does not constitute an independent ASVS audit, live provider connection or public production readiness.

**OpenLab — Built for Developers. Open for Everyone.**
