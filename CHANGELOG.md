# OpenLab changelog

## v0.1 — verified baseline (2026-12-28)

Former name OpenCostLab (same project/history). Main commit 3cbe9d639c471ea3a87f0e6092e10709b9bf8639. [Local CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52412233502), [cost engine validation](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52412233595), [actual browser screenshots](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52412233502/artifacts/18096824828). 17 Python, 4 JS, 8 browser tests, build, npm audit and Compose smoke passed. Actual public GitHub metadata and bounded search verified (not repository execution). Use cases: transparent Decimal manual estimate; cost per user/profit, mixed-currency bill import/export, fixed/variable scenario, measured usage advice, architecture guide; 59 technologies and repo comparison/search. No real cloud accounts or paid services.

## v0.2 Phase 2–4 verified local release (2026-12-29)

Phase 2: [backend validation](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52413366250) passed 26 Python tests on separate backend branch. Includes normalized long/wide explicit mapping, per-currency hotspots, provider/service/region, credits, calendar trends with missing periods, budgets and source/data quality. Integrated local UI and browser tests verified on desktop and mobile.

Phase 3: 10 project playbooks and 20 detailed database profiles, local search/filter/export and official source links. Verified integrated local UI and browser tests.

Phase 4: browser-only static manifest/lock and Dockerfile configuration review, limits, redacted export, no code execution, no CVE scan. Verified integrated local UI and browser tests.

See [15-phase roadmap](docs/roadmap-15-phases.md) for remaining steps. No public cloud manager, provider credentials, automatic resource mutation or independently audited security claim.

**Combined verification:** 3811d1a3630800a7dffe41ee62786a2462266008, [CI 52414113926](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52414113926) (10 Node tests, 12 desktop/mobile Playwright tests, lint/typecheck/build, npm audit zero reported vulnerabilities, Compose actual calculations and port isolation). [Backend CI 52413636375](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52413636375) 26 Python tests pass. [Actual UI artifacts](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52414113926/artifacts/18099848207). Public branch [CI 52414113992](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52414113992), static public site live at https://openlab.nsnrfuture.com/; calculator client-only, private API absent. Same original user-approved OpenLab logo (source preserved, optimized WebP in web). Existing X-OpenCostLab-Request and OCL_API_TOKEN remain compatible identifiers. No real billing/credentials or provider calls.

## v0.3 — Phase 5–14 bounded local starters verified (2026-12-29)

Local SQL heuristic review (no database connection); equivalent same-currency/unit manual rate comparison; manual architecture graph cost model; credit program official link shortlist; session report shelf; dry-run migration plan; policy threshold preview; declarative recipe validation. Local UI and combined CI verified. Phase 10 public repo metadata and static analysis are partial, full local agent/vault (12) and independent production audit (15) remain planned. All scope and use cases in per-phase docs.

**Combined v0.3 verification:** 62d8cc5051266df589be8002cc18f44301c775ba, [CI 52415063280](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52415063280): 32 Node tests, 16 actual desktop/mobile Playwright tests, lint/typecheck/Next production build, npm audit zero reported vulnerabilities, Docker Compose/loopback-only network and actual cost calculation. [Actual browser fixture/public metadata screenshots](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52415063280/artifacts/18100132601). Phase 5/6 independent [CI 52414829880](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52414829880) also green. Phase 2 backend remains 26 Python tests; exact code unchanged in v0.3. Program links checked 2026-12-29; credit amount/eligibility not guaranteed. New mobile workspace selector removes oversized navigation for many modules. No cloud provider accounts accessed, no database connections, no SQL/code execution, no automatic actions; local-only implementation and static public site are distinct, no production security guarantee.

### Public functional upgrade + OpenEdit concept (2026-12-29)
Live public browser workspace at https://openlab.nsnrfuture.com/ (private API absent). Static source 20c2e7aa8e5ed6d98f35d32f3bf7ca943c336d3d, [CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52415651629) 11 unit + desktop/mobile tests; [actual browser screenshot evidence](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52415651629/artifacts/18099523116). Browser-local exact normalized CSV estimates, 59 tech guide entries, 20 DB profiles, 10 project playbooks, static review and explicit bounded public GitHub lookups; no credential collection, local engine exposure or background network. GitHub network behavior tested via mocked responses to ensure only explicit clicks; real local metadata/testing documented separately. OpenEdit optional video editor workflow/resource guide and four repo presets local verified [CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52415779769), no actual editor agent or media/model execution. Versioned master spec and coverage matrix preserve 15-phase history.

