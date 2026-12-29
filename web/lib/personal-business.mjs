/** Browser-local personal cloud and business planning from explicit numeric inputs only. */
import { inputs,currency,amount,out,sign,compare,zero,subtract,neg,divideRound,percent,ceilDivideNonnegative,
  sumKnown,sumComplete,hourBound,energy,component } from "./personal-business-decimal.mjs";

const PERSONAL = ["currency","watts","runtime_hours","tariff_per_kwh","hardware_cost","hardware_lifetime_months",
  "internet_monthly","storage_monthly","other_fixed_monthly","setup_monthly"];

export function estimatePersonalCloud(data) {
  const raw=inputs(data,PERSONAL,["currency"],"Personal cloud input");
  const curr=currency(raw.currency);
  const watts=amount(raw.watts,"Measured average watts");
  const hours=hourBound(amount(raw.runtime_hours,"Monthly runtime"),"Monthly runtime");
  const tariff=amount(raw.tariff_per_kwh,"Electricity tariff per kWh");
  const hardware=amount(raw.hardware_cost,"Hardware purchase cost");
  const lifetime=amount(raw.hardware_lifetime_months,"Hardware amortization months");
  if (lifetime!==null && (sign(lifetime)<=0 || compare(lifetime,{n:BigInt(1200),s:0})>0)) {
    throw new Error("Hardware amortization months must be >0 and at most 1200.");
  }
  const amortization=hardware===null ? null : sign(hardware)===0 ? zero : lifetime===null ? null : divideRound(hardware,lifetime,12);
  const power=energy(watts,hours,tariff);
  const money=[
    ["energy_cost","Electricity",power.cost],
    ["hardware_amortization","Hardware amortization",amortization],
    ["internet_monthly","Incremental internet",amount(raw.internet_monthly,"Monthly internet cost")],
    ["storage_monthly","Storage",amount(raw.storage_monthly,"Monthly storage cost")],
    ["setup_monthly","Monthly allocated setup",amount(raw.setup_monthly,"Monthly allocated setup cost")],
    ["other_fixed_monthly","Other fixed costs",amount(raw.other_fixed_monthly,"Other fixed monthly cost")],
  ];
  const values=money.map(([, ,v])=>v);
  return {
    kind:"personal_cloud_estimate",currency:curr,
    energy_kwh:out(power.kwh),energy_cost:out(power.cost),hardware_amortization:out(amortization),
    total_monthly_cost:out(sumComplete(values)),known_monthly_subtotal:out(sumKnown(values)),
    unknown_components:money.filter(([, ,v])=>v===null).map(([key])=>key),
    unknown_inputs:PERSONAL.slice(1).filter(key=>raw[key]===null),
    components:money.map(([key,name,v])=>component(key,name,v)),
    assumptions:[
      "User-entered estimate in one currency; not a hardware reading, electricity bill, live cloud quote or guaranteed 24-hour operation.",
      "Energy = measured average system watts × monthly runtime hours ÷ 1000. Energy cost = kWh × entered tariff. Treat idle consumption, cooling and peripherals separately unless included in the measurement.",
      "Monthly hardware allocation = upfront hardware cost ÷ entered lifetime, rounded half-even to 12 decimals. Explicit zero hardware cost is a deliberate no-hardware-cost choice; otherwise missing inputs stay unknown.",
      "Internet, storage, allocated setup and other expenses are user-entered incremental monthly amounts. Enter zero only for a verified absence; no provider fees, tax, repairs, battery/UPS losses or resale value inferred.",
      "Total is unknown when any component is unknown. Known subtotal is incomplete unless all components are supplied."
    ],
  };
}

const BUSINESS = ["currency","basis","revenue","subscriptions","payroll","marketing","infrastructure","other","one_off",
  "cash_balance","unit_price","unit_variable_cost","fixed_cost_for_break_even","unit_costs_verified"];

