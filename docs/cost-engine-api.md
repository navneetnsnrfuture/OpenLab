# Local cost engine API v0.1

The cost engine is a FastAPI service. It does not read the host's AWS/GCP/Azure credentials, make provider HTTP requests, execute SQL from the browser, log payloads or mutate infrastructure. Reports are in-memory responses by default. Cost inputs and outputs are decimal strings, not JavaScript floats.

## Run

From the repository root:

    python -m venv .venv
    source .venv/bin/activate
    pip install -r backend/requirements.txt
    export OCL_API_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
    uvicorn backend.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers

Use the same generated token in the trusted Next.js server process (not NEXT_PUBLIC_). Never commit it, send it to the browser or place it in shared shell history. Docker build context: backend/. The backend container is non-root, listens on the internal Compose network, and must not publish a host port. Exact host allowlist defaults to localhost,127.0.0.1,api; configure OCL_API_HOSTS if needed. Public ingress is unsupported: a local-only dashboard is not a multi-tenant authorization system.

GET /health is unauthenticated and returns only {"status":"ok"}. All POST /v1 routes require the X-OpenCostLab-Token header and UTF-8 application/json. Direct browser Origin or Sec-Fetch-Site headers are rejected. No CORS permission, Swagger UI, cookies, default credentials or public API. Invalid JSON/duplicates, invalid Host, non-JSON bodies and request sizes over 2 MiB are rejected. Validation errors never echo arbitrary input.

For all amount, usage, hours and percentage values the accepted JSON string format is non-negative decimal notation with 1–14 integer digits and 0–12 fractional digits, no commas, exponent or leading zeros. Billing credits may be negative. Currency is a three uppercase-letter billing code; not verified against a currency registry; rates must use the same currency as the calculation. No currency conversion. Dates are ISO calendar dates YYYY-MM-DD.

## Endpoints

### POST /v1/calculate

    {
      "currency": "USD",
      "lines": [{
        "name": "Example compute",
        "quantity": "10",
        "unit_price": "0.20",
        "source_url": "https://example.org/pricing",
        "region": "example-region",
        "as_of": "2026-01-01",
        "unit": "hours"
      }],
      "users": 4,
      "revenue": "5"
    }

The example is synthetic arithmetic, NOT an actual provider rate. Supply actual published pricing link, date, unit and region yourself. URL is metadata only; the service validates its HTTPS shape but never fetches/verifies it.

Returns kind=estimate_manual_rates, currency, total, lines (original provenance and per-line cost), users, revenue, cost_per_user, profit, margin_percent, assumptions. Up to 100 line items. Cost = quantity × unit price. Profit = revenue − total of listed expenses (not necessarily whole business net profit). Ratio fields are rounded half-even to six decimal places, unknown/zero denominator yields null. Missing revenue or users yields null. Rates and totals preserve decimal precision. No taxes, discounts, transfer or other charges are assumed unless entered as line items.

### POST /v1/billing/import

    {"csv":"date,provider,service,resource_id,region,currency,cost\n2026-01-01,Example,Compute,resource-1,region,USD,1.23\n"}

Returns kind=user_imported_billing, row_count, records (normalized, optional fields null), totals (one exact sum per currency), assumptions. UTF-8 CSV must have unique header names, all seven listed fields, and optionally usage,unit,source; row field counts must match. Dates must be valid, all required strings nonempty, formula expressions rejected in numeric fields, negative costs represent credits. Text fields max 240 chars; control characters rejected. Usage and unit provided together or omitted. Limit 10000 rows and 1.5 million CSV characters (overall JSON body ≤2 MiB). Quoting supported, malformed quoting rejected. BOM accepted. No deduplication; imported charges may be provisional, delayed, overlapping or unverified. Service/region aggregation is not a resource-level inventory.

### POST /v1/billing/export

    {"records":[{"date":"2026-01-01","provider":"Example","service":"Compute","resource_id":"r-1","region":"region","currency":"USD","cost":"1.23","usage":null,"unit":null,"source":null}]}

Returns text/csv attachment. Validates rows again. Spreadsheet formula–like text is prefixed with an apostrophe; exact raw values remain in JSON reports. Numeric decimal fields are preserved. Export may be bounded by the same body limit. Reports can also be downloaded directly as JSON in the dashboard.

### POST /v1/scenario

    {"currency":"USD","fixed_monthly_cost":"20","variable_monthly_cost":"80","current_hours":"744","proposed_hours":"372"}