## v0.4 — beginner-first wizard and Cloud Learning Center (2026-12-29)

Verified local source da1991499361290e54b1fced8823393f629b1ecb [CI 52417605565](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52417605565). Ten practical project types including QR/parking/tow, payment sandbox, ecommerce, delivery, SaaS, SEO, editing, AI, website, mobile. Explicit users, region/currency/budget, workload metrics, provider pricing/eligibility links and manual rates. Exact arithmetic, unknown values remain unknown, no fake free/price/sizing, comparison only complete equivalent scope. 13 provider and 47 service learning cards, beginner and advanced with reviewed-step export and source dated official links. Light default, dark toggle, approved original logo. [Learning guide](docs/cloud-learning-center.md).

Public static v0.4 source 8f560f157076a60615975c3a59140f95ec6b0676, [CI 52417437070](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52417437070), [actual screenshots](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52417437070/artifacts/18099444607). Production verified HTTPS https://openlab.nsnrfuture.com/ and /lab; white-default wizard, 12 project choices, workspace advanced tools, Cloud Learning Center, dark toggle, browser-only Developer Toolkit (JSON/JWT decode-only synthetic input/UUID/cron), OpenEdit concept/presets; no private API (`/api/health` 404), no provider account or credential, CSP allowlisted public GitHub only after explicit action. GitHub public lookup browser behavior verified with mocks; prior local actual public metadata smoke green. No extra paid infrastructure, no unrelated DNS, no cloud mutations. Master spec coverage remains staged; not every macro phase complete.
## v0.4.1 — 2026-12-29

- Local: provider curriculum expanded to 17/55; 65 technologies, 24 database profiles; global workspace search and preserved in-session wizard state. Every wizard hosting candidate must map to an actual guide. Verified exact [CI 52418906583](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52418906583).
- Public: keyboard/mobile global search, scope-labeled English/Hindi/Hinglish wizard help, retained in-memory state across guide navigation. [CI 52418729048](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52418729048), deployed to canonical https://openlab.nsnrfuture.com/; no private API exposed. Public expanded curriculum awaits independent deployment.

## v0.4.2 — 2026-12-29

Personal Cloud, Business Analytics, AI & GPU Cost actual local forms, exact BigInt decimal, unknown and zero distinction, JSON export, independent source/region/date required for supplied AI rates, theoretical weight lower bound not memory fit. [Core 44 Node tests](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52418436583); integrated [desktop/mobile smoke and local Docker](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419229976). Synthetic data only, no financial/cloud/device/model access. Public UI integration pending independent tests.

## Public curriculum and Poppins refinement — 2026-12-29

Public static site now reflects the same verified 17 cloud providers/55 service guides, 65 technologies, 24 DB profiles. Real provider-to-wizard mapping, shorter beginner-oriented text, visible safety caveats with expandable detail, licensed local Poppins Latin + Devanagari WOFF2 400/700, SIL OFL and source metadata included. [CI 52419552375](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419552375), actual desktop/mobile loaded fonts with no third-party font requests. Verified canonical HTTPS deployment. No privileged API or provider accounts.

## v0.4.3 — 2026-12-29

- Actual provider-specific read-only import readiness workflow with explicit operator declaration, export, click to real billing mapping, no credentials, optional AWS CLI separate/may incur fees; mobile bottom quick navigation. [CI 52419477968](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419477968).
- Local scale scenarios 100–1m users with explicit measured throughput, per-user/fixed volumes, source-dated flat rates, daily/monthly/annual/user costs and conceptual architecture diagram. Self-hosted licensed Poppins. [CI 52419487125](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419487125).
- Actual observed per-currency net monthly bars, exact bounded BigInt ratios, negatives/missing distinguishable, source table preserved. Combined [CI 52419689607](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419689607). Synthetic test records only, no provider access.

## v0.4.4 — 2026-12-29

Local actual CSV table preview: bounded authorized sanitized sample, column profiles, duplicate count, literal text filter/sorting/paging, metadata profile JSON and spreadsheet-safe visible CSV. [CI 52420028981](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420028981). Not a live database manager.

Public optional Finance Tools released with identical verified pure decimal cores for personal energy/hardware, monthly business analysis and source-aware AI token/energy/weight estimates. [Public desktop/mobile CI 52419923294](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419923294). Browser-only, no financial accounts, real device, inference, credentials or private API. Canonical HTTPS live.

