export interface Rate {
  provider: string;
  sku: string;
  region: string;
  currency: string;
  unit: string;
  unit_price: string;
  source_url: string;
  as_of: string;
}
export interface RateComparisonInput {
  quantity: string;
  acknowledge_equivalence: boolean;
  options: Rate[];
}
export interface RateComparisonResult {
  kind: "manual_rate_comparison";
  currency: string;
  unit: string;
  quantity: string;
  options: (Rate & {cost:string; delta_from_lowest:string})[];
  lowest_cost: string;
  lowest_option_indices: number[];
  assumptions: string[];
}
export function safeRateSource(value: unknown): string | null;
export function validateRate(rate: unknown): Rate;
export function validateRateLibrary(rates: unknown): Rate[];
export function calculateRateComparison(data: RateComparisonInput): RateComparisonResult;
