type OptionalDecimal = string|null;
export interface AiCostInput {
  currency:string;
  input_tokens?:OptionalDecimal;
  output_tokens?:OptionalDecimal;
  input_rate_per_million?:OptionalDecimal;
  output_rate_per_million?:OptionalDecimal;
  source_url?:string|null;
  as_of?:string|null;
  provider?:string|null;
  model?:string|null;
  region?:string|null;
  local_watts?:OptionalDecimal;
  local_runtime_hours?:OptionalDecimal;
  local_tariff_per_kwh?:OptionalDecimal;
  parameter_count?:OptionalDecimal;
  bits_per_parameter?:OptionalDecimal;
}
export interface AiCostResult {
  kind:"manual_ai_cost_estimate";
  currency:string;
  input_cost:OptionalDecimal;
  output_cost:OptionalDecimal;
  hosted_total:OptionalDecimal;
  known_hosted_subtotal:OptionalDecimal;
  local_energy_kwh:OptionalDecimal;
  local_energy_cost:OptionalDecimal;
  weights_bytes_lower_bound:OptionalDecimal;
  weights_gib_lower_bound:OptionalDecimal;
  provenance:{provider:string|null;model:string|null;region:string|null;source_url:string|null;as_of:string|null};
  unknown_inputs:string[];
  assumptions:string[];
}
export function estimateAiCost(data:AiCostInput):AiCostResult;