## Phase 12 local Rust agent starter — 2026-12-29

Actual Rust CLI validates closed declarative stdin dry-run plans with exact operation grants/explicit scope, rejects unknown operations, credentials/network/filesystem access/cloud mutations; hypothetical AWS fee acknowledgment. Locked Rust toolchain/Cargo.lock, 7 unit + 5 executable CLI tests, fmt/clippy -D warnings, offline build/status and synthetic plan smoke [CI 52420663644](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420663644). Linux unsigned QA artifact available; no runtime execution, vault or credential broker. Phase 12 partial starter, independent security and signed updates pending.

## Offline component inspection — 2026-12-29

Local npm lock inventory, omitted-entry and occurrence counts, component-only unsigned CycloneDX draft, supplied OSV explicit listed version comparison with unsupported/ranges/withdrawn counts and no false safety claim. [CI 52420702853](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420702853) synthetic desktop/mobile, unit and local build. No code execution, credentials, actual CVE retrieval or full SBOM assurance.

## Public scale and dataset tools — 2026-12-29

Public optional 100–1m hypothetical scale planner and actual sanitized CSV local dataset inspection now use exact verified local pure cores. Desktop/mobile synthetic test with manual source-dated rates, unknown throughput/cost, actual selected local CSV, type profiles, duplicates, literal filter/pagination and formula-safe visible export. [CI 52420827881](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420827881), canonical HTTPS Vercel READY. No remote database, private account, upload, provider action or external API except existing explicit public GitHub metadata.

## v0.4.5 — 2026-12-29

- Local actual developer toolbox hardened exact JSON/JWT decode-only/synthetic confirmation, UUID, cron, static Docker/HTTP and 14 official AI/GPU directory guides. Core [52419839282](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52419839282), integrated [CI 52420999986](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52420999986).
- Manual source-based recurring free allowance, fixed/overage charges and one-time credit for one modeled month, exact budget, unknown vs zero. [CI 52421021502](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52421021502).
- Offline hard dependency failure model and before/after traffic/cache/storage/pricing scenarios. [Combined CI 52421028898](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52421028898). No actual infrastructure or credential access.

## Public developer toolkit and observed log sample — 2026-12-29

Public identical precise lexical JSON formatting, synthetic JWT confirmation/decode-only, secure UUID batch and validation, numeric cron, sanitized HTTP/Docker static hints and 14 official AI/GPU references. [CI 52421530078](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52421530078), HTTPS deployed. No code/inference/network except explicit GitHub tool.

Local observed sanitized HTTP JSONL sample analysis: nearest-rank latency, error/status proportions, per-service aggregates and coverage, export JSON. [CI 52421576567](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52421576567). Not live monitoring or uptime assurance.

## Bulk observed resource review — 2026-12-29

Actual bounded sanitized CSV resource metrics, duplicate scope/percentage/hours validation, low-utilization and peak review rules, optional equivalent sourced proposed cost. Per-currency totals, known partial subtotals and comparison count. [CI 52422080864](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52422080864) synthetic desktop/mobile and local build. No cloud inventory or mutation.

## Public free-tier and failure/traffic scenarios + grouped local navigation — 2026-12-29

Public exact manual recurring allowance and one-time selected month credit model, declared dependency failure/cycle validation and before/after traffic/cache/storage/rate scenario calculator. [Desktop/mobile CI 52422552983](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52422552983), HTTPS live; not actual eligibility, outage or provider operation.

Local grouped sidebar/mobile optgroup+bottom navigation, search actual workspace tools via intent aliases plus real guide index, Enter/Escape, rendered bundled Poppins verified. [CI 52422642941](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52422642941).

## Trusted local SQLite database starter — 2026-12-29

Optional standalone POSIX-only CLI for explicitly chosen trusted immutable rollback-format SQLite snapshot; mode=ro, strict authorizer, ordinary tables only, catalog metadata, explicit bounded selected preview max25. Reject symlink/WAL/sidecars/virtual/shadow/view paths and unsafe statements; no arbitrary SQL or remote DB. [11 exact SQLite integration tests, CI 52423368643](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52423368643). Synthetic local fixtures only; no cloud or user database accessed.

## Public observed sample tools and Phase 15 source preflight — 2026-12-29

