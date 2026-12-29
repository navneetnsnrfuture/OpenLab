/** Local manual AI token/energy/weight cost calculator. No inference, model discovery or provider calls. */
import { inputs,currency,amount,out,sign,compare,multiply,dividePower10,dividePower2,
  sumKnown,sumComplete,hourBound,energy } from "./personal-business-decimal.mjs";
import { safeRateSource } from "./rate-library.mjs";

const FIELDS=["currency","input_tokens","output_tokens","input_rate_per_million","output_rate_per_million",
  "source_url","as_of","provider","model","region","local_watts","local_runtime_hours","local_tariff_per_kwh",
  "parameter_count","bits_per_parameter"];

function optionalLabel(value,label,max=120) {
  if (value===null) return null;
  if (typeof value!=="string" || !value.trim() || value.length>max || Array.from(value).some(c=>{
    const code=c.charCodeAt(0);return code<32||code===127||(code>=0x202a&&code<=0x202e)||(code>=0x2066&&code<=0x2069);
  })) throw new Error(label+" must be nonempty text without control characters.");
  return value.trim();
}
function optionalDate(value) {
  if (value===null) return null;
  if (typeof value!=="string" || value.trim()!==value || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value)) {
    throw new Error("Rate as-of date must use YYYY-MM-DD.");
  }
  const [y,m,d]=value.split("-").map(Number);
  const leap=y%4===0&&(y%100!==0||y%400===0);
  const days=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31];
  if (y<1 || m<1 || m>12 || d<1 || d>days[m-1]) throw new Error("Rate as-of date must be a valid calendar date.");
  return value;
}
function charge(tokens,rate) {
  return tokens!==null && rate!==null ? dividePower10(multiply(tokens,rate),6) : null;
}

export function estimateAiCost(data) {
  const raw=inputs(data,FIELDS,["currency"],"AI cost input");
  const curr=currency(raw.currency);
  const input=amount(raw.input_tokens,"Monthly input tokens",true);
  const output=amount(raw.output_tokens,"Monthly output tokens",true);
  const inputRate=amount(raw.input_rate_per_million,"Input rate per million tokens");
  const outputRate=amount(raw.output_rate_per_million,"Output rate per million tokens");
  const provider=optionalLabel(raw.provider,"Provider");
  const model=optionalLabel(raw.model,"Model/SKU",240);
  const region=optionalLabel(raw.region,"Region");
  const as_of=optionalDate(raw.as_of);
  const source_url=raw.source_url===null ? null : safeRateSource(raw.source_url);
  if (raw.source_url!==null && source_url===null) {
    throw new Error("Rate source must be a public HTTPS documentation/pricing URL without credentials or query parameters.");
  }
  if ((inputRate!==null||outputRate!==null) && [provider,model,region,as_of,source_url].some(x=>x===null)) {
    throw new Error("When a hosted rate is supplied, include provider, model/SKU, region, a public HTTPS source and as-of date.");
  }
  const inputCost=charge(input,inputRate),outputCost=charge(output,outputRate);
  const localWatts=amount(raw.local_watts,"Measured local inference watts");
  const localHours=hourBound(amount(raw.local_runtime_hours,"Monthly local inference runtime"),"Monthly local inference runtime");
  const localTariff=amount(raw.local_tariff_per_kwh,"Local electricity tariff per kWh");
  const local=energy(localWatts,localHours,localTariff);
  const params=amount(raw.parameter_count,"Model parameter count",true);
  const bits=amount(raw.bits_per_parameter,"Effective bits per parameter");
  if (params!==null && sign(params)<=0) throw new Error("Parameter count must be positive when supplied.");
  if (bits!==null && (sign(bits)<=0 || compare(bits,{n:BigInt(64),s:0})>0)) {
    throw new Error("Effective bits per parameter must be >0 and at most 64.");
  }
  const bytes=params!==null && bits!==null ? dividePower2(multiply(params,bits),3) : null;
  const gib=bytes!==null ? dividePower2(bytes,30) : null;
  return {
    kind:"manual_ai_cost_estimate",currency:curr,
    input_cost:out(inputCost),output_cost:out(outputCost),hosted_total:out(sumComplete([inputCost,outputCost])),
    known_hosted_subtotal:out(sumKnown([inputCost,outputCost])),
    local_energy_kwh:out(local.kwh),local_energy_cost:out(local.cost),
    weights_bytes_lower_bound:out(bytes),weights_gib_lower_bound:out(gib),
    provenance:{provider,model,region,source_url,as_of},
    unknown_inputs:FIELDS.slice(1).filter(key=>raw[key]===null),
    assumptions:[
      "Hosted estimate uses user-entered monthly input/output token counts and manually checked rates per million tokens, in one currency. Rates and metadata are not fetched or independently verified.",
      "Token charges = tokens × entered unit rate ÷ 1,000,000. Unknown token counts or rates remain null; enter explicit zero only when known. Cached/batched/request/minimum charges, other modalities, tax and free-tier limits are not inferred.",
      "Local electricity estimate = measured average system watts × runtime hours ÷1000 × tariff. Local estimate is energy only, not a complete personal-cloud cost or inference performance benchmark.",
      "Hosted and local paths remain separate; they are not assumed to be cumulative or interchangeable. Use the personal-cloud planner for hardware and other fixed costs.",
      "Theoretical parameter weight bytes = parameter count × effective bits per parameter ÷8, with GiB = bytes ÷2^30. This is an arithmetic parameter-weight lower-bound under the chosen representation, not an actual VRAM/host RAM allocation or compatibility test.",
      "KV cache, activations, embeddings, scales/metadata, allocator overhead, context length, batching, model architecture, offloading and hardware/runtime constraints can materially change required memory. No model inference, eligibility, availability or speed is tested."
    ],
  };
}