export function analyzeBusiness(data) {
  const raw=inputs(data,BUSINESS,["currency","basis"],"Business input");
  const curr=currency(raw.currency);
  if (raw.basis!=="observed" && raw.basis!=="estimate") throw new Error("Choose observed or estimate for business inputs.");
  const verified=raw.unit_costs_verified===null ? false : raw.unit_costs_verified;
  if (typeof verified!=="boolean") throw new Error("Unit-cost verification must be a boolean.");
  const revenue=amount(raw.revenue,"Monthly revenue");
  const cash=amount(raw.cash_balance,"Available cash balance");
  const money=[
    ["subscriptions","Subscriptions",amount(raw.subscriptions,"Monthly subscriptions")],
    ["payroll","Payroll",amount(raw.payroll,"Monthly payroll")],
    ["marketing","Marketing",amount(raw.marketing,"Monthly marketing expense")],
    ["infrastructure","Infrastructure",amount(raw.infrastructure,"Monthly infrastructure expense")],
    ["other","Other recurring expenses",amount(raw.other,"Other monthly expenses")],
    ["one_off","One-off expenses in the selected month",amount(raw.one_off,"One-off expenses")],
  ];
  const values=money.map(([, ,v])=>v);
  const total=sumComplete(values);
  const recurring=sumComplete(values.slice(0,-1));
  const profit=total!==null && revenue!==null ? subtract(revenue,total) : null;
  const margin=profit!==null && revenue!==null ? percent(profit,revenue) : null;
  const burn=profit===null ? null : sign(profit)<0 ? neg(profit) : zero;
  const runway=burn!==null && sign(burn)>0 && cash!==null ? divideRound(cash,burn,6) : null;
  const price=amount(raw.unit_price,"Verified per-unit price");
  const variable=amount(raw.unit_variable_cost,"Verified per-unit variable cost");
  const fixed=amount(raw.fixed_cost_for_break_even,"Verified fixed monthly cost for break-even");
  let contribution=null,breakEven=null,status="not_verified";
  if (verified) {
    if (price===null || variable===null || fixed===null) status="missing_inputs";
    else {
      contribution=subtract(price,variable);
      if (sign(contribution)<=0) status="nonpositive_contribution";
      else {
        breakEven=ceilDivideNonnegative(fixed,contribution);
        status="calculated";
      }
    }
  }
  return {
    kind:"business_monthly_analysis",currency:curr,basis:raw.basis,
    revenue:out(revenue), total_expenses:out(total),recurring_expenses:out(recurring),known_expense_subtotal:out(sumKnown(values)),
    profit:out(profit),margin_percent:out(margin),monthly_burn:out(burn),runway_months:out(runway),
    cash_balance:out(cash),contribution_per_unit:out(contribution),break_even_units:out(breakEven),break_even_status:status,
    unit_costs_verified:verified,
    unknown_components:money.filter(([, ,v])=>v===null).map(([key])=>key),
    unknown_inputs:BUSINESS.filter(key=>!["currency","basis","unit_costs_verified"].includes(key)&&raw[key]===null),
    components:money.map(([key,name,v])=>component(key,name,v)),
    assumptions:[
      "Observed means user-entered actual-period values, not independently authenticated accounts. Estimate means a modeled period. All values share one currency and one month.",
      "Total expenses include recurring and one-off entries. Profit = revenue − total expenses; margin = profit/revenue ×100 only when revenue is positive.",
      "Monthly burn = max(expenses − revenue, 0). Runway = available cash / positive burn, a simple continuation scenario, not a forecast. One-off expenses may distort future burn; review recurring expenses and working capital separately.",
      "Break-even requires explicit confirmation of comparable per-unit selling price, per-unit variable cost and fixed monthly cost. Fixed costs are provided separately to avoid silently including variable expenses. Break-even units = ceiling(fixed cost / positive contribution per unit). Nonpositive contribution has no calculated viable break-even.",
      "Margin and runway round half-even to six decimal places. Other sums and differences are exact; missing values are unknown, not assumed zero. No financial advice, revenue prediction, tax, financing or cash-flow timing inferred."
    ],
  };
}
