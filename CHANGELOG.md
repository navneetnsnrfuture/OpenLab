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

### OpenEdit research guide (concept only)
Added video-editing workflow/resource references, 6 GB VRAM hardware caveats, explicit consent/privacy, safe future editor-adapter planning and public Repo Explorer presets. No separate editor repository, media processing, model execution, UI automation or claim of functionality.