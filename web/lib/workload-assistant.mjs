/** Explicit user-entered workload assumptions; no cloud sizing or inferred defaults. */
export const assumptionFields=["requests_per_active_day","active_days_month","instances","runtime_hours_day","runtime_days_month","stored_entities","average_gb_per_entity","shared_storage_gb","outbound_kb_per_request","other_outbound_gb"];
const MAX=10n**14n-1n;
const zero={n:0n,s:0},scale=(x,s)=>x.n*10n**BigInt(s-x.s);
function decimal(raw,label,whole=false,max=null){if(raw==="")return null;if(typeof raw!=="string"||! /^(?:0|[1-9]\d{0,11})(?:\.\d{1,6})?$/.test(raw)||whole&&raw.includes("."))throw Error(label+" must be a nonnegative plain "+(whole?"integer":"decimal")+" or blank (up to six fractional digits).");let [w,f=""]=raw.split("."),r={n:BigInt(w+f),s:f.length};if(max!==null&&r.n>BigInt(max)*10n**BigInt(r.s))throw Error(label+" exceeds allowed bound.");return r}
function mul(...xs){if(xs.some(x=>x===null))return null;return xs.reduce((a,b)=>({n:a.n*b.n,s:a.s+b.s}),{n:1n,s:0})}
function add(a,b){if(a===null||b===null)return null;let s=Math.max(a.s,b.s);return {n:scale(a,s)+scale(b,s),s}}
function out(x){if(x===null)return null;let s=x.s,n=x.n;while(s>0&&n%10n===0n){n/=10n;s--}if(s>12||n>MAX*10n**BigInt(s)+10n**BigInt(s)-1n)throw Error("Derived workload exceeds supported wizard precision or magnitude. Reduce assumption precision or split the workload.");let raw=n.toString().padStart(s+1,"0");return s?raw.slice(0,-s)+"."+raw.slice(-s):raw}
export function deriveWorkload(users,assumptions){if(!assumptions||typeof assumptions!=="object"||Array.isArray(assumptions)||Object.keys(assumptions).length!==assumptionFields.length||assumptionFields.some(k=>!Object.hasOwn(assumptions,k)))throw Error("Invalid workload assumption fields.");
 const u=decimal(users,"Monthly active users",true);
 const x={};for(const key of assumptionFields){const whole=["active_days_month","runtime_days_month","instances","stored_entities"].includes(key),max=key.endsWith("days_month")?31:key==="runtime_hours_day"?24:null;x[key]=decimal(assumptions[key],key.replaceAll("_"," "),whole,max);}
 const per=mul(x.requests_per_active_day,x.active_days_month);
 const total=mul(u,per);
 const hours=mul(x.instances,x.runtime_hours_day,x.runtime_days_month);
 const storage=add(mul(x.stored_entities,x.average_gb_per_entity),x.shared_storage_gb);
 const reqTransfer=mul(total,x.outbound_kb_per_request);
 const transfer=add(reqTransfer===null?null:{n:reqTransfer.n,s:reqTransfer.s+6},x.other_outbound_gb);
 const result={requests_per_user_month:out(per),monthly_requests:out(total),hours:out(hours),storage_gb_month:out(storage),transfer_gb:out(transfer)};
 return {kind:"openlab_explicit_workload_assumptions",users,assumptions:{...assumptions},derived:result,notes:["All input factors explicitly supplied; blanks remain unknown. This is an assumption model, not measured traffic or provisioned capacity.","Requests = per-user daily requests × active days × monthly users. Compute instance-hours = instances × running hours/day × days. Storage = average retained entities × average GB/entity + shared GB.","Outbound decimal GB = total requests × outbound KB/request ÷ 1,000,000 + other outbound GB. Use matching provider units; no GiB conversion, cache, burst, concurrency, events, query counts or overhead inferred.","Do not interpret user count, hours or request averages as server/GPU capacity, availability or free-tier eligibility. Add all other charges and verify actual workload."]};
}
