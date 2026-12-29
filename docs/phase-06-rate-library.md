# OpenLab Phase 6 — local manual rate library and comparison

Status: exact arithmetic, user-entered pricing starter. This is **not a real-time cloud price API, rate scraper, FX service, service benchmark or purchasing agent**. All rates are entered by users from sources they verify. The module does not make HTTP calls, read cloud accounts or store a catalog. A dashboard may retain only an explicitly supplied rate catalog locally and offer intentional export; no mandatory sign-in or credential input.

## Use cases

- Compare two or more truly comparable compute-hour prices at the same expected hours.
- Compare equivalent storage units in the same currency once you have confirmed their billing rules, data residency and included capacity.
- Keep dated, regional, SKU-level manual rate references while official pricing changes.
- Identify the lowest listed unit-price calculation for a bounded workload; include separate line items in the Phase 1 calculator for storage, bandwidth, requests, backup, taxes and other distinct charges before deciding.

The library does not make a price recommendation from a provider name alone. Same unit does not imply same performance, architecture, availability, SLA, billing tiers, contract or region.

## Library API

    import { validateRate, validateRateLibrary, calculateRateComparison, safeRateSource } from "../web/lib/rate-library.mjs";

Example rate metadata (all monetary values are synthetic, **not published provider quotes**):

    const optionA = validateRate({
      provider: "Example provider A",
      sku: "Example compute configuration",
      region: "test-region",
      currency: "USD",
      unit: "hour",
      unit_price: "0.1",
      source_url: "https://example.org/pricing",
      as_of: "2026-01-01"
    });
    const optionB = validateRate({
      ...optionA,
      provider: "Example provider B",
      unit_price: "0.35"
    });
    const catalog = validateRateLibrary([optionA, optionB]);
    const result = calculateRateComparison({
      quantity: "3",
      acknowledge_equivalence: true,
      options: catalog
    });

The exact result is option A = "0.3" USD, option B = "1.05" USD, minimum = "0.3", delta from minimum for B = "0.75". No rounding to binary floating point. These are arithmetic examples only.

Rate shape (all eight required; no undocumented or secret fields):

- provider (1–120 chars), sku (1–240 chars), region (1–120 chars), unit (1–80 chars): user-supplied labels, trimmed.
- currency: uppercase three-letter billing code. Not an independently checked currency registry.
- unit_price: nonnegative decimal **string**, up to 14 integer digits and 12 fractional digits; no exponent, comma, sign or leading zeros.
- source_url: canonical public-domain-shaped HTTPS source metadata URL, no userinfo/credentials, IP/localhost-style endpoints, query strings, or ambiguous backslashes/control characters. Fragments are allowed. The validator returns null for invalid sources; it does not visit, validate ownership, prove that the provider controls the site, or read published rates. Always use a public pricing/documentation link (not an API endpoint, private dashboard, signed access URL or secret-bearing path/fragment); remove tracking query parameters. URL shape checks are not network or domain-security verification.
- as_of: valid Gregorian calendar date YYYY-MM-DD. User-entered reference date; not an automated freshness claim.

validateRateLibrary accepts a dense array of 0–100 rate objects and returns normalized copies. The catalog may mix currencies or units; comparison cannot. Extra fields, non-data getters, sparse arrays, invalid amounts and malformed metadata are rejected without reflecting arbitrary values. No credentials, provider access or URL fetching is needed. Do not place sensitive values in labels or URL metadata.

Comparison input: exact quantity string (same decimal format), explicit acknowledge_equivalence:true and 2–20 rate options with identical case-sensitive billing units and currencies. Users must check that selected SKU configurations, actual workload, contract scope and billing unit/time basis are comparable. A conversion from one unit/currency to another must be entered separately with verified assumptions; this module never converts automatically.

Comparison output:

    {
      kind: "manual_rate_comparison",
      currency: "USD",
      unit: "hour",
      quantity: "3",
      options: [/* validated rate metadata plus exact cost and delta_from_lowest strings */],
      lowest_cost: "0.3",
      lowest_option_indices: [0],
      assumptions: ["..."]
    }

Indexes are zero-based, ties included in original option order. Quantity zero gives cost/delta zero for every option and all tied indices; no actual savings implied. BigInt fixed-point integers preserve the product to 24 fractional decimal places (12 per input), with exact nonnegative deltas. Outputs are plain decimal strings without unnecessary trailing zeros. Keep them as strings in the UI; do not coerce large or precise values to JS Number.

Only this listed unit charge is compared. No omitted fees, data transfer, taxes, regional differences, discounts, service tiers, currency conversions, performance or availability are inferred. Lowest listed arithmetic result is not a vendor recommendation, estimated real-world saving or procurement action. For actual quotes, inspect provider documentation such as [AWS pricing](https://aws.amazon.com/pricing/), [Google Cloud pricing](https://cloud.google.com/pricing), [Azure pricing](https://azure.microsoft.com/pricing/) or the relevant vendor's current source; record your own region, unit, SKU and as-of date.

Future connection to official pricing feeds requires separate authorization, license/commercial-usage review, rate freshness/versioning, regional/currency/unit normalization, security testing and validated rate schemas. No paid API, infrastructure or external requests are activated by this feature.

## Verify

Run npm run test:unit from web/. Synthetic tests cover exact products and differences, ties, zero, precision extremes, invalid/negative/non-string numbers, calendar validity, unit/currency mismatch, equivalence confirmation, public HTTPS metadata checks, extra fields, dense objects and no accessor invocation. No provider account or real rate is used.
