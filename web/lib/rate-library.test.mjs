import test from "node:test";
import assert from "node:assert/strict";
import { safeRateSource, validateRate, validateRateLibrary, calculateRateComparison } from "./rate-library.mjs";

const sample = (updates={}) => ({
  provider:"Example",sku:"Synthetic compute",region:"test-region",currency:"USD",unit:"hour",
  unit_price:"0.1",source_url:"https://docs.example.org/pricing#compute",as_of:"2026-01-01",...updates,
});
const compare = (options, quantity="3", acknowledge_equivalence=true) =>
  calculateRateComparison({quantity,acknowledge_equivalence,options});

test("decimal strings, ties and differences are exact, with preserved provenance", () => {
  const original=[sample(),sample({provider:"Example B",unit_price:"0.10"}),sample({provider:"Example C",unit_price:"0.35"})];
  const source=JSON.stringify(original);
  const result=compare(original);
  assert.equal(result.kind,"manual_rate_comparison");
  assert.equal(result.currency,"USD");
  assert.equal(result.unit,"hour");
  assert.equal(result.lowest_cost,"0.3");
  assert.deepEqual(result.lowest_option_indices,[0,1]);
  assert.deepEqual(result.options.map(x=>x.cost),["0.3","0.3","1.05"]);
  assert.deepEqual(result.options.map(x=>x.delta_from_lowest),["0","0","0.75"]);
  assert.equal(result.options[0].source_url,original[0].source_url);
  assert.equal(result.options[0].as_of,original[0].as_of);
  assert.equal(JSON.stringify(original),source);
});

test("exact 24-fractional-place product and zero quantity", () => {
  const options=[sample({unit_price:"0.000000000001"}),sample({unit_price:"0"})];
  const result=compare(options,"99999999999999.999999999999");
  assert.equal(result.options[0].cost,"99.999999999999999999999999");
  assert.equal(result.options[0].delta_from_lowest,"99.999999999999999999999999");
  assert.deepEqual(result.lowest_option_indices,[1]);
  assert.equal(compare(options,"0").lowest_cost,"0");
  assert.deepEqual(compare(options,"0").lowest_option_indices,[0,1]);
  assert.equal(compare([sample({unit_price:"99999999999999.999999999999"}),sample()], "99999999999999.999999999999").options[0].cost,
               "9999999999999999999999999800.000000000000000000000001");
});

test("comparison requires acknowledgement, equivalent billing units/currency and 2–20 options", () => {
  assert.throws(()=>compare([sample(),sample()], "1", false),/Confirm/);
  assert.throws(()=>compare([sample(),sample()], "1", "true"),/Confirm/);
  assert.throws(()=>compare([sample(),sample({currency:"INR"})]),/identical currency/);
  assert.throws(()=>compare([sample(),sample({unit:"GB"})]),/identical currency/);
  assert.throws(()=>compare([sample(),sample({unit:"Hour"})]),/identical currency/);
  assert.throws(()=>compare([sample()]),/2–20/);
  assert.throws(()=>compare(Array.from({length:21},()=>sample())),/2–20/);
  // Catalog can store distinct units/currencies; cross-unit comparison is not permitted.
  assert.equal(validateRateLibrary([sample(),sample({currency:"EUR",unit:"GB"})]).length,2);
});

test("rejects numbers, malformed decimals and invalid rates or dates", () => {
  for (const value of [1,NaN,Infinity,"-1","-0","1e3","01","1,00","1.","1\n","0.1234567890123","100000000000000"," 1","=2+2"]) {
    assert.throws(()=>validateRate(sample({unit_price:value})),/decimal string/);
    assert.throws(()=>compare([sample(),sample()],value),/decimal string/);
  }
  for (const date of ["2025-02-29","2026-13-01","2026-04-31","0000-01-01","1900-02-29","2026-01-01\n","26/01/2026"]) {
    assert.throws(()=>validateRate(sample({as_of:date})),/date/);
  }
  assert.equal(validateRate(sample({as_of:"2024-02-29"})).as_of,"2024-02-29");
  assert.equal(validateRate(sample({as_of:"2000-02-29"})).as_of,"2000-02-29");
  assert.throws(()=>validateRate(sample({currency:"USD\n"})),/Currency/);
  assert.throws(()=>validateRate(sample({provider:""})),/Provider/);
  assert.throws(()=>validateRate(sample({region:"Example\u0000"})),/Region/);
  assert.throws(()=>validateRate(sample({sku:"SKU\u202e"})),/SKU/);
});

test("rate source is safe HTTPS metadata only; no signed URLs or credentials", () => {
  assert.equal(safeRateSource("https://Docs.Example.org/pricing#section"),"https://docs.example.org/pricing#section");
  for (const url of [
    null,123,"http://example.org","javascript:alert(1)","file:///tmp/example","//example.org",
    "https://user:secret@example.org/a","https://@example.org/a","https://example.org?token=private",
    "https://example.org:444/a","https://127.0.0.1/a","https://[::1]/a","https://localhost/",
    "https://host.local/","https://host.internal/","https://example.org/a%0a","https://example.org/\\foo",
    "https://example.org/a b"," https://example.org",
  ]) {
    assert.equal(safeRateSource(url),null);
    assert.throws(()=>validateRate(sample({source_url:url})),/HTTPS/);
  }
});

test("catalog validates plain dense data, rejects hidden fields and accessors", () => {
  assert.deepEqual(validateRateLibrary([]),[]);
  assert.equal(validateRateLibrary([sample({provider:" Example "})])[0].provider,"Example");
  assert.throws(()=>validateRateLibrary(Array(1)),/dense/);
  assert.throws(()=>validateRateLibrary(Array.from({length:101},()=>sample())),/100/);
  assert.throws(()=>validateRate(sample({api_key:"not-kept"})),/exactly/);
  let called=false;
  const withGetter=sample();
  Object.defineProperty(withGetter,"unit_price",{get(){called=true;return "1";},enumerable:true});
  assert.throws(()=>validateRate(withGetter),/ordinary data/);
  assert.equal(called,false);
  const array=[sample()];
  Object.defineProperty(array,"0",{get(){called=true;return sample();}});
  assert.throws(()=>validateRateLibrary(array),/dense/);
  assert.equal(called,false);
});