Public exact local sanitized HTTP JSONL log and generic resource metrics CSV tools, actual local file selection, filtering/export, observed latency/errors and exact source-dated comparable cost difference. Synthetic [CI 52423417621](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52423417621), HTTPS deployed. No actual telemetry/provider access or uploaded data.

Source security preflight narrow static policy/network/container/asset/credential markers, deterministic unsigned public source/dependency hashes. [CI 52423603151](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52423603151). Not full audit, signature, deployed artifact assurance or production readiness; review remaining gates in docs/phase-15-security-evidence.md.

## Local logical schema comparison — 2026-12-29

Bounded sanitized schema JSON version 1 before/proposed diff with identifier/reference/duplicate-key checks and explicit potential breaking table/column/logical type/default/nullability/PK/index/FK changes. [CI 52423839167](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52423839167). No SQL, database mutations, exact dialect compatibility or actual migration.

## Actual local PostgreSQL metadata-only connector — 2026-12-29

Optional direct loopback PostgreSQL CLI, pinned psycopg, scoped restricted role, verified read-only transaction and fixed catalog metadata queries, no table data/arbitrary SQL/remote hosts/credentials in web. [8 exact actual isolated PostgreSQL 18.7 tests, CI 52424607693](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52424607693). Synthetic local cluster only, no user DB/cloud access, no remote transport-security or universal DB compatibility claim.

## Public compact workspace navigation — 2026-12-29

Four public workspace tool groups, five mobile bottom shortcuts, remembered selected tab, visible tab keyboard arrows/Home/End, 24 actual tool intent search entries (207 total), exact destination control/heading focus. White Poppins wizard remains primary. [Desktop 1366, mobile 390 and narrow 320 full regression CI 52424440314](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52424440314); private local CI and source boundary preflight separately green. HTTPS deployed. No new data/network/backend.

## Session project workspace and wizard continuity — 2026-12-29

Local actual bounded project plans, editable custom tasks/status and environment readiness self-reported, versioned manifest export/import with duplicate-key/unknown-field validation and replacement confirmation, opens saved context in actual wizard and retains in-session inputs across all tabs. [CI 52424698136](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52424698136). No cloud deployment or verified release status.

## Actual local MariaDB metadata-only connector — 2026-12-29

Optional pinned PyMySQL local direct loopback tool, restricted per-table SELECT grant validation and verified read-only transaction, protected password file, fixed ordinary InnoDB catalog metadata only; no actual table rows, arbitrary SQL, remote hosts or user DB. [10 isolated MariaDB 11.8.10 integration tests, CI 52425535839](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52425535839), pinned test image. MySQL unverified.

## Public schema comparison and component inventory subtools — 2026-12-29

Public browser-local logical schema diff and sanitized npm component inventory, unsigned component-only BOM and user-supplied explicit OSV version matching, collapsible existing Dataset/Static Review surfaces, 27 actual search intents / 210 entries. [Desktop/390/320 CI 52425417074](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52425417074), local/preflight separately green, canonical HTTPS deployed. No actual DB/query/migration, live vulnerability lookup, range evaluation, account credentials or data upload. No matches never means no vulnerabilities.

## Actual local Redis aggregate inspector — 2026-12-29

Optional direct loopback Redis OSS metadata/aggregate tool, pinned redis-py, protected local password file, fixed PING/ACL WHOAMI/INFO memory/stats/keyspace, bounded selected numeric counts with unknowns, no key names/data, ACL GETUSER/config/writes. Dedicated operator ACL required; WHOAMI only identity, not privilege audit. Synthetic least-privilege ACL denial tests and actual isolated pinned Redis OSS 8.4.10 [10 tests CI 52426483336](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52426483336). No real user credentials/DB, no remote/cloud.

## Project deployment walkthroughs, offline plan builder and local capacity utility — 2026-12-29

Local actual source-linked service capability recipes for every wizard project/provider pair; explicit missing capabilities requiring separate design, provider beginner/advanced and per-service source/cost/security, export JSON. [CI 52426261892](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52426261892). No deployment/credentials or fit guarantee.

Browser closed enum exact Rust schema plan builder/explicit JSON export; Node compares real CLI-tested examples, browser synthetic local/AWS hypothetical tests. [CI 52426267806](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52426267806). Does not execute or authorize provider actions.