Synthetic result: current_total=100, proposed_total=60, savings=40, savings_percent=40. Other fields: kind, currency, fixed_monthly_cost, proposed_variable_cost, assumptions. Fixed expenses are not scaled. Variable expense assumes proportional runtime, rounded half-even to eight decimal places. Current hours must be >0 and all hour inputs ≤744. Proposed runtime can exceed current runtime and result in negative savings. Zero baseline means unknown percentage. This is an estimate, not a scheduler, commitment planner, uptime guarantee or automatic shutdown policy.

### POST /v1/recommend

    {
      "currency":"USD","monthly_cost":"42","resource_type":"VM",
      "cpu_avg_percent":"10","cpu_peak_percent":"25",
      "ram_avg_percent":"20","ram_peak_percent":"40","monthly_hours":"100"
    }

Synthetic example. Four utilization fields and monthly hours can be null. Average ≤ peak, percentages ≤100, hours ≤744. Returns kind=heuristic_review, monthly_cost, currency, resource_type and recommendations (title, reason, action, estimated_savings=null), assumptions. Unknown metrics prompt measurement; zero measurements prompt validation; peak ≥80% prompts capacity review. Potential downsizing screen only with CPU avg≤25%, CPU peak≤50%, RAM avg≤35%, RAM peak≤60% and at least one nonzero metric. Thresholds are screening heuristics, not universal safety limits. Every suggested change must be benchmarked against performance, availability, disk/network I/O, cost and business dependency needs. The engine does not claim measured savings or change resources.

### POST /v1/architecture

    {"workload":"analytics", "budget_monthly":"30", "currency":"USD","realtime":false,"offline":true,"database_preference":"embedded"}

Returns kind=architecture_guidance, workload, recommendations (technology, reason, tradeoffs), assumptions. Workload and database preference are free text (database preference nullable); budget nullable decimal string, realtime/offline actual JSON booleans. Evaluates workload keywords, offline/realtime constraints, database category and user-entered budget. Does not suggest live prices, guarantee capacity or deploy.

## Optional local SQLite snapshots

    python -m backend.ledger save --csv ~/private-bill.csv --db ~/private-bill.sqlite
    python -m backend.ledger report --db ~/private-bill.sqlite

Creates a new file exclusively (0600 on POSIX), rejects existing path and reads reports in read-only SQLite mode. Decimal strings remain exact in JSON records; no SQL generated from billing data. No persistence unless this explicit CLI is run. Keep files private, do not commit them; current snapshot is not encrypted at rest. Delete its local file when no longer required. Postgres/hosted persistence and encrypted credential vault are future, not claimed available.

## Optional AWS local read-only adapter

Manual CSV download/normalization is the no-API-call path. The adapter is independent of the web API and not automatically used. AWS Cost Explorer's API may incur charges per paginated request. See the official [pricing](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/) and [API reference](https://docs.aws.amazon.com/aws-cost-management/latest/APIReference/API_GetCostAndUsage.html). As of the reviewed documentation, each paginated standard request is billed; do not assume a free quota. Never run it unless the account owner has explicitly authorized access and possible charges.

Use only an existing least-privilege read-only profile scoped to intended billing data, with ce:GetCostAndUsage access; no root user, long-lived credentials pasted in shell or repository, no IAM provisioning by this tool. Review IAM policy and billing view access with your administrator. The SDK resolves the existing named local profile, with no secrets stored or shown by OpenCostLab.

    pip install -r backend/requirements-aws.txt
    python -m backend.aws_cli --profile existing-billing-read-only \
      --start YYYY-MM-DD --end YYYY-MM-DD --max-pages 1 \
      --output ~/private-aws-billing.csv --confirm-read-only --accept-api-fees

Date interval ≤31 days, end exclusive, no future dates. Defaults to at most one API page; maximum five explicitly permitted, no automatic retries. The adapter aborts rather than writes a partial report if the next page exceeds the budget. AWS CE UnblendedCost daily aggregated service/region records, including estimated status, no guessed per-resource IDs or combined usage quantities. Output is a new owner-only CSV on POSIX; no overwrite; not encrypted. If the provider emits a numeric format/precision outside the normalized contract, it fails instead of silently rounding. A failed request can still incur charges. The SDK Stubber tests use synthetic credentials and no network or real account.

Vercel, Supabase, GCP and Azure use the normalized manual CSV path in v0.1. No connected provider account, real billing history or automatic data synchronization is asserted. Provider-specific live adapters, least-privilege credential review, independent security audits and vault design are required before network-facing expansion.

## Tests

    pip install -r backend/requirements-test.txt
    python -m unittest discover -s backend/tests -v

All fixtures are synthetic. API tests use FastAPI's test client; provider adapter tests use botocore Stubber responses (no provider requests). Check CI for exact results. A passing test suite is not evidence of an unhackable service or a successful live AWS call.
