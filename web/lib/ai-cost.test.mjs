import test from "node:test";
import assert from "node:assert/strict";
import { estimateAiCost } from "./ai-cost.mjs";

const fixture=(changes={})=>({
  currency:"USD",input_tokens:"1500000",output_tokens:"500000",
  input_rate_per_million:"0.125",output_rate_per_million:"0.5",provider:"Example provider",model:"Synthetic model",
  region:"example-region",source_url:"https://example.org/pricing#ai",as_of:"2026-01-01",
  local_watts:"400",local_runtime_hours:"30",local_tariff_per_kwh:"0.2",
  parameter_count:"7000000000",bits_per_parameter:"4",...changes,
});

test("hosted token charges, local energy and theoretical weight size are separate exact outputs",()=>{
  const r=estimateAiCost(fixture());
  assert.equal(r.kind,"manual_ai_cost_estimate");
  assert.equal(r.input_cost,"0.1875");
  assert.equal(r.output_cost,"0.25");
  assert.equal(r.hosted_total,"0.4375");
  assert.equal(r.known_hosted_subtotal,"0.4375");
  assert.equal(r.local_energy_kwh,"12");
  assert.equal(r.local_energy_cost,"2.4");
  assert.equal(r.weights_bytes_lower_bound,"3500000000");
  assert.equal(r.weights_gib_lower_bound,"3.2596290111541748046875");
  assert.equal(r.provenance.source_url,"https://example.org/pricing#ai");
  assert.equal(r.provenance.as_of,"2026-01-01");
  assert.deepEqual(r.unknown_inputs,[]);
  assert.ok(!Object.hasOwn(r,"combined_total"));
});

test("unknown rates, counts and memory inputs remain absent; explicit zero tokens are known",()=>{
  const blank=estimateAiCost({currency:"USD"});
  assert.equal(blank.hosted_total,null);
  assert.equal(blank.known_hosted_subtotal,null);
  assert.equal(blank.local_energy_kwh,null);
  assert.equal(blank.weights_bytes_lower_bound,null);
  const partial=estimateAiCost(fixture({output_rate_per_million:null,local_tariff_per_kwh:null,bits_per_parameter:null}));
  assert.equal(partial.input_cost,"0.1875");
  assert.equal(partial.output_cost,null);
  assert.equal(partial.hosted_total,null);
  assert.equal(partial.known_hosted_subtotal,"0.1875");
  assert.equal(partial.local_energy_kwh,"12");
  assert.equal(partial.local_energy_cost,null);
  assert.equal(partial.weights_bytes_lower_bound,null);
  const zero=estimateAiCost(fixture({input_tokens:"0",output_tokens:"0",local_watts:"0",local_runtime_hours:"0",local_tariff_per_kwh:"0"}));
  assert.equal(zero.hosted_total,"0");
  assert.equal(zero.local_energy_cost,"0");
  assert.equal(estimateAiCost(fixture({input_rate_per_million:"0",input_tokens:null})).input_cost,null);
});

test("exact extreme token products and fractional theoretical weights",()=>{
  const extreme=estimateAiCost(fixture({input_tokens:"99999999999999",input_rate_per_million:"0.000000000001"}));
  assert.equal(extreme.input_cost,"0.000099999999999999");
  const fractional=estimateAiCost(fixture({parameter_count:"1",bits_per_parameter:"0.5"}));
  assert.equal(fractional.weights_bytes_lower_bound,"0.0625");
  assert.equal(fractional.weights_gib_lower_bound,"0.0000000000582076609134674072265625");
});

test("rate provenance is mandatory when rates supplied and never accepts private or signed URLs",()=>{
  for (const label of ["source_url","as_of","provider","model","region"]) {
    assert.throws(()=>estimateAiCost(fixture({[label]:null})),/When a hosted rate is supplied/);
  }
  for (const url of ["http://example.org","https://user:secret@example.org/","https://example.org?token=private","https://127.0.0.1/"]) {
    assert.throws(()=>estimateAiCost(fixture({source_url:url})),err=>/HTTPS/.test(err.message)&&!err.message.includes(url));
  }
  assert.throws(()=>estimateAiCost(fixture({as_of:"2026-02-29"})),/valid calendar date/);
  assert.equal(estimateAiCost(fixture({as_of:"2024-02-29"})).provenance.as_of,"2024-02-29");
  assert.equal(estimateAiCost({currency:"USD",input_tokens:"100"}).hosted_total,null);
});

test("strict token, parameter, bit, runtime, rate and hidden-field guards",()=>{
  for(const tokens of ["1.5","-1","1e5","01","1\n",1,"100000000000000"]) {
    assert.throws(()=>estimateAiCost(fixture({input_tokens:tokens})),/whole-number string/);
  }
  assert.throws(()=>estimateAiCost(fixture({parameter_count:"0"})),/positive/);
  assert.throws(()=>estimateAiCost(fixture({parameter_count:"1.2"})),/whole-number string/);
  assert.throws(()=>estimateAiCost(fixture({bits_per_parameter:"0"})),/bits per parameter/);
  assert.throws(()=>estimateAiCost(fixture({bits_per_parameter:"64.000000000001"})),/bits per parameter/);
  assert.throws(()=>estimateAiCost(fixture({local_runtime_hours:"745"})),/744/);
  assert.throws(()=>estimateAiCost(fixture({input_rate_per_million:"-0.1"})),/decimal string/);
  assert.throws(()=>estimateAiCost(fixture({api_key:"not-kept"})),err=>!err.message.includes("not-kept"));
});
