# Offline subscription renewal review

Use the local Python CLI to normalize operator-entered recurring software and cloud subscription charges into a comparable monthly equivalent and review the next explicitly recorded renewal charges. No provider connection, actual invoice verification, scheduling, cancellation or payment.

Prepare a sanitized JSON file (no service names, user identifiers, account numbers, URLs or secrets). All amounts are exact integers in one common minor unit selected by the operator, for example INR paise:

```json
{
  "schema_version": 1,
  "currency": "INR",
  "as_of": "2026-12-31",
  "lookahead_days": 30,
  "unique_scope_confirmed": true,
  "subscriptions": [
    {"renewal_enabled": true, "charge_minor_units": 120000, "period_months": 12, "next_charge_date": "2027-01-10"},
    {"renewal_enabled": true, "charge_minor_units": 50000, "period_months": 1, "next_charge_date": "2027-01-05"}
  ]
}
```

Run locally:

```sh
python -m tools.subscription_renewal_review < subscriptions.json
python -m unittest discover -s tests -p test_subscription_renewal_review.py -v
```

Example returns monthly equivalent 60000/1 minor units (₹600) and next-charge subtotal 170000 minor units (₹1700). This is synthetic data, not a provider price or real invoice. An annual charge of one minor unit is represented exactly as 1/12, not silently rounded. A monthly equivalent is not a monthly charge; the lookahead only checks each supplied next date, not additional future renewals. The date window includes as-of and as-of plus lookahead; a stale past date is evidence needing refresh, not proof of unpaid balance.

Amounts, period (1/3/6/12 months), next date and renewal state may be null for unknown. Disabled renewals are excluded; unknown state, unknown relevant amount/period/date or stale date suppresses the corresponding overall total. Known subtotals remain labelled incomplete when relevant evidence is missing. Scope uniqueness and currency code are operator assertions, not deduplication or ISO currency verification; no conversion, tax, discounts, tier eligibility or proration inferred. Invalid/duplicate/unknown keys, out-of-range fields, noninteger amounts, malformed dates, or excessive input fail closed without echo. This is an independent bounded Phase 2 and business analytics starter, not live expense accounting or a subscription manager.
