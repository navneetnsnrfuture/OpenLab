# OpenLab roadmap — 15 phases and use cases

This is a product and implementation roadmap, not a claim that all features already exist. Phase 1 baseline verified at commit 3cbe9d639c471ea3a87f0e6092e10709b9bf8639. Phases 2–4 local starters verified at integrated commit 3811d1a3630800a7dffe41ee62786a2462266008; see changelog. Public-safe documentation site is live separately at https://open.nsnrfuture.com/lab. Every later phase begins in an isolated branch with synthetic fixtures; a phase becomes "verified" only when its documented scope, tests and limitations have been checked. Broader ambitions remain planned.

## Phase register

| Phase | Scope and use case | Acceptance evidence | Status as of v0.2 |
|---|---|---|---|
| 1. Knowledge and transparent cost workspace | Developer chooses PostgreSQL vs SQLite, enters official rates, imports actual invoice, calculates cost per user and scenarios, discovers GitHub repositories | 17 Python, 4 JS, 8 browser tests, build/audit, local Compose; no cloud changes | Verified starter |
| 2. Billing intelligence | FinOps operator reconciles real multi-cloud invoice export, identifies costly services/regions and tracks month-over-month changes and budgets without mixing currencies | Exact Decimal grouping, source mapping, missing-period/credit handling, parser bounds; no guessed savings | Verified local starter |
| 3. Project & database playbooks | Founder selects project type (ecommerce, SaaS, food ordering, editing/film, etc.), compares candidate stacks, operational tradeoffs, expected workload risks and official docs | Curated scenario-driven guidance, source links, reproducible search/filter, mobile UI | Verified local starter |
| 4. Static supply-chain and config review | Developer pastes package manifests or configuration and receives actionable inventory/unsafe-pattern checklist without executing code | Bounded parser and secret-redacted findings, malicious input tests; explicit no CVE/working claim | Verified local starter |
| 5. Database manager & query planning | Engineer reviews a query/schema and safe read-only diagnostics/runbook before tuning | No arbitrary SQL execution, injection tests, verified DB-specific suggestions; local agent review before actual connection | Planned |
| 6. Rate library & alternative comparison | Founder compares user-verified official prices for equivalent SKUs/regions/units, fixed/variable expenses and constraints | Decimal provenance, stale/unknown rate handling, no conversion or unsupported equivalence | Planned |
| 7. Architecture digital twin & what-if | Architect models component dependencies, runtime hours and scenarios before any deployment or migration | Deterministic model, dependency cycle handling, cost and availability caveats, no provider mutation | Planned |
| 8. Cloud credits and provider alternatives | Early founder researches official startup/free-tier/credit eligibility and local/self-hosted alternatives | Dated official links/eligibility checklists; no invented eligibility, discounts or automatic applications | Planned |
| 9. Local reporting & persistence | Team exports reproducible JSON/CSV reports and locally saves explicit billing snapshots with metadata | Local owner-controlled retention/delete/export, SQLite transactional tests; no secret storage | Partially implemented: v0.1 SQLite CLI and exports |
| 10. Repository inventory & scanner | Developer catalogs their public repo candidates, tracks metadata and optionally analyzes user-supplied files for setup/licensing/dependency fit | Bounded GitHub public metadata and safe local static input; no clones/executions or private token collection | Partially implemented: v0.1 public metadata/search |
| 11. Deploy & migration planning | Team generates dry-run migration steps, source/target checklist, dependency order, rollback and estimated costs | No cloud writes, execution, auto deployment, fabricated migration results; static checklist tests | Planned |
| 12. Local agent & credential isolation | Operator authorizes a least-privilege local provider account/profile (never root); agent reads permitted billing or usage with explicit cost controls | Agent threat model, Rust candidate, OS keychain/secure vault review, signed binaries, revocation/permission tests, no real accounts until separate approval | Planned; v0.1 AWS read-only CLI only |
| 13. Policy and automation previews | FinOps team drafts thresholds and schedules with notifications and simulated decisions before enablement | Explicit consent, dry-run evaluator, safe failure behavior, no resource stop/start/delete/write | Planned |
| 14. Community recipes & extension catalog | Contributors share reviewed, licensed, declarative cost recipes and planning checklists | Schema validation, provenance, no executable plugin installation or marketplace transactions | Planned |
| 15. Production readiness & security review | Operator decides whether to run beyond private localhost after independent review | AuthN/AuthZ, tenancy, secure sessions, data retention, audit, dependency/penetration testing, incident response, deployment controls, approval; no unhackable guarantee | Planned — independent review is a gate |

## Verification protocol

- Work in feature branches from the latest green main. Document implemented and deferred items separately; provide use cases, source/provenance, exact test runs and limitations.
- Use synthetic fixtures only unless a real public read-only source is explicitly permitted (e.g. public GitHub repository metadata); do not touch existing private accounts or credentials.
- Never call billable provider services without explicit owner authorization. No root credentials, SaaS dependency, mandatory AI, paid hosting, hidden telemetry or cloud resource mutation.
- Calculations use Decimal exact amounts, one currency at a time. Unknown values remain unknown, no fabricated savings or unsupported provider prices.
- New security tools are checklists and static parsers; not vulnerability scanners guaranteeing safety. Do not download/execute arbitrary code.
- Keep localhost-only deployment; independent threat modeling/audit and authorization before multitenant/public hosting. Do not claim security certainty.