Optional CPU/logical cores/physical memory report, generic OS/architecture only, unknowns, actual Linux/Windows/macOS CI 52425954139 (see workflow status evidence). No user machine, GPU/disk/network/credential probing or benchmark.

## Actual local MongoDB metadata inspector — 2026-12-29

Optional pinned direct-loopback scoped MongoDB read-role CLI, fixed connectionStatus identity/role + ordinary collection/index metadata, bounded batches, no document reads, pipelines/validators/raw index options, arbitrary commands or Atlas/remote. [10 actual isolated pinned MongoDB Community 8.0.40 tests, CI 52427873977](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52427873977), wire-command monitoring and synthetic role denial. No user database/credentials accessed.

## Local billing mapping and community recipes — 2026-12-29

Conservative actual CSV header mapping assistant with recognized exact labels, ambiguous cost and date guards, manual correction and explicit existing API normalization. [CI 52427200136](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52427200136). No automatic provider schema/price/semantics assumptions.

12 actual OpenLab-authored source-linked declarative recipes, search/filter/load, duplicate-key guard, session collection/import/export/removal, report and recipe state retained across tabs. [CI 52427748489](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52427748489). No executable recipe, marketplace, external fetching or automatic actions.

## Actual AWS public price reference — 2026-12-29

Optional offline exact service/region/SKU/currency OnDemand dimensions extractor from explicitly downloaded official AWS regional JSON, source/version/publication/hash, tiered ranges preserved, no collapsed unsupported rates or provider credentials/free/Reserved/Spot guarantee. Synthetic tests and actual bounded official static document GET (not paid AWS account/API) succeeded [CI 52428265692](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52428265692): AWSLambda us-east-1 offer version 20261210235912, publication 2026-12-10T23:59:12Z, public selected SKU PMC9N5C923BP22G8, one dimension, file SHA256 5b2f24ba2b65007ee0aac6ecf5d75e5db81f88b3333a4073bf552cddee394db2. Actual rate not hardcoded or guaranteed. Local CLI never fetches network, source URL operator-declared and local bytes hashed.

## Public session Projects workspace — 2026-12-29

Actual browser-only public-specific v1 project plans (12 product types, 4 currencies), editable task/readiness self-report, save/discard, strict import replacement, JSON export, guarded context transfer to actual wizard with other workload/rate inputs blank. Distinct from local manifest, incompatible format refused. [Full desktop/390/320 CI 52426696625](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52426696625), local and preflight separately green, canonical HTTPS deployed. 28 actual tool intents /211 entries. No persistent storage, credentials, account or actual deployment.

## Actual local MySQL Community metadata inspector — 2026-12-29

Optional separate MySQL 8.4.13 direct-loopback tool, pinned PyMySQL, operator trust-specific CA/TLS1.2+ IP SAN verified, protected password file, restricted explicit per-table SELECT/no roles/mandatory grants, verified read-only transaction and fixed information_schema metadata only. [11 actual pinned isolated CI tests 52428969023](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52428969023) including wrong CA/hostname, write/cross-db denial and command spy. No table rows/raw expressions, remote/user DB or actual credentials.

## Local declared API contract review — 2026-12-29

Actual browser-local sanitized OpenAPI 3.0/3.1 JSON, declared paths/methods, effective global/operation/optional/unresolved security requirements, declared response classes and review prompts. No endpoint requests or reference fetching, credential data or claim actual security. [CI 52428858536](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52428858536) synthetic unit and browser.

## Public practical deployment walkthrough — 2026-12-29

Optional collapsed step in primary wizard maps all 12 public products × 3 actual candidate providers to existing official service guides, explicit missing auth/payment/maps/telephony/realtime/external-data/GPU capability areas, product local setup and provider beginner/advanced steps. Actual walkthrough export and provider lesson preserves wizard input. [36 pair validation and desktop/390/320 CI 52429009101](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52429009101), local/preflight separately green, canonical HTTPS live. No actual deployment, provider connection or complete architecture/free guarantee.

### Additional tested bounded implementation

- Public Coverage & Roadmap: dated actual public/local/gated scope and evidence, not completion percent. [Public CI 52430098800](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52430098800), live at canonical site.
- Azure retail reference: exact offline item parser and actual bounded unauthenticated public static retail price smoke [52429121689](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52429121689). GCP catalog offline parser [52429657835](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52429657835) uses synthetic official-format data only, no real API request. No account credentials or provisioning.
- Loopback HTTP smoke: explicit authorized local endpoint only, actual synthetic server [52429956909](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52429956909), no remote scanner or response bodies.
- DuckDB trusted snapshot inspector: actual engine 2.0.1 [52430626381](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52430626381), metadata only, no arbitrary SQL, no hostile-file sandbox or external read; engine-internal allowlist and sidecars validated.

