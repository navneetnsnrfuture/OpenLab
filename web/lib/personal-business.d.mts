export type OptionalDecimal = string | null;
export interface CostComponent { key: string; name: string; cost: OptionalDecimal }
export interface PersonalCloudInput {
  currency: string;
  watts?: OptionalDecimal;
  runtime_hours?: OptionalDecimal;
  tariff_per_kwh?: OptionalDecimal;
  hardware_cost?: OptionalDecimal;
  hardware_lifetime_months?: OptionalDecimal;
  internet_monthly?: OptionalDecimal;
  storage_monthly?: OptionalDecimal;
  other_fixed_monthly?: OptionalDecimal;
  setup_monthly?: OptionalDecimal;
}
export interface PersonalCloudResult {
  kind: "personal_cloud_estimate";
  currency: string;
  energy_kwh: OptionalDecimal;
  energy_cost: OptionalDecimal;
  hardware_amortization: OptionalDecimal;
  total_monthly_cost: OptionalDecimal;
  known_monthly_subtotal: OptionalDecimal;
  unknown_components: string[];
  unknown_inputs: string[];
  components: CostComponent[];
  assumptions: string[];
}
export interface BusinessInput {
  currency:string;
  basis:"observed"|"estimate";
  revenue?:OptionalDecimal;
  subscriptions?:OptionalDecimal;
  payroll?:OptionalDecimal;
  marketing?:OptionalDecimal;
  infrastructure?:OptionalDecimal;
  other?:OptionalDecimal;
  one_off?:OptionalDecimal;
  cash_balance?:OptionalDecimal;
  unit_price?:OptionalDecimal;
  unit_variable_cost?:OptionalDecimal;
  fixed_cost_for_break_even?:OptionalDecimal;
  unit_costs_verified?:boolean|null;
}
export interface BusinessResult {
  kind:"business_monthly_analysis";
  currency:string;
  basis:"observed"|"estimate";
  revenue:OptionalDecimal;
  total_expenses:OptionalDecimal;
  recurring_expenses:OptionalDecimal;
  known_expense_subtotal:OptionalDecimal;
  profit:OptionalDecimal;
  margin_percent:OptionalDecimal;
  monthly_burn:OptionalDecimal;
  runway_months:OptionalDecimal;
  cash_balance:OptionalDecimal;
  contribution_per_unit:OptionalDecimal;
  break_even_units:OptionalDecimal;
  break_even_status:"not_verified"|"missing_inputs"|"nonpositive_contribution"|"calculated";
  unit_costs_verified:boolean;
  unknown_components:string[];
  unknown_inputs:string[];
  components:CostComponent[];
  assumptions:string[];
}
export function estimatePersonalCloud(data:PersonalCloudInput):PersonalCloudResult;
export function analyzeBusiness(data:BusinessInput):BusinessResult;
