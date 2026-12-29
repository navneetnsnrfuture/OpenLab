# Google Cloud public Catalog offline SKU reference

Official source: [Cloud Billing Catalog API — services.skus.list](https://docs.cloud.google.com/billing/docs/reference/rest/v1/services.skus/list), [public pricing retrieval guide](https://docs.cloud.google.com/billing/v1/how-tos/catalog-api). That API requires the operator's authorized access/API key or OAuth. OpenLab does **not** request, create, store or use credentials, and actual source response was **not fetched**. Only official schema-based synthetic tests run here.

Use case: operator separately acquires an authorized public first-party SKU response page, sanitizes it (no credentials, private/custom account pricing, account IDs), chooses exact public service/SKU, offered region, currency and effective timestamp. Run local stdlib extractor:

    python tools/gcp_catalog.py --file PATH_TO_SANITIZED_PUBLIC_SKU_PAGE.json --service SERVICE_ID --sku SKU_ID --region EXACT_REGION --currency USD --effective-time RFC3339_Z --source https://cloudbilling.googleapis.com/v1/services/SERVICE_ID/skus --as-of YYYY-MM-DD

Source URL must be exact endpoint *without* any query/key/token; never paste the authenticated request URL. Max 4 MiB/5,000 SKU records/50 pricing history entries/100 tiers. Exact Decimal Money units/nanos, usage unit/display quantity/base unit conversion factor and ordered tier starts. No currency conversion or display quantity price multiplier, no tier/aggregation billing calculation, free tier/account pricing/discount assumption. Single-tier candidate only explicit OnDemand/zero start/no aggregation; other charges and actual eligibility must be verified. No pagination, API key/auth/cloud/network in CLI. Source operator-declared, file digest local bytes only.
