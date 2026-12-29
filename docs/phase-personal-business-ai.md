# OpenLab — personal cloud, business metrics and AI cost planning

These are bounded browser-local calculators. They do not read provider bills, electricity meters, device telemetry, bank accounts, payroll systems, models or credentials. There is no network call, model inference, cloud provisioning, automatic scheduling, price discovery or financial advice. Enter measured and verified values yourself; an "observed" value means one supplied by the user, not independently verified by OpenLab.

All money inputs are decimal strings and use one selected three-letter uppercase billing currency. Up to 14 whole digits and 12 fractional digits are accepted, nonnegative, without exponents, separators, signs or leading zeros. Token/parameter counts are whole-number strings where specified. An omitted field or JSON null is unknown, not zero; enter "0" only when its absence or value is known. Returned amounts are strings or null and should not be converted to binary floating-point numbers for presentation. Inputs are plain data objects; unknown fields and getters are rejected. These modules have no data persistence or telemetry; UI integrations must keep private cost inputs local and make any saving/export an explicit user choice.

## 1. Personal cloud planner

Use when comparing the running expense of a home/server/lab machine with hosted alternatives, or estimating electricity plus separately allocated hardware and monthly expenses. This is not a claim that self-hosting is cheaper, secure, reliable, or available 24 hours.

    import { estimatePersonalCloud } from "../web/lib/personal-business.mjs";
    const report = estimatePersonalCloud({
      currency:"INR",
      watts:"150",
      runtime_hours:"200",
      tariff_per_kwh:"8.25",
      hardware_cost:"24000",
      hardware_lifetime_months:"24",
      internet_monthly:"500",
      storage_monthly:"100",
      setup_monthly:"50",
      other_fixed_monthly:"25"
    });

Example inputs are synthetic, not electricity rates or genuine hardware prices. The result estimates 30 kWh, 247.5 electricity expense, 1000 monthly hardware allocation and 1922.5 total INR/month.