### Further local verified starters

- [Batch policy preview](batch-policy-preview.md) evaluates bounded rules against user-supplied sanitized observation reports, e.g. high cost/CPU and explicit insufficient data/currency mismatch, disabled and paused states. Review flags only; no action, notification or schedule. [CI 52431253326](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52431253326).
- [ClickHouse metadata inspector](phase-clickhouse-inspector.md) tested 25.8.33.6, exact image digest, TLS loopback IP SAN and trusted CA, metadata-only SHOW grants without app SELECT, active readonly/profile verification, no application rows or arbitrary query. [CI 52431551807](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52431551807). Synthetic container only.
- Azure public retail source smoke passed 52429121689; later main recheck encountered HTTP 429, now manual to respect rate limit. Offline parser remains automatically tested.

- Public browser community recipe library (12 curated, source-linked use cases, strict session text import/collection/export, no executable plugins) and sanitized OpenAPI contract review (declared methods/security/status codes only, unresolved references, no endpoint requests/auth proof). Public workspace scope 11 public / 14 local / 5 planned categories; 31 tool intents/214 indexed items. [CI 52431714297](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52431714297), canonical public deployed.

- Local [Database metadata workspace](database-metadata-workspace.md) validates exact metadata-only report schemas from eight tested inspectors (SQLite, PostgreSQL, MariaDB, MySQL, DuckDB, ClickHouse, MongoDB, Redis). Filter objects and actual reported fields, indexes, FKs/aggregates; explicit JSON export. Rejects unknown keys, duplicate JSON, SQLite row previews and unsafe numeric precision; no DB credentials, connection, app records or SQL. Tested synthetic report contracts and actual desktop/mobile UI [52432191406](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52432191406).

- [Qdrant metadata inspector](phase-qdrant-inspector.md): actual pinned Qdrant 1.21.0 [CI 52432635102](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52432635102), trusted direct local TLS, strict signed-token claim shape and server verification, authenticated exact collection read scope; no vector/payload/point values or actual user credentials. Runtime GET only; synthetic write-denial fixture. Not independent signature validation or full permission audit.

- Actual CLI-to-browser metadata export contract: nine isolated synthetic real engine CLI outputs validated by exact JS parser. [SQLite 52433389705](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433389705), [Postgres 52433143615](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433143615), [MariaDB 52433143651](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433143651), [MySQL 52433143575](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433143575), [Redis 52433143620](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433143620), [Mongo 52433143613](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433143613), [DuckDB 52433143582](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433143582), [ClickHouse 52433143707](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433143707), [Qdrant 52433143611](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433143611). Qdrant collection aggregate metadata supported; SQLite actual opted-in row preview rejected. No user DB accessed.

- [Offline public price source review](public-price-reference-workspace.md): exact AWS/Azure/GCP parser-report native-unit quantity×flat candidate only, duplicate/malformed/tampered candidate and unsupported source refused. Declared source/date/hash not authenticated, no provider request, current price or total deployment claim. GCP synthetic source only. [Local CI 52433565121](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433565121).
- [Offline migration-readiness report comparison](phase-offline-migration-readiness.md): bounded exact two metadata reports from SQLite/Postgres/MySQL/MariaDB/DuckDB/ClickHouse; explicit bijective mapping required when unknown/renamed, compare coarse type/nullability/generated/key/engine flags, no compatibility conclusion or SQL mutation. Always manual review. Actual SQLite/DuckDB synthetic reports and other documented format fixtures [CI 52433753734](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433753734). No real data or database writes.

- Public exact offline price source review at canonical site: AWS/Azure/GCP sanitized public parser reports, exact source dimensions, supported flat native-unit arithmetic only. 32 tool intents/215 indexed entries, 12 public/14 local/5 gated scope categories. [Public CI 52433454031](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52433454031), actual static deployment. No provider calls or guarantee, syntactically valid substituted hash cannot establish original authenticity; GCP synthetic format only.

- Actual Python offline source extractors → exact identical private/public JS price calculators: [cross-language CI 52434583503](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52434583503) four tests (AWS, Azure, GCP synthetic official-format source outputs and core byte equality). Quantity arithmetic verified from real extractor result; no external source/account retrieval in contract CI.

