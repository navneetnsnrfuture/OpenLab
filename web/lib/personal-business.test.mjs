import test from "node:test";
import assert from "node:assert/strict";
import { estimatePersonalCloud, analyzeBusiness } from "./personal-business.mjs";

const personal = (changes={})=>({
  currency:"INR",watts:"150",runtime_hours:"200",tariff_per_kwh:"8.25",
  hardware_cost:"24000",hardware_lifetime_months:"24",internet_monthly:"500",
  storage_monthly:"100",setup_monthly:"50",other_fixed_monthly:"25",...changes,
});
const business = (changes={})=>({
  currency:"USD",basis:"observed",revenue:"1000",subscriptions:"100",payroll:"500",marketing:"200",
  infrastructure:"50",other:"50",one_off:"200",cash_balance:"250",
  unit_price:"10",unit_variable_cost:"6",fixed_cost_for_break_even:"450",unit_costs_verified:true,...changes,
});

test("personal cloud exact energy, hardware allocation and monthly costs",()=>{
  const input=personal();
  const before=JSON.stringify(input);
  const r=estimatePersonalCloud(input);
  assert.equal(r.energy_kwh,"30");
  assert.equal(r.energy_cost,"247.5");
  assert.equal(r.hardware_amortization,"1000");
  assert.equal(r.total_monthly_cost,"1922.5");
  assert.equal(r.known_monthly_subtotal,"1922.5");
  assert.deepEqual(r.unknown_components,[]);
  assert.equal(r.components.length,6);
  assert.equal(JSON.stringify(input),before);
});

test("personal cloud missing values stay unknown, explicit zero remains known",()=>{
  const blank=estimatePersonalCloud({currency:"USD"});
  assert.equal(blank.total_monthly_cost,null);
  assert.equal(blank.known_monthly_subtotal,null);
  assert.equal(blank.energy_kwh,null);
  assert.equal(blank.unknown_components.length,6);
  const partial=estimatePersonalCloud(personal({tariff_per_kwh:null,storage_monthly:null}));
  assert.equal(partial.energy_kwh,"30");
  assert.equal(partial.energy_cost,null);
  assert.equal(partial.total_monthly_cost,null);
  assert.equal(partial.known_monthly_subtotal,"1575");
  assert.deepEqual(partial.unknown_components,["energy_cost","storage_monthly"]);
  const zero=estimatePersonalCloud(personal({
    watts:"0",runtime_hours:"0",tariff_per_kwh:"0",hardware_cost:"0",
    hardware_lifetime_months:null,internet_monthly:"0",storage_monthly:"0",
    setup_monthly:"0",other_fixed_monthly:"0"
  }));
  assert.equal(zero.total_monthly_cost,"0");
  assert.equal(zero.hardware_amortization,"0");
  assert.deepEqual(zero.unknown_components,[]);
  assert.equal(estimatePersonalCloud({currency:"USD",watts:"0"}).energy_kwh,null);
});

test("energy multiplication keeps full decimal precision; amortization uses half-even rounding",()=>{
  const tiny=estimatePersonalCloud(personal({watts:"0.000000000001",runtime_hours:"0.000000000001",tariff_per_kwh:"0.000000000001"}));
  assert.equal(tiny.energy_kwh,"0."+"0".repeat(26)+"1");
  assert.equal(tiny.energy_cost,"0."+"0".repeat(38)+"1");
  assert.equal(estimatePersonalCloud(personal({hardware_cost:"1",hardware_lifetime_months:"3"})).hardware_amortization,"0.333333333333");
  assert.equal(estimatePersonalCloud(personal({hardware_cost:"0.000000000001",hardware_lifetime_months:"2"})).hardware_amortization,"0");
  assert.equal(estimatePersonalCloud(personal({hardware_cost:"0.000000000003",hardware_lifetime_months:"2"})).hardware_amortization,"0.000000000002");
});

test("business separates recurring and one-off expenses, exact loss/runway and verified break-even",()=>{
  const r=analyzeBusiness(business());
  assert.equal(r.kind,"business_monthly_analysis");
  assert.equal(r.basis,"observed");
  assert.equal(r.total_expenses,"1100");
  assert.equal(r.recurring_expenses,"900");
  assert.equal(r.profit,"-100");
  assert.equal(r.margin_percent,"-10");
  assert.equal(r.monthly_burn,"100");
  assert.equal(r.runway_months,"2.5");
  assert.equal(r.contribution_per_unit,"4");
  assert.equal(r.break_even_units,"113");
  assert.equal(r.break_even_status,"calculated");
  assert.equal(r.components.at(-1).cost,"200");
});