Only currency is mandatory; omitted or null numeric inputs remain unknown. Watts is measured average whole-system draw during reported runtime (not just a GPU's advertised TDP). Runtime is 0–744 hours/month. Tariff is the user's applicable electricity cost per kWh in the selected currency. Energy = watts × runtime /1000; electricity = kWh × tariff. Multiplication and power-of-ten division retain full exact decimal precision.

Hardware allocation = upfront purchase amount / user-entered amortization months, rounded half-even to 12 decimals. If provided, lifetime must be >0 and ≤1200 months. Explicit hardware_cost "0" produces zero allocation even without a lifetime; this is deliberate exclusion/no additional purchase cost. Otherwise unknown cost or lifetime yields null. Setup_monthly is an already allocated monthly setup expense, not a one-time purchase amount. Enter incremental internet, storage and other fixed costs for the same period. Do not double count equipment in setup, hardware and monthly costs.

The output kind=personal_cloud_estimate includes currency, energy_kwh, energy_cost, hardware_amortization, total_monthly_cost, known_monthly_subtotal, components (key/name/cost), unknown_components (keys), unknown_inputs and assumptions. A known subtotal includes only known components and is null when all are unknown; total remains null if any expense component is unknown. An explicit known zero is distinct from an unknown. Unknown measurement or tariff does not become known merely because another factor is zero.

Measure idle draw, cooling, UPS losses, peripherals, storage, bandwidth, maintenance, physical security, backup and outage/recovery costs where applicable. An observed wall-power measurement may already include some of these. Hardware allocation is a planning estimate, not tax depreciation or resale forecasting.

## 2. Business monthly analytics

Use for observed or modeled monthly revenue and expense reconciliation, simple profit/margin, cash-burn scenario and explicitly verified per-unit break-even. It does not predict demand, future revenue, actual liquidity, financing, cash conversion cycles, taxes, or enterprise valuation.

    import { analyzeBusiness } from "../web/lib/personal-business.mjs";
    const report = analyzeBusiness({
      currency:"USD", basis:"observed", revenue:"1000",
      subscriptions:"100", payroll:"500", marketing:"200", infrastructure:"50",
      other:"50", one_off:"200", cash_balance:"250",
      unit_price:"10", unit_variable_cost:"6", fixed_cost_for_break_even:"450",
      unit_costs_verified:true
    });

All figures are synthetic. This example has total expenses 1100, recurring expenses 900, profit -100, margin -10%, monthly burn 100, simple runway 2.5 months and break-even 113 whole units from the separately supplied fixed cost.

Required currency and basis ("observed" or "estimate"). Expense categories subscriptions/payroll/marketing/infrastructure/other and one_off must describe the same monthly period and avoid overlap. The other expense field is recurring expense not elsewhere counted; one_off covers non-recurring expenses during that selected month. Supply a verified zero for an unused category or keep it unknown. Revenue is a nonnegative monthly amount; separate refunds/credits or adjustments appropriately in source accounting rather than fabricating negative or missing values in this simplified schema. Cash_balance is available cash, not earnings or booked receivables.

Result kind=business_monthly_analysis includes basis, total_expenses, recurring_expenses, known_expense_subtotal, profit, margin_percent, monthly_burn, runway_months, revenue, cash_balance, contribution_per_unit, break_even_units, break_even_status, unit_costs_verified, unknown_components, unknown_inputs, components and assumptions.

- Profit = revenue − total expenses including one-off charges; margin = profit/revenue ×100 if revenue >0. Missing expense category or revenue makes profit/burn unknown; zero revenue makes percentage unknown.
- Monthly burn = max(total expenses − revenue, 0) for that period. Runway = available cash / positive monthly burn if both are known. Nonpositive burn is not a guarantee of infinite runway; runway remains null. An explicit zero cash with positive burn gives zero calculated months. A one-off cost may distort the current-period burn; recurring expenses are exposed separately. The runway calculation assumes that same burn continues and is not a cash-flow projection.
- Margin and runway round half-even to six decimal places. Sums and differences retain exact input precision.
- Break-even requires unit_costs_verified exactly true (default false) plus all three input values: unit_price, unit_variable_cost and fixed_cost_for_break_even. Fixed cost is separately user-confirmed; the calculator does not assume all business expenses are fixed. Contribution = price minus variable cost. Only positive contribution permits calculated break-even units, rounded up to the next whole unit; zero fixed costs produce zero units. Status = not_verified, missing_inputs, nonpositive_contribution, or calculated. No viability claim is made if price fails to exceed unit variable cost.

Use these indicators for discussion with your own records; independently verify monthly coverage, receivables, working capital, commitments, tax, financing, variable/fixed classifications, demand and operational constraints before deciding.

## 3. AI cost and theoretical weight planner

Use for manual monthly token billing scenarios, estimated local inference electricity and theoretical parameter weights memory arithmetic. No model weights are loaded, models evaluated, GPU probed or inference run. Model name/provider/region are user-supplied labels, not proof of eligibility.

    import { estimateAiCost } from "../web/lib/ai-cost.mjs";
    const report = estimateAiCost({
      currency:"USD",
      input_tokens:"1500000", output_tokens:"500000",
      input_rate_per_million:"0.125",output_rate_per_million:"0.5",
      provider:"Example provider",model:"Synthetic model",region:"example-region",
      source_url:"https://example.org/pricing#ai",as_of:"2026-01-01",
      local_watts:"400",local_runtime_hours:"30",local_tariff_per_kwh:"0.2",
      parameter_count:"7000000000",bits_per_parameter:"4"
    });

Synthetic rates only, not a provider quote. Input charge 0.1875, output charge 0.25, hosted token total 0.4375 USD. Local 12 kWh and 2.4 USD electricity. Theoretical parameter-weight bytes 3,500,000,000 bytes, or 3.2596290111541748046875 GiB. These values describe different calculation paths; they are not summed automatically or treated as equivalent operations.

Currency required. Optional monthly input_tokens/output_tokens are nonnegative integer strings (≤14 digits). Corresponding rates are user-entered decimal strings per million tokens in the same currency. Each charge is exact tokens × corresponding rate /1,000,000; unknown tokens/rate means that charge null. Hosted total requires both known charges; known subtotal includes only known values, or null when neither known. For either hosted rate, provider, model/SKU, region, valid as_of calendar date and a public HTTPS source URL (no query strings, private access credentials or signed links) are mandatory. Source URL metadata is never fetched, its ownership/pricing not independently verified. Do not enter API secrets or private access links.

Local measured system watts, monthly runtime 0–744 hours and user tariff determine local energy cost using the same arithmetic as personal cloud, but no hardware/fixed costs are included here. Do not compare hosted token cost directly with local electricity alone; use all actual workload, performance, uptime, throughput, equipment, storage and support costs.

Optional parameter_count is a positive whole-number string. Optional effective bits_per_parameter must be >0 and ≤64; fractions accepted. Theoretical weights bytes = parameter count × effective bits /8. GiB = bytes /2^30 (binary units). Both are exact arithmetic strings and reflect only theoretical parameter weights under the selected representation. A fractional theoretical byte may be reported. This is **not a VRAM fit test or an actual minimum allocation guarantee**, because parameter representation, model architecture, tensor sharing/offloading, quantization scales/metadata, KV caches, activations, context length, batching, runtime/allocator overhead and memory layout can vary substantially. No verified compatibility, token speed, quality, hardware suitability, free credits or actual inference price is asserted.

Output kind=manual_ai_cost_estimate, currency, input_cost/output_cost, hosted_total, known_hosted_subtotal, local_energy_kwh/local_energy_cost, weights_bytes_lower_bound, weights_gib_lower_bound, provenance (provider/model/region/source_url/as_of), unknown_inputs and assumptions. Hosted and local calculation pathways stay separate. No tool performs inference, requests model access, reads GPU telemetry or purchases tokens.

## Verification and limits

Run npm run test:unit from web/. Synthetic tests cover complete and missing values, explicit zero, precision extremes, half-even hardware/profit/runway rounding, positive-burn and verified break-even guards, strict runtime/decimal bounds, exact token charges, theoretical bytes/GiB, provenance validation, data-object/accessor guards and no automatic hosting-vs-local total. All these calculations are local user estimates, not live financial, electrical, provider or model data.

Future integrations would need separate authorization, measured telemetry, workload and source verification, pricing/license review, credential isolation, actual performance tests and security review. No connected functionality is activated.