- [Python declared components](python-components.md): bounded exact named pinned declaration subset, normalized names, conflicts and omitted raw syntax, curated SDK hints, optional supplied explicit PyPI OSV version strings; no installs, resolver, ranges, real CVE or security guarantee. Existing npm/static JSON rejects decoded duplicate keys within bounds. [Integrated CI 52434483159](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52434483159).
- [Ed25519 offline recipe-manifest verifier](phase-offline-recipe-signature.md): actual synthetic signed bytes, strict closed declarative operations, detached 64-byte signature, independently trusted operator-supplied public key fingerprint, no execution/publisher trust/signing/private signing key. [CI 52434793138](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52434793138) 8 cryptographic/file-boundary tests. Separate from existing free-text Recipe Desk; no marketplace.

- [Offline TOML lock inventory](phase-offline-lock-inventory.md) stdlib bounded trusted local Cargo v4 and uv v1 revision 3 exact default registry declarations only. Actual checked-in Rust agent Cargo.lock and synthetic uv schema, 6 tests [52435335402](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52435335402); omit alternate/local/git/private sources count only, no install, code execution, vulnerability/provenance/installed/SBOM claim.

- [Static project stack review](project-stack-review.md): actual supplied sanitized npm direct and pinned Python declarations match 46 curated known framework/SDK/data/media/payment library hints, 6 intended product use cases with official source docs, workload/cost/security review prompts and path to Wizard. No raw npm version specs, scripts/private module IDs/source URLs exported; unknown counts only, no remote repo code fetch or runtime/build/billing proof. [Local CI 52435313428](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52435313428) pure/desktop/mobile/build checks.

- Public Python exact declared component/advisory review and strengthened JSON duplicate guard now live [CI 52435135897](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52435135897), 33 tool intents/216 index entries, 13 public/14 local/5 gated scope categories. No install/resolution/current CVE claim.
- Optional [offline encrypted sanitized report archive](phase-offline-report-archive.md) actual AES-256-GCM + fixed Scrypt/authenticated version/header, owner-private file/atomic no-overwrite, hidden terminal-only passphrase, no plaintext on wrong pass/tamper; [CI 52435815658](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52435815658) 8 actual synthetic crypto/file tests. Not cloud credential vault; no secret detection, secure erase/memory or independent audit claim. Operator must sanitize and protect files.

- [Measured local workspace loading](local-workspace-load-profile.md): same-source controlled Playwright initial decoded JS 944,003→618,400 bytes (34.5% fewer; chunks 7→9), optional metadata/price code not initially fetched. Baseline 52435385062 and lazy 52435441503 green; final integrated stack 618,868 bytes / 9 chunks desktop and mobile, actual metadata load +1 chunk [52436312869](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52436312869). Not transfer/wall-time speed claim. Lazy optional routes preserve interactions.
- [Offline public certificate metadata](offline-certificate-inspection.md): real synthetic X.509 tests [52436007593](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52436007593), explicit trusted local single PEM, fingerprint/key/validity/SAN count and exact optional identity match, no private key/raw names/endpoint/chain/trust/revocation verification.
- [Offline IaC plan review](phase-offline-iac-plan-review.md): strict sanitized aggregate action/replacement/drift counts from explicit guarded plan JSON, no raw addresses/values/config/credentials; actual genuine isolated network-disabled OpenTofu 1.12.13 built-in terraform_data plan fixture [52436572027](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52436572027), Terraform schema synthetic only. No live cloud provider/backend/apply or cost/security certainty.

- Public initial-load controlled measurement and lazy optional tool loading: baseline [52436340983](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52436340983) vs candidate [52436572495](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52436572495), same uncompressed local static test fresh desktop1366/390/320 contexts, 52→22 initial JS requests, 404,017→202,744 decoded JS bytes (-49.8%), 57→27 subresources, 530,359→320,330 subresource bytes (-39.6%). Actual failed optional module + explicit retry tested; initial-load guard 25 requests/220k decoded bytes. [Final public CI 52437262593](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52437262593), canonical deployed. Not real latency or network timing guarantee.

