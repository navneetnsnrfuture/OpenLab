# OpenLab

<img src="web/public/openlab-logo.webp" alt="OpenLab logo" width="96" height="96">

**One Platform. Every Cloud. Endless Possibilities.**  
Open source · By **NSNR_LAB** · Apache-2.0

[Use OpenLab now](https://openlab.nsnrfuture.com/) · [Master specification](docs/master-specification.md) · [Implementation coverage](docs/coverage-matrix.md) · [15-phase roadmap](docs/roadmap-15-phases.md) · [Changelog](CHANGELOG.md)

OpenLab helps developers **understand their cloud, plan a project, compare technologies and calculate costs from real inputs** before spending money. It is local-first: no mandatory SaaS, AI, hosted database, account, telemetry or paid service. It never guesses current prices or promises universal free hosting.

**[Current working scope, 15-phase status and end-to-end use cases](docs/current-release-evidence.md)** · [v0.5.0-preview source release notes](docs/release-v0.5.0-preview.md) — dated, linked test evidence and explicit security/production gaps.

## Start here

| Your goal | Actual workflow in OpenLab |
|---|---|
| Build a website, SaaS, mobile app, ecommerce, food delivery, vehicle QR/parking/tow, SEO, payments, AI or video workflow | Choose the product, users and workload in **Build My Project**. Derive optional monthly requests, planned runtime, retained storage and transfer from explicit assumptions; unknown values stay unknown. Research suggested hosting options with official docs and costs. Open actual project-specific service walkthroughs for each candidate (explicit uncovered capabilities). Enter verified equivalent rates to estimate. |
| Understand AWS, Google Cloud, Azure, Oracle, Vercel, Supabase and more | **Cloud Learning**: 17 providers / 55 service walkthroughs, beginner/advanced setup, security, quotas, pricing and eligibility links. |
| Choose a database or technology | 65 technology guides, 24 deeper database profiles, 10 project playbooks and side-by-side comparison. |
| Find useful open-source code | Bounded public GitHub metadata/search by keyword/topic, category, stars/update, custom list; exact public metadata only, not code working-status or security verification. |
| Plan costs | Exact estimates from manual source-dated rates; 100–1m hypothetical scale scenarios; daily/monthly/annual/user estimates; verified recurring allowances/one-time credits; business, personal cloud and AI/GPU calculators. |
| Understand actual supplied data | Local sanitized billing CSV totals/charts, observed resource metrics and replacement arithmetic, HTTP log sample error/latency, CSV table profiles, duplicates, literal filter and spreadsheet-safe export. |
| Review risk | Static sanitized manifest/Docker/HTTP review, npm component-only unsigned BOM draft, pinned Python declaration inventory, optional local Cargo/uv default registry lock inventory and supplied exact OSV version matching; logical schema diff, declared outage/traffic/cache/storage simulations. No execution or automatic changes. |
| Developer tools | Exact lexical JSON, synthetic JWT decode-only, secure UUID v4, numeric cron, 14 official AI/GPU resource guides, plus local sanitized declared OpenAPI contract review (no endpoint calls). |

### Two deliberately different surfaces

**[Public browser workspace](https://openlab.nsnrfuture.com/)**: white-first self-hosted Poppins and dark toggle, optional tools lazy-load (controlled test 49.8% fewer decoded initial JS bytes; not wall-time guarantee), 12 project types and 36 validated product/provider walkthrough pairs with explicit missing capabilities, compact groups, five mobile shortcuts, searchable actual guides and 34 tool intents (217 indexed entries), scoped English/Hindi/Hinglish wizard help. Session Projects workspace with validated public-specific manifest, self-reported task/checklist and context transfer to Wizard. Dated Coverage & Roadmap separates tested browser, local and gated work. Public exact offline price source review, project stack review (46 curated SDK/framework hints across six use cases), Python component declarations/advisory matching, 12 curated text recipes with session collection and static sanitized OpenAPI declaration review (no execution or network test). Safe optional pure browser tools include finance, scale, table preview, allowance, failure/traffic, log/resource sample, developer utilities and schema/component inventory. Inputs remain in browser memory; explicit exports only. Public GitHub metadata is the sole explicit external network operation in these tools. No private API or cloud account credentials.

**Private local workspace**: 49 navigable sections across five groups. Docker + Next.js/TypeScript/Tailwind + FastAPI, localhost-only. Optional screens load on navigation; controlled initial decoded JavaScript 34.5% smaller than eager baseline (not measured wall time). Adds provider CSV mapping and conservative actual header suggestions, beginner explicit workload derivation helper, observed budget intelligence and before/after billing comparison, rate library and exact public rate-report native-unit review, static SQL advisor, local certificate/HTTP/hardware diagnostic report view, normalized DNS screening, AWS/GCP/Azure declared permission document review, visual sanitized IaC change-plan/migration review, project stack review of actual supplied sanitized declarations with 46 curated ecosystem hints and six product-specific checks, optimization, report shelf, migration (actual offline metadata comparison CLI)/batch policy/recipe dry runs, 12 source-linked text recipe use cases with session collection and a separate narrow local Ed25519 manifest verifier (CLI and local browser) and optional encrypted sanitized report archive (not a credential vault), project session plans with optional explicit unencrypted localhost-only browser snapshot and verified optional local-only CLIs. This is a single-user prototype, not internet-facing authentication or tenant isolation.

## Try the private workspace (Docker)

Requirements: Docker Engine + Compose, Python 3 for a generated local token. Do not publish the private app or its API to the internet.

```sh
git clone https://github.com/navneetnsnrfuture/OpenLab.git
cd OpenLab
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
# Add the generated token to .env as OCL_API_TOKEN; protect .env (chmod 600 on Unix).
docker compose up --build
```

Open **http://127.0.0.1:3000**. The private FastAPI engine stays on the Compose internal network. The dashboard checks configured browser origin and passes a server-only local token to the API. Do not expose private APIs, .env or token. Stop with `docker compose down`. Report/recipe shelves and project inputs retain across local tab navigation in-session; export JSON/CSV before refreshing or closing. Projects may optionally be explicitly saved/loaded in the private localhost browser profile (unencrypted; no credentials/customer data). Optional explicit local SQLite invoice snapshot CLI exists; see [API docs](docs/cost-engine-api.md).

## Actual local database and agent tools

The [Database metadata workspace](docs/database-metadata-workspace.md) reviews sanitized exact metadata-only local reports from the nine verified database inspectors. Search and expand columns/indexes/FKs, view Redis/Qdrant aggregates and export a normalized report. No database connection or row data is accepted. All nine actual isolated synthetic CLI outputs were tested against the exact browser parser; see contract CI links in the coverage matrix.

| Tool | What is verified | Scope |
|---|---|---|
| [SQLite snapshot inspector](docs/phase-sqlite-inspector.md) | Ordinary table/column/index/FK metadata and explicit selected preview, max 25 rows | POSIX trusted standalone offline snapshot only; read-only, no links/WAL/sidecars, no arbitrary SQL |
| [PostgreSQL inspector](docs/phase-postgres-inspector.md) | 8 actual tests against isolated PostgreSQL 18.7 | Direct loopback only; restricted role, metadata only, no row reads, no remote/Supabase |
| [MariaDB inspector](docs/phase-mariadb-inspector.md) | 10 actual tests against pinned isolated MariaDB 11.8.10 | Direct loopback, strict per-table SELECT grant profile, metadata only, protected password file; Separate from actual MySQL adapter |
| [MySQL metadata inspector](docs/phase-mysql-inspector.md) | 11 actual tests against pinned isolated MySQL Community 8.4.13 | Direct loopback, verified trusted CA/IP SAN TLS, strict scoped grants/read-only transaction, metadata only |
| [MongoDB metadata inspector](docs/phase-mongo-inspector.md) | 10 actual tests against pinned isolated MongoDB Community 8.0.40 | Direct loopback, dedicated scoped read role, fixed collection/index metadata, no document reads/Atlas |
| [Redis aggregate inspector](docs/phase-redis-inspector.md) | 10 actual tests against pinned isolated Redis OSS 8.4.10 | Direct loopback protected local auth, fixed PING/WHOAMI/INFO aggregate only, no keys/values or ACL verification claim |
| [DuckDB snapshot inspector](docs/phase-duckdb-inspector.md) | 9 actual tests against pinned DuckDB 2.0.1 | Trusted protected offline snapshot, engine-internal exact file allowlist, external access disabled, no application rows or arbitrary SQL |
| [ClickHouse metadata inspector](docs/phase-clickhouse-inspector.md) | 9 actual tests against pinned ClickHouse 25.8.33.6 | Scoped SHOW grants only, TLS loopback, readonly profile verified, no application SELECT or raw definitions |
| [Qdrant scoped metadata inspector](docs/phase-qdrant-inspector.md) | 7 actual tests against pinned Qdrant 1.21.0 | Trusted TLS, short-lived exact collection-read JWT, actual scope checks, reported collection aggregates only; no point/vector/payload values |
| [Optional CPU/RAM profile](docs/local-system-profile.md) | Actual CI across Linux/Windows/macOS, generic capacity and explicit unknowns | User runs locally; no GPU/disk/network/credentials or benchmark |
| [Rust offline plan validator](docs/phase-12-local-agent.md) | 12 tests, locked offline release build and actual synthetic CLI smoke | Declarative dry-run schema only; local browser plan generator produces exact tested Rust schema for explicit export. No execution, filesystem/network scanning, credential reading or cloud SDK. Not a vault, trusted auth broker or signed production agent. |
| [AWS public exact SKU rate reference](docs/aws-public-offer-reference.md) | Offline parser plus one actual official public regional AWSLambda static offer CI | Exact OnDemand term/dimensions from explicit downloaded local file, source/date/region/currency, no provider account/API or free/Spot/discount implication |
| [Azure retail rate reference](docs/azure-retail-reference.md) | Offline exact item parser and actual unauthenticated public retail source smoke; later 429, manual source smoke now | Manual exact meter, region, SKU and currency; no account billing API |
| [GCP catalog reference](docs/gcp-catalog-reference.md) | Synthetic exact official-schema parser tests | Operator-downloaded page only; no actual authenticated API request or price guarantee |
| [Local HTTP smoke](docs/local-http-smoke.md) | Actual isolated loopback server tests | Explicit 127.0.0.1 target only, HEAD by default, no response body/redirect/credentials; no remote scanner |
| [AWS read-only adapter notes](docs/providers.md) | Optional separate Cost Explorer CLI with mocked SDK tests | Operator-owned local read-only credentials and explicit fee awareness; no actual cloud data was requested in CI. |

No real user database or cloud account was accessed. No universal provider connector, real resource operation, automated deployment/migration, signed vault or hosted private service is established. Any future account access and mutation must be separately approved, isolated and verified.

## Evidence and roadmap

- [Public latest full test suite](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52438607330): desktop 1366, mobile 390 and narrow 320; synthetic workflow tests, exact arithmetic/validation; no private backend.
- [Local project workspace](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52424698136): create, save, task/readiness declarations, manifest import/export, actual wizard context and retained state. [All project/candidate walkthrough E2E](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52426261892), [offline plan builder CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52426267806). Local [combined developer/finance/twin CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52421028898), [observed metrics/log workflows](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52422080864), [backend 26 verified API/unit tests](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52413636375).
- [SQLite CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52423368643), [PostgreSQL CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52424607693), [MariaDB CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52425535839), [Redis CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52426483336), [MongoDB CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52427873977), [MySQL CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52428969023), [Rust CLI CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420663644).
- [AWS public source smoke](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52428265692) confirms actual official static AWSLambda regional offer format/selection, not price guarantee or account retrieval.
- [Current public runtime dependency advisory snapshot](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52439257122): 0 known npm production advisories and 14/14 backend PyPI pins checked with 0 nonwithdrawn IDs (2026-12-29 03:13 UTC, scope-limited; not full security audit).
- [Source release preflight](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52423603151): narrow exact public CSP/asset and private loopback checks, unsigned source/dependency hashes. Not independent security assessment/secret scan/signing, ASVS2 certification or deployed byte assurance.

The six macro product phases are mapped to the 15 engineering phases in [master spec](docs/master-specification.md), [coverage matrix](docs/coverage-matrix.md) and [roadmap](docs/roadmap-15-phases.md). Current modules are bounded verified starters, not complete enterprise product phases. We prioritize beginner education, safe useful evidence-based tools, actual local connector validation, then independently reviewed credential isolation and approved operations. OpenEdit is an [optional concept recipe](docs/openedit-agent-use-case.md), not an autonomous editing product.

## Contribute

Node 22+, Python 3.12+ and Docker are used for the local app. Run web checks: `cd web && npm ci && npm run lint && npm run typecheck && npm run test:unit && NEXT_TELEMETRY_DISABLED=1 npm run build`. Full Playwright browser tests need the private local web/API running as described in CI. See [API contract](docs/cost-engine-api.md), [architecture](docs/architecture.md), [CONTRIBUTING](CONTRIBUTING.md), [Code of Conduct](CODE_OF_CONDUCT.md), [security](SECURITY.md) and [current security evidence](docs/phase-15-security-evidence.md). Please add official sources, reproducible synthetic tests and explicit limitations. Never commit credentials/private data. An apparent zero cost, no security finding or marked checklist does not establish free eligibility, security or readiness.

Licensed under [Apache-2.0](LICENSE).

**OpenLab — Built for Developers. Open for Everyone.**