test("business missing or zero baseline handled without fabricated profit/runway",()=>{
  const missing=analyzeBusiness({currency:"USD",basis:"estimate",revenue:"100"});
  assert.equal(missing.total_expenses,null);
  assert.equal(missing.known_expense_subtotal,null);
  assert.equal(missing.profit,null);
  assert.equal(missing.monthly_burn,null);
  const partial=analyzeBusiness(business({payroll:null}));
  assert.equal(partial.total_expenses,null);
  assert.equal(partial.known_expense_subtotal,"600");
  assert.equal(partial.profit,null);
  assert.equal(partial.runway_months,null);
  const profit=analyzeBusiness(business({revenue:"1200"}));
  assert.equal(profit.profit,"100");
  assert.equal(profit.margin_percent,"8.333333");
  assert.equal(profit.monthly_burn,"0");
  assert.equal(profit.runway_months,null);
  const zeroRevenue=analyzeBusiness(business({revenue:"0",cash_balance:"0"}));
  assert.equal(zeroRevenue.margin_percent,null);
  assert.equal(zeroRevenue.monthly_burn,"1100");
  assert.equal(zeroRevenue.runway_months,"0");
  const unknownCash=analyzeBusiness(business({cash_balance:null}));
  assert.equal(unknownCash.monthly_burn,"100");
  assert.equal(unknownCash.runway_months,null);
});

test("break-even only when explicit inputs verified and per-unit contribution positive",()=>{
  const notVerified=analyzeBusiness(business({unit_costs_verified:false}));
  assert.equal(notVerified.break_even_status,"not_verified");
  assert.equal(notVerified.break_even_units,null);
  assert.equal(notVerified.contribution_per_unit,null);
  assert.equal(analyzeBusiness(business({fixed_cost_for_break_even:null})).break_even_status,"missing_inputs");
  const none=analyzeBusiness(business({unit_variable_cost:"10"}));
  assert.equal(none.contribution_per_unit,"0");
  assert.equal(none.break_even_status,"nonpositive_contribution");
  assert.equal(none.break_even_units,null);
  const negative=analyzeBusiness(business({unit_variable_cost:"12"}));
  assert.equal(negative.contribution_per_unit,"-2");
  assert.equal(negative.break_even_units,null);
  assert.equal(analyzeBusiness(business({fixed_cost_for_break_even:"0"})).break_even_units,"0");
  const exact=analyzeBusiness(business({unit_price:"0.000000000003",unit_variable_cost:"0.000000000001",fixed_cost_for_break_even:"1"}));
  assert.equal(exact.break_even_units,"500000000000");
});

test("strict input parsing, ranges and private data guards",()=>{
  for (const bad of [1,"","NaN","-1","01","1e3","1,2","0.1234567890123","1\n","=2+2","100000000000000"]) {
    assert.throws(()=>estimatePersonalCloud(personal({watts:bad})),/decimal string/);
    assert.throws(()=>analyzeBusiness(business({revenue:bad})),/decimal string/);
  }
  assert.throws(()=>estimatePersonalCloud(personal({runtime_hours:"744.000000000001"})),/744/);
  assert.throws(()=>estimatePersonalCloud(personal({hardware_lifetime_months:"0"})),/amortization months/);
  assert.throws(()=>estimatePersonalCloud(personal({hardware_lifetime_months:"1201"})),/amortization months/);
  assert.throws(()=>analyzeBusiness(business({basis:"projected"})),/observed or estimate/);
  assert.throws(()=>analyzeBusiness(business({unit_costs_verified:"true"})),/boolean/);
  assert.throws(()=>estimatePersonalCloud(personal({currency:"USD\n"})),/Currency/);
  assert.throws(()=>analyzeBusiness(business({secret:"do-not-echo"})),error=>!error.message.includes("do-not-echo"));
  let getterInvoked=false;
  const input=personal();
  Object.defineProperty(input,"watts",{enumerable:true,get(){getterInvoked=true;return "1";}});
  assert.throws(()=>estimatePersonalCloud(input),/ordinary data/);
  assert.equal(getterInvoked,false);
});