- Local visual **Migration metadata review** and **IaC plan review** import only sanitized exact local CLI outputs. Actual migration CLI contract [52437250701](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52437250701), genuine isolated OpenTofu CLI→JS aggregate contract [52437585709](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52437585709), combined desktop/mobile [52437585386](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52437585386). Manual review only; no DB connections, SQL, plan execution, approval or raw plan/rows. Exact integer lexical guard added to DB metadata/migration viewer; all nine real isolated engine contract reruns green, no rounding of input counts (including exponent/negative zero/fraction false integer refusal).

- [Beginner workload assumptions helper](workload-assumptions-helper.md) integrated private Wizard: explicit per-user daily requests and active days, planned instance runtime, retained entities/storage, decimal KB response and other transfer. Exact derives 100 users×5×20→10,000 monthly requests / 100 per user, example 2.5 GB; no inferred capacity/free, blank Unknown; apply known fields only, conflicting entered fields require confirmation, stale active user factor blocked. Actual desktop/mobile [52437649786](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52437649786).

- Public actual project Stack review live [52438607330](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52438607330), 46 curated known direct npm/pinned Python component hints and 6 use cases with actual supplied sanitized declaration review, filter/export/official docs. No repo code fetch, script execution, cloud use or billing proof. Lazy loading budget/retry preserved, 34 intents/217 index items, 14 public/14 local/5 gated scope groups.

- [Explicit local project snapshot](local-project-snapshot.md): private localhost browser profile only, default session unchanged, explicit consent to save/load/replace/remove unencrypted validated sanitized plan snapshot, refresh/load/clear actually tested [52438688774](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52438688774). No automatic load/sync, credentials, encryption/durable backup claim.
- [Public repository runtime dependency advisory snapshot](public-dependency-audit.md) actual current npm and PyPI public source checks [52439257122](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52439257122) 2026-12-29 03:13 UTC: 0 known production npm source advisories; 14/14 exact backend PyPI pins checked, 0 nonwithdrawn IDs, none unavailable. No private input, auto-fix, paid account, independent full security or no-hack guarantee.

- [Observed billing before/after comparison](bill-comparison.md): two actual sanitized normalized CSV imports validated through local FastAPI; per-currency/provider/service/region exact net/gross/credits and delta, missing groups unknown, percent only positive prior net, chronological window/operator assertion and no causal savings claim. Actual browser→API synthetic fixture desktop/mobile [52438984689](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52438984689) green.

- [Focused actual 320px local accessibility/responsive smoke](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52439800195), 6/6 real Chromium cases desktop/mobile profiles forced 320 CSS px, production Next build. Default white/dark toggle and sample solid text/background contrast ≥4.5, keyboard skip/main focus, visible named controls, selected actual wizard/learning/projects/metadata/other route states, long-table/document overflow/footer checks. [Screenshots](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52439800195/artifacts/18110114234). No full WCAG/accessibility certification or real device/assistive technology claim.

- Local final visual [cloud permission document review](cloud-permission-review.md), [signed manifest verification](phase-offline-recipe-signature.md), [diagnostic report view](local-diagnostic-report-view.md) and [DNS record review](local-dns-record-review.md) integrated desktop/mobile [52439856563](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52439856563) green. Actual local browser Ed25519 synthetic key/file verification and tamper refusal; exact Python/WebCrypto parity [52437678749](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52437678749). Actual synthetic certificate/HTTP/hardware CLI report parser [52438168663](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52438168663). DNS 7-type normalized static review [52439856604](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52439856604), AWS/GCP/Azure static counts/case redaction [52437903079](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52437903079). No raw plan, keys, identity/hostname/TXT values, credentials, remote DNS or cloud operations; no trust/effective permissions/security claim. Local version label v0.5.0-preview (source preview only).

## v0.5.0-preview — source preview freeze (2026-12-29)

Public optional explicit workload assistance and local 49-section workspace. Added source-aware observed bill before/after comparison (not proven savings), explicitly local-only unencrypted project snapshots, static permission-document/DNS review, actual sanitized CLI diagnostic report viewer, exact closed Ed25519 manifest review, narrow 320px accessibility verification, canonical link and scoped production dependency advisory preflight. Existing actual isolated nine database engines and offline migration/OpenTofu contracts retained. [Final public candidate CI](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52440505977), [expanded local integration](https://github.com/navneetnsnrfuture/OpenLab/actions/runs/52439856563), [scope, actual use cases and remaining limits](docs/release-v0.5.0-preview.md). Exact final source integration CI is attached to the GitHub source prerelease after verification; no signed binary or production-security claim.
