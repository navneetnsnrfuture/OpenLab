# OpenLab

**One Platform. Every Cloud. Endless Possibilities.**  
Open-source cloud cost and developer knowledge workspace by **NSNR_LAB**.

[Master specification v1.0](docs/master-specification.md) · [Implementation coverage matrix](docs/coverage-matrix.md)

OpenLab is a local-first, transparent planning tool for developers and small teams. It helps compare technologies, calculate costs from rates you supply, analyze invoices, and model architecture decisions. No mandatory SaaS, AI, Supabase, Firebase, or paid account is required.

**Public Build My Project workspace:** [openlab.nsnrfuture.com](https://openlab.nsnrfuture.com/). The separate static surface runs a light-first **Build My Project** wizard with explicit user/workload/budget and user-entered source-dated rates, [Cloud Learning Center](docs/cloud-learning-center.md) (17 providers/55 services with beginner/advanced instructions), browser-local estimate, normalized billing analysis, searchable guides, static review, safe developer toolkit and explicit bounded public GitHub metadata. It does not expose the private engine, cloud credentials or live provider accounts.

## Verified local releases: Phase 1–4 and v0.3 bounded starters

- Searchable technology directory with 65 entries, use cases, tradeoffs, setup/security and optimization tips, official documentation and pricing/license links.
- Side-by-side technology comparison.
- GitHub Repo Explorer: curated use-case presets, keyword/topic discovery sorted by stars or recent updates (10 per page, max 30 results), and custom 1–5 public repository names. Explicit GitHub REST API lookup of stars, update/push dates, archive/disabled state, license and description, 15-minute local metadata cache, search/filter, JSON export. Metadata is not a test of working code; no token or code execution. Rate limits and failures shown honestly.
- Decimal-based estimate builder with quantity, unit cost, currency, region, date and source for every rate. Optional cost per user and profitability.
- Validated normalized CSV invoice import, per-currency totals, JSON and spreadsheet-safe CSV export.
- Variable runtime vs fixed-cost scenario calculator.
- Rule-based utilization and architecture advice with explicit assumptions. No AI calls, invented prices or automatic provider mutations.
- Self-hosted, loopback-only Next.js/TypeScript/Tailwind web application and FastAPI engine. Financial data kept in current session; no cloud accounts, credential-entry UI, analytics, telemetry or persistent web database. Optional explicit local SQLite snapshots are available in the CLI. Repo Explorer only makes explicit public metadata requests.

The verified local release adds [billing intelligence and explicit provider mapping](docs/phase-2-billing-intelligence.md), [project playbooks and detailed database profiles](docs/phase-03-playbooks.md), and [browser-local static manifest/Dockerfile review](docs/phase-04-static-review.md). These are planning/screening features, not live cloud management, vulnerability guarantees or automatic deployments. The tested v0.3 local release includes SQL static review, exact equivalent-rate comparison, declared architecture what-if model, official credit research, session report shelf, migration and policy dry-runs, and declarative recipe validation. These are deliberately bounded planning tools. See [OpenEdit Agent concept guide](docs/openedit-agent-use-case.md) (research only, not an implemented editor or computer-use agent). See [15-phase roadmap](docs/roadmap-15-phases.md) and [verified changelog](CHANGELOG.md).

There is **no live universal cloud connector**. Provider connections use documented export/import workflows; an optional separate AWS Cost Explorer CLI requires explicit operator confirmation of possible API fees and user-provided read-only access. No cloud calls were made by development tests. The dashboard shows unfilled estimates as unavailable, never synthetic metrics as actual data.

## Quick start (Docker)

Requirements: Docker Engine with Compose plugin, Python 3 to generate a secret (or equivalent secure random generator). Do not publish this MVP to the internet.

```sh
git clone https://github.com/navneetnsnrfuture/OpenLab.git
cd OpenLab
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
# Put the generated value in .env OCL_API_TOKEN. Protect .env (chmod 600 on Unix).
docker compose up --build
```

Open <http://127.0.0.1:3000>. The engine is reachable only on the Compose internal service network. The dashboard checks the configured browser origin and passes a server-only local token to the API. This is a **single-user localhost threat model**, not public/multitenant authentication. Stop with `docker compose down`. Inputs are held in web memory; closing or refreshing the page clears them. Export reports before leaving if needed.

## Development

Use Python 3.12+ and Node 22+. See [API contract](docs/cost-engine-api.md) for backend setup and exact requests. For the web:

```sh
cd web
npm ci
npm run lint
npm run typecheck
NEXT_TELEMETRY_DISABLED=1 npm run build
```

Start the engine separately with a generated `OCL_API_TOKEN` and the matching server-only environment variable for the web process; set `OCL_API_URL=http://127.0.0.1:8000`, `OCL_WEB_ORIGINS=http://127.0.0.1:3000`, `NEXT_TELEMETRY_DISABLED=1`. Run `npm run dev` and open 127.0.0.1:3000. Never prefix tokens with NEXT_PUBLIC_. Verify with Python tests and Playwright described in CI.

## Import format

```csv
date,provider,service,resource_id,region,currency,cost,usage,unit,source
```

Required first seven fields; last three optional. Dates use YYYY-MM-DD. Currency codes are uppercase ISO-style three-letter identifiers; no conversion and no cross-currency totals. Signed credits/refunds are accepted in billing, not in cost estimates. Prefer redacted resource identifiers, not account numbers, personal data or keys. Import real records from your own provider export; the downloadable template has **no invented billing rows**. Check provider invoices: taxes, credits, rounding and commitments may differ from modeled estimates.

## Security and roadmap

Read [SECURITY.md](SECURITY.md), [architecture](docs/architecture.md), [pricing and scoring](docs/scoring.md), [provider integration notes](docs/providers.md) and [roadmap](docs/roadmap.md). The MVP cannot be assumed secure for internet-facing use; independent threat modeling, security review, audited authentication, authorization, encryption/backup, rate limits and tenant separation are prerequisites. Never store credentials in Git or browser fields. Local engine token is not a provider credential. No provisioning, cloud mutation or paid service activation.

Contributions are welcome under [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). Please include provenance, reproducible tests and any important limitations with your changes.

Licensed under [Apache-2.0](LICENSE).


### Latest verified learning and search increment

Local workspace: 17 providers / 55 service walkthroughs, 65 technology guides, 24 deeper database profiles, exact provider-to-wizard coverage, cross-workspace search and in-session wizard state restoration. [Local verification](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52418906583). Public site: global search across the current public directory and scoped English/Hindi/Hinglish wizard instructions; [public verification](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52418729048). Public expanded curriculum, licensed self-hosted Poppins typography and clearer walkthroughs are live and [verified](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419552375); additional tools are separate releases. All rates require verified user input; no private account access.

### Verified personal cloud, business and AI/GPU planning

Use browser-local exact decimal calculations for measured electricity/runtime/hardware cost, business monthly expenses and simple runway/break-even, and manually sourced AI token rates/local energy/theoretical weight size. Never infer actual capacity, prices, live account data or GPU fit. Missing amounts stay unknown; JSON export is explicit. [Core tests](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52418436583) and [integrated desktop/mobile CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419229976). Public optional finance tools also live and [verified](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419923294), browser-only.


### Verified local provider guidance, scale planning, charts

Prepare a scoped, non-executed import checklist for 17 providers (only optional separate local AWS CLI mock tested), then open real explicit billing mapping. Model five growth scenarios from measured workload rates and fixed/variable costs, explicit daily/monthly/annual and cost/user. Actual billing charts show observed per-currency net costs, missing months and net credits. Local mobile quick navigation and self-hosted licensed Latin Poppins. [Readiness/mobile CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419477968), [scale/fonts CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419487125), [combined chart CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419689607). No cloud requests, account credentials, actual infrastructure or guarantees. Public scale planning also live and [verified](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420827881).


### Verified local table inspection

Upload/paste authorized sanitized CSV sample and inspect actual column type hints, empty/distinct counts, possible unique candidates, duplicates, literal filters and text sort, preview pagination, profile-only JSON and current visible-row spreadsheet-safe CSV. [CI 52420028981](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420028981). No remote database connection or SQL execution; public equivalent is live and [verified](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420827881) with browser-only CSV file selection.


### Local Rust agent prototype (dry-run only)

The actual Rust CLI under `local-agent/` validates bounded closed-schema declarative read-only planning requests via stdin. It requires dry-run, exact operation grants/scope, fee acknowledgment for hypothetical AWS billing-only plan, and refuses credential access, cloud mutations, network, files, writes and unsupported operations. **It is not an executor, signed update mechanism, secure vault, credential broker or production agent.** [Reproducible locked offline build + 12 CLI/unit tests](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420663644); [unsigned Linux QA binary and checksum](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420663644/artifacts/18101343254). Read phase docs before use.


### Offline component inventory and advisory review

Inspect sanitized npm v2/v3 lockfiles, exact component occurrences, draft unsigned component-only CycloneDX JSON. Optional user-supplied OSV JSON explicitly listed version match, no range or live status evaluation. No matches never means no vulnerabilities. The public subtool also [verified live](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52425417074). [CI 52420702853](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420702853). No package execution or network.


### Verified local developer toolkit, free tier, outage/traffic models

Exact JSON formatting preserves lexical big numbers/duplicate-key guard, synthetic JWT decode only, random UUID v4/format validation, five-field numeric cron, sanitized HTTP/Docker static review, 14 official AI/GPU guide entries. [Integrated CI 52420999986](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420999986). Manually verified per-meter allowances, source-dated rates/fees, 0/custom budget, one-time verified credit scoped to selected month [CI 52421021502](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52421021502). Declared hard-dependency failure propagation/restoration order and explicit before/after traffic, cache, storage, price scenarios [CI 52421028898](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52421028898). No actual scheduling, migration, failover, provider eligibility, live outages, model execution or cloud operations. Public hardened developer toolkit and 14 AI/GPU guide directory also [verified live](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52421530078); public allowance/failure/traffic variants are also [verified live](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52422552983).


### Observed log sample analytics

Analyze authorized sanitized JSONL HTTP sample records, exact latency percentiles, status/error mix by generic service and observed time coverage. Export aggregates only; no live uptime, telemetry, request bodies, endpoints or provider reads. [CI 52421576567](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52421576567).


### Bulk observed resource review

Actual sanitized metrics CSV (up to 500 resource nicknames), separate currency totals, explicit unknowns, validated averages/peaks, review-only utilization heuristics and optional source-dated confirmed-equivalent replacement cost arithmetic. [Verified CI 52422080864](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52422080864). No actual cloud inventory access, resize, mutation or savings guarantee. Public observed log/resource sample counterparts also [verified live](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52423417621).


### Grouped local workspace

Actual modules organized by task; local mobile group selector and bottom nav, actual tool aliases and route search with keyboard support, verified rendered self-hosted Poppins. Public compact grouping and 5 mobile shortcuts, 24 actual tool intents and total 207 searchable guides/tools also [verified live across desktop/390px/320px](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52424440314). [CI 52422642941](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52422642941).


### Trusted local SQLite snapshot inspector

Actual POSIX-only stdlib CLI under `tools/sqlite_inspect.py`, explicitly supplied trusted offline standalone read-only SQLite snapshot. Bounded ordinary-table schema/columns/index/FK metadata, opt-in selected ordinary table max 25 rows, rejects links/WAL/sidecars and disallows arbitrary SQL/writes/extensions/virtual views. [11 real SQLite tests, CI 52423368643](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52423368643). Read exact [scope and safety limits](docs/phase-sqlite-inspector.md). No upload, remote/live DB, arbitrary malicious file guarantee or web exposure. Snapshot may be stale.


### Source boundary preflight (not independent audit)

Self-check regression for exact static CSP/headers, bounded reviewed public asset types and common credential markers, local Compose loopback/no privilege baseline, unsigned deterministic SHA256 source/dependency file manifest. [Actual preflight tests, CI 52423603151](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52423603151). See [security evidence and unresolved gates](docs/phase-15-security-evidence.md); not penetration testing, full secret detection, signed release, deployed byte verification or ASVS2 certification. Private internet-facing multi-user application remains unsupported.


### Local declarative schema comparison

Bounded sanitized logical schema JSON before/proposed diff, table/column/types/nullability/default/key/index/relationship review with potential breaking prompts. No live DB query, exact SQL compatibility or migration. Public schema subtool [verified live](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52425417074). [CI 52423839167](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52423839167).


### Local direct-loopback PostgreSQL metadata inspector

Optional local CLI with pinned psycopg dependency, explicit restricted read-only role and direct 127.0.0.1 TCP connection to an operator-authorized local PostgreSQL instance. Fixed scoped catalog metadata queries only, no table rows, arbitrary SQL, remote hosts, cloud credentials, elevated role/membership/write grants, or web credential collection. [8 actual isolated PostgreSQL tests, CI 52424607693](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52424607693). Read [scope and local auth setup](docs/phase-postgres-inspector.md); no TLS or remote Supabase connectivity claimed. Test data synthetic only, no user database accessed.


### Actual session project workspace

Create up to 20 project plans using real wizard types; editable task board, self-reported per-environment readiness, explicit save, strict versioned JSON export/import, and open saved context in actual Build My Project wizard. Input preserved across local tab navigation. [CI 52424698136](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52424698136) tests actual create/edit/save/wizard/retain/export/import desktop/mobile. Browser session only; no deployment, cloud operations, independently verified status or credentials.


### Local MariaDB metadata-only connector

Optional direct-loopback MariaDB CLI, strict limited explicit per-table SELECT grants, no PUBLIC/role/elevated/write scopes, fixed information_schema metadata only, protected operator-owned local password file, no row reads/arbitrary SQL/remote connection. [10 actual isolated MariaDB 11.8.10 tests, CI 52425535839](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52425535839), pinned test image. [Setup and limitations](docs/phase-mariadb-inspector.md). Does not imply MySQL compatibility or production permissions audit. No real user DB/credentials accessed.

**OpenLab — Built for Developers. Open for Everyone.**
