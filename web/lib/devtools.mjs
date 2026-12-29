/** Browser-local developer tools. No network, storage, arbitrary commands or regex execution. */
export { formatJson, decodeJwt } from "./devtools-json.mjs";
export { reviewDockerfile, reviewHttpHeaders } from "./devtools-static.mjs";

const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const NIL="00000000-0000-0000-0000-000000000000";
const MAX="ffffffff-ffff-ffff-ffff-ffffffffffff";
const UUID_NOTICE="Canonical format, version and variant check only; it does not establish identity, provenance or uniqueness.";

export function validateUuid(value) {
  if(typeof value!=="string"||value.length!==36||!UUID.test(value)){
    return {kind:"uuid_validation",format_valid:false,valid:false,normalized:null,version:null,variant:"invalid",notice:UUID_NOTICE};
  }
  const normalized=value.toLowerCase();
  if(normalized===NIL||normalized===MAX){
    return {kind:"uuid_validation",format_valid:true,valid:true,normalized,version:null,variant:normalized===NIL?"nil":"max",notice:UUID_NOTICE};
  }
  const bits=parseInt(normalized[19],16);
  const variant=(bits&8)===0?"ncs_reserved":(bits&12)===8?"rfc9562":(bits&14)===12?"microsoft_reserved":"future_reserved";
  const version=variant==="rfc9562"?parseInt(normalized[14],16):null;
  return {kind:"uuid_validation",format_valid:true,valid:variant==="rfc9562"&&version>=1&&version<=8,
          normalized,version,variant,notice:UUID_NOTICE};
}

export function generateUuid(count=1) {
  if(!Number.isInteger(count)||count<1||count>50)throw new Error("Generate 1–50 UUIDs at a time.");
  const random=globalThis.crypto;
  if(!random||typeof random.randomUUID!=="function")throw new Error("Secure browser UUID generation unavailable.");
  const uuids=[];
  for(let i=0;i<count;i++){
    const value=validateUuid(random.randomUUID());
    if(!value.valid||value.version!==4||value.variant!=="rfc9562"||uuids.includes(value.normalized)){
      throw new Error("Secure UUID generation did not return a distinct version-4 value.");
    }
    uuids.push(value.normalized);
  }
  return {kind:"uuid_v4_generation",uuids,notice:"Generated using browser crypto.randomUUID; no uniqueness beyond this local batch is guaranteed."};
}

// Numeric 5-field subset adapted from the existing public local toolkit.
// No scheduler, time-zone evaluation, arbitrary regex input or commands.
const FIELDS=[["minute",0,59],["hour",0,23],["day of month",1,31],["month",1,12],["day of week",0,6]];
function integer(s,min,max){
  if(typeof s!=="string"||s.trim()!==s||!/^[0-9]{1,2}$/.test(s))throw new Error("Use numeric fields only.");
  const n=Number(s);
  if(n<min||n>max)throw new Error("Field value outside "+min+"–"+max+".");
  return n;
}
function parseField(s,min,max){
  if(s.length>100||!s||!/^[0-9*,/-]+$/.test(s))throw new Error("Unsupported cron field.");
  const values=new Set(),parts=s.split(",");
  if(parts.length>60||parts.includes(""))throw new Error("Invalid cron list.");
  for(const part of parts){
    const split=part.split("/");
    if(split.length>2)throw new Error("Invalid cron step.");
    const base=split[0],step=split[1]===undefined?1:integer(split[1],1,max-min+1);
    let start,end;
    if(base==="*"){start=min;end=max;}
    else if(base.includes("-")){
      const pair=base.split("-");
      if(pair.length!==2)throw new Error("Invalid cron range.");
      start=integer(pair[0],min,max);end=integer(pair[1],min,max);
      if(start>end)throw new Error("Cron range must ascend.");
    }else{
      start=integer(base,min,max);end=start;
      if(split.length>1)throw new Error("Use a wildcard or range with a step.");
    }
    for(let n=start;n<=end;n+=step)values.add(n);
  }
  if(!values.size)throw new Error("Empty cron field.");
  return [...values].sort((a,b)=>a-b);
}
function combinedDays(dom,dow) {
  if(dom==="*"&&dow==="*")return "Both day fields are wildcard; eligible calendar dates are restricted only by the month field.";
  if(dom==="*"&&!dow.includes("*"))return "Day of month is wildcard; common five-field cron uses the selected day-of-week values.";
  if(dow==="*"&&!dom.includes("*"))return "Day of week is wildcard; common five-field cron uses the selected day-of-month values that exist in each month.";
  if(dom.includes("*")||dow.includes("*"))return "Wildcard steps/lists in day fields can change day-combination behavior across schedulers. Verify the chosen implementation rather than assuming AND or OR.";
  return "Traditional Vixie/Cronie cron normally matches day-of-month OR day-of-week when both are restricted. Other schedulers can differ; verify the specific scheduler.";
}

export function explainCron(text){
  if(typeof text!=="string"||text.length>512||new TextEncoder().encode(text).length>512)throw new Error("Cron input exceeds the allowed size.");
  if(Array.from(text).some(c=>c.charCodeAt(0)<32&&!["\t","\n","\r"].includes(c)||c.charCodeAt(0)===127))throw new Error("Cron contains unsupported controls.");
  const fields=text.trim().split(/\s+/);
  if(fields.length!==5)throw new Error("Use exactly five numeric cron fields: minute hour day-of-month month day-of-week.");
  const result=FIELDS.map(([field,min,max],i)=>{
    const matches=parseField(fields[i],min,max);
    return {field,expression:fields[i],matches,description:matches.length===max-min+1?"Every supported value":matches.join(", ")};
  });
  return {kind:"cron_explanation",fields:result,day_semantics:combinedDays(fields[2],fields[4]),limitations:[
    "Validation/explanation only: no next-run timestamps, jobs, schedules or commands are created or executed.",
    "Five-field numeric subset only; Sunday=0 through Saturday=6. Named days/months, Sunday=7, seconds, timezone directives, macros and extended scheduler syntax are unsupported.",
    "Day-of-month values 29–31 do not occur in every month. The lists show field matches, not valid calendar dates.",
    "Combined day semantics, timezone, daylight-saving skips/duplicates and actual runtime depend on the scheduler."
  ]};
}
