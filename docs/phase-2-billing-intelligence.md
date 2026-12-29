# OpenLab: Phase 2 – billing intelligence and explicit import adapters

All processing uses local, user-supplied data. No accounts are connected, no rate API is fetched, no automatic billing export is enabled, and no cloud resource is changed. These endpoints use the same local authenticated FastAPI boundary described in [the cost engine API contract](cost-engine-api.md). POST JSON, private X-OpenCostLab-Token; no direct browser access. The dashboard should call its verified same-origin server proxy.

## Use cases

- **Identify spend concentration:** upload a normalized bill; see net cost, gross positive charges, credits, ranked provider/service/region contributions and top positive-charge hotspots.
- **Budget review:** enter a monthly threshold in each actual billing currency. Flag observed spending near, at or over that threshold. Missing data remain unknown; this is not a forecast or declaration of complete invoice coverage.
- **Month-over-month review:** compare adjacent observed calendar months. Missing months don't become zero; negative or zero prior cost has no meaningful relative-increase denominator.
- **Provider CSV normalization:** explicitly map the headers of a long-form usage export or wide cost-by-time CSV. Keep the normalized JSON and original export/source mapping together. Never infer account-specific labels, currencies, resource IDs, rates or invoice totals.
- **Data quality check:** identify exact duplicate normalized rows, missing sources and missing periods; verify overlapping exports yourself before reporting actual spend. Exact duplicates may be valid line items and are never silently removed.

## POST /v1/billing/intelligence

Example request (synthetic data and amounts):

    {
      "records": [
        {"date":"2026-01-01","provider":"Example","service":"Compute","resource_id":"example-1","region":"test","currency":"USD","cost":"80","source":"Synthetic fixture"},
        {"date":"2026-01-01","provider":"Example","service":"Credit","resource_id":"example-2","region":"test","currency":"USD","cost":"-5","source":"Synthetic fixture"},
        {"date":"2026-03-01","provider":"Example","service":"Storage","resource_id":"example-3","region":"test","currency":"USD","cost":"100","source":"Synthetic fixture"}
      ],
      "budgets": [{"currency":"USD","monthly_limit":"100","warning_percent":"80"}],
      "expected_months": ["2026-01","2026-02","2026-03"]
    }

Required records are the same normalized rows returned by /v1/billing/import or the two mapping adapters below. Optional budgets and expected_months default to empty arrays. At most one budget per currency, 30 observed/budgeted currency codes combined, 120 calendar months, 10,000 records, 2 MiB overall JSON limit. Budget monthly_limit is a nonnegative decimal string and warning_percent is a decimal string >0 and ≤100 (default "80"). Inputs use exact decimal strings, not floats. expected_months must be unique valid YYYY-MM values; the report spans all observed and expected months and fills their intervening months. No rows are dropped to fit an expected range.

The result includes:

- kind = observed_billing_intelligence.
- currencies[] sorted by currency code. For each code: total (net), positive_cost, credits (negative sum), record_count, budget or null, months[], missing_months, by_provider/by_service/by_region, hotspots, sources and missing_source_rows.
- A budget-only currency without records has total/positive_cost/credits=null, not zero.
- Breakdown rows have name, cost (net), positive_cost, credits, record_count and share_percent. Hotspot rows use provider/service/region instead of name. Ranking is gross positive charges descending, then net and deterministic label ordering. Share is group positive charges / total positive charges ×100 (null if total positive charges are zero); credits are separate and may reduce net cost below zero. All monetary sums are exact. Ratios rounded half-even to 6 decimal places; group ratios can differ slightly from 100% when added after rounding.
- by_provider/by_service/by_region contain up to 100 entries each. hotspots contain up to 20 groups with positive charges. sources contain up to 100 user-provided source labels and their counts. group_counts gives total distinct qualifying entries; truncated[] identifies capped groups. Report totals include all rows even when lists truncate.
- For each calendar month: month, cost, positive_cost, credits, record_count, coverage, previous_month, change, change_percent, budget_limit, budget_status, budget_used_percent. If a month has no row for a currency, costs are null and coverage=missing; if rows exist even when their amounts sum to zero, result is observed 0 and coverage=unverified. Change is computed only when consecutive calendar months both contain rows; percentage requires a positive previous-month net cost. No interpolation, annualization or forecast.
- budget_status is null without a budget, unknown without rows, over above the limit, at_limit at equality, near_limit at/above the warning threshold but below the limit, otherwise within. These are observed net-spend indicators only. Budget-used percent is null at a zero budget limit and can be negative due to credits. In the example January observed cost = 75, February is unknown, March observed cost = 100. March versus February change is null, not a 100% increase.
- data_quality contains row_count, currency_count (observed currencies), observed_start/end (normalized dates), duplicate_rows (extra occurrences of exact normalized rows), missing_source_rows, expected_months, missing_months (global, absent in all data), coverage=not_verified. Per-currency missing months are separate. Data may omit taxes, credits, adjustments or resources, and incomplete periods are never confirmed complete. A zero charge row is evidence of a recorded zero, not necessarily zero cloud spending.

Keep the source CSV, mapping, billing account scope and coverage information private; refetch or reconcile directly with your invoice when needed.

## POST /v1/billing/map — long-form CSV adapter

Rows are individual charges. Every required normalized target (date, provider, service, resource_id, region, currency, cost) needs exactly one mapping: {"column":"exact CSV header"} OR {"constant":"user-confirmed label/value"}. Optional targets: usage with unit together, source. Mapping references are case-sensitive. No executable mapping rules, formulas, external URLs or schema guessing. Use constants only when the export scope or context truly establish their value, or an explicit label such as "not provided" for aggregate metadata.

Example:

    {
      "csv":"Date,Service,Cost,Location,Id,Currency\n2026-01-01,Compute,12.34,example-zone,resource-a,USD\n",
      "mapping":{
        "date":{"column":"Date"},
        "provider":{"constant":"Example"},
        "service":{"column":"Service"},
        "resource_id":{"column":"Id"},
        "region":{"column":"Location"},
        "currency":{"column":"Currency"},
        "cost":{"column":"Cost"},
        "source":{"constant":"Synthetic example"}
      },
      "date_format":"YYYY-MM-DD"
    }

date_format defaults to YYYY-MM-DD; also supported YYYY-MM, MM/DD/YYYY and DD/MM/YYYY. Choose intentionally; no ambiguous automatic dates. YYYY-MM normalizes to the first day of that month as a period key, **not an actual usage day**; mapping_provenance.date_granularity is month_start. Calendar date formats use day and strict valid dates.

## POST /v1/billing/map-wide — explicit cost-by-time CSV adapter

AWS Cost Explorer supports [downloading a cost-data CSV](https://docs.aws.amazon.com/cost-management/latest/userguide/ce-download-csv.html) with costs in columns and time in rows. Report labels depend on the selected grouping/settings. OpenLab supports explicit wide mappings, not a claim that there is a universal AWS export schema.

Example shape, intentionally synthetic and not an actual AWS-export header guarantee:

    {
      "csv":"Time,Compute (USD),Storage (USD),Total (USD)\n2026-01,10.25,5.75,16\n2026-02,11,6,17\n",
      "provider":"AWS",
      "currency":"USD",
      "date_column":"Time",
      "date_format":"YYYY-MM",
      "source":"Synthetic example, not live provider data",
      "cost_columns":[
        {"column":"Compute (USD)","service":"Compute","region":"not provided","resource_id":"aggregate"},
        {"column":"Storage (USD)","service":"Storage","region":"not provided","resource_id":"aggregate"}
      ]
    }

Each selected cost column becomes a normalized record per time row. Choose one declared currency per request, up to 100 distinct cost columns. Note that Total (USD) is deliberately **not** selected, to avoid counting total plus component charges. Remove footer rows (such as totals outside time rows) only after reviewing the export; no heuristic silently discards them. If a cost cell is empty or not a supported signed decimal string, the import fails rather than replacing it with a fabricated zero or silently omitting the row. This sample total is 33 USD, not 66 USD. Missing region/resource identifiers are explicitly user-provided aggregate labels. If a report groups by region instead of service, label its columns accordingly and use an aggregate service label where appropriate.

Both mapping adapters return the existing billing report shape (records, totals, row_count, assumptions), kind=user_mapped_billing and mapping_provenance with mode, exact mapping/source choices, date_format, date_granularity, mapping_is_user_supplied. The normalized CSV export can be generated by /v1/billing/export; raw mapping provenance and exact source values remain in JSON. Source labels on each row travel into intelligence reports. Exported CSV mitigates spreadsheet formula-like text; raw JSON values are not modified.

## Other provider exports

- **Azure:** Microsoft documents [cost details fields](https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/review-subscription-billing) and [account-type-specific usage schemas](https://learn.microsoft.com/en-us/azure/cost-management-billing/automate/understand-usage-details-fields). Some exports offer Date, ResourceId, MeterCategory, ResourceLocation, CostInBillingCurrency, BillingCurrency, Quantity and UnitOfMeasure. Inspect exact headers and date format before mapping. CostInBillingCurrency may represent cost before credits/taxes; select the intended billing field and ensure related credit/refund line items are correctly normalized without double-counting. Missing fields require deliberate aggregate labels or retained original records with manual review, never inferred resource metadata.
- **Google Cloud:** [Cost table CSV downloads](https://docs.cloud.google.com/billing/docs/how-to/cost-table) and [billing reports](https://docs.cloud.google.com/billing/docs/how-to/reports/charges-on-invoices) vary by view/account and may contain invoice metadata and footer totals. Export the wanted detail data, remove non-data header/footer material after review, map the actual long-form columns or explicitly selected cost columns. Cost metrics and discounts must be reconciled to the chosen billing view. Not an automated BigQuery export.
- **Supabase, Vercel, other platforms:** use an authorized downloaded billing export or manually prepare normalized rows from verified invoices. If no CSV export is offered, manually create the normalized CSV without inventing rates or charge line items. Do not paste API secrets or give OpenLab cloud permissions in the browser.
- **AWS CLI adapter:** the previous optional local SDK-based CE CLI remains separate; live API calls can incur fees and require explicit authorization by the account owner. No automatic querying is added here.

CSV limits: 1.5 million characters, exact unique nonempty headers (up to 256 columns), correct row widths, 10,000 normalized records, 2 MiB JSON body cap. Quoted CSV and UTF-8 BOM supported. All seven required fields must be nonempty; optional usage/unit paired. Costs must be signed decimal strings of the normalized precision, currency uppercase three-letter code; no currency conversion or automatic locale thousands/decimal punctuation handling. Preserve raw exports, resolve ambiguous values explicitly, and reconcile source totals. If a provider has precision or size outside this schema, normalize deliberately or split files without overlaps; exports and reposted records have the same request-body limit.

## Verification

Run python -m unittest discover -s backend/tests -v from repository root with backend/requirements-test.txt installed. All tests are synthetic. API tests exercise gross shares and credits, missing/zero periods, negative/zero trend denominator, thresholds, budget-only currencies, exact duplicates, group truncation, scope constraints, auth, explicit long/wide mappings, malformed dates/CSV, missing values, no guessed metadata and expansion limits. No live provider request, credentials, provisioning, rate verification, persistent server storage, automatic scheduling or financial recommendation is made.
