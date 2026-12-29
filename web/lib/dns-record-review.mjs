/** Bounded browser-local screening of a normalized subset of DNS records.
 * No resolver, zone parser, network, mutation, record contents in output or correctness claim.
 */
import {parseValidatedJson} from "./devtools-json.mjs";
const TYPES=Object.freeze(["A","AAAA","CNAME","MX","NS","TXT","CAA"]);
const MAX_ROWS=200;
const error=()=>{throw Error("Invalid normalized DNS JSON. Provide a bounded array of sanitized records; duplicate keys, complex zone files and unsupported numeric notation are refused.")};
const object=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const shape=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const int=(x,min,max)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
const label=(s,owner)=>owner
 ? /^[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?$(?![\s\S])$/i.test(s)
 : /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$(?![\s\S])$/i.test(s);
// The normalized subset uses absolute ASCII names with terminal dot only.
// Root target is supported separately for explicit null MX, not hosts/owners.
function name(s,owner=false){
 if(typeof s!=="string"||s.length<2||s.length>254||!s.endsWith(".")||!/^[\x21-\x7e]+$(?![\s\S])$/.test(s))return null;
 const parts=s.slice(0,-1).split(".");
 if(parts.length===0||parts.some((part,i)=>!(owner&&i===0&&part==="*"&&parts.length>1)&&!label(part,owner)))return null;
 return s.toLowerCase();
}
function ipv4(value){
 if(typeof value!=="string"||value.length>15)return null;
 const parts=value.split(".");
 if(parts.length!==4||parts.some(p=>!(/^(?:0|[1-9][0-9]{0,2})$(?![\s\S])$/).test(p)||Number(p)>255))return null;
 return parts.map(Number);
}
function ipv6(value){
 if(typeof value!=="string"||value.length<2||value.length>45||!value.includes(":")||!/^[0-9a-f:.]+$(?![\s\S])$/i.test(value))return null;
 let text=value.toLowerCase();
 if(text.includes(".")){
  const last=text.lastIndexOf(":");const tail=ipv4(text.slice(last+1));
  if(!tail)return null;
  text=text.slice(0,last+1)+((tail[0]<<8)|tail[1]).toString(16)+":"+((tail[2]<<8)|tail[3]).toString(16);
 }
 const segments=text.split("::");
 if(segments.length>2)return null;
 const left=segments[0]?segments[0].split(":"):[];
 const right=segments.length===2&&segments[1]?segments[1].split(":"):[];
 if([...left,...right].some(p=>!(/^[0-9a-f]{1,4}$(?![\s\S])$/).test(p)))return null;
 if(segments.length===1&&left.length!==8)return null;
 if(segments.length===2&&left.length+right.length>=8)return null;
 const blocks=segments.length===1?left:[...left,...Array(8-left.length-right.length).fill("0"),...right];
 return blocks.map(p=>p.padStart(4,"0")).join(":");
}
const printable=(x,max)=>typeof x==="string"&&x.length<=max&&/^[\x20-\x7e]*$(?![\s\S])$/.test(x);
function recordValue(type,v){
 switch(type){
  case "A":{const parts=ipv4(v);return parts?parts.join("."):null;}
  case "AAAA":return ipv6(v);
  case "CNAME":case "NS":return name(v);
  case "TXT":return printable(v,255)?v:null;
  case "MX":{
   if(!shape(v,["preference","exchange"])||!int(v.preference,0,65535))return null;
   if(v.exchange===".")return v.preference===0?[0,"."]:null;
   const exchange=name(v.exchange);return exchange?[v.preference,exchange]:null;
  }
  case "CAA":{
   if(!shape(v,["flags","tag","value"])||!int(v.flags,0,255)||typeof v.tag!=="string"
       ||!(/^[a-z0-9]{1,15}$(?![\s\S])$/i).test(v.tag)||!printable(v.value,255))return null;
   return [v.flags,v.tag.toLowerCase(),v.value];
  }
  default:return null;
 }
}
function add(map,key,row){
 if(!map.has(key))map.set(key,[]);
 map.get(key).push(row);
}
export function reviewDnsRecords(text){
 let values;
 try{
  values=parseValidatedJson(text,128*1024);
  const stripped=text.replace(/"(?:[^"\\]|\\[\s\S])*"/g,'""');
  for(const match of stripped.matchAll(/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/g))
    if(!/^(?:0|[1-9][0-9]{0,9})$/.test(match[0]))error();
 }catch{return error();}
 if(!Array.isArray(values)||values.length<1||values.length>MAX_ROWS)error();
 const rows=[],issues=[],byType=Object.fromEntries(TYPES.map(t=>[t,0]));
 const exact=new Map(),rrsets=new Map(),owners=new Map();
 let valid=0,invalid=0,unsupported=0;
 const issue=(code,indices)=>issues.push({code,rows:[...new Set(indices)].sort((a,b)=>a-b)});
 values.forEach((value,index)=>{
  const row=index+1,known=object(value)&&TYPES.includes(value.type);
  if(!shape(value,["owner","type","ttl","value"])||typeof value.type!=="string"||!(/^[A-Z][A-Z0-9]{0,15}$(?![\s\S])$/).test(value.type)){
   invalid++;rows.push({row,type_label:known?value.type:"unknown",status:"invalid"});issue("invalid_shape",[row]);return;
  }
  if(!known){
   unsupported++;rows.push({row,type_label:"unsupported",status:"unsupported"});issue("unsupported_type",[row]);return;
  }
  const owner=name(value.owner,true),rdata=recordValue(value.type,value.value),ttl=value.ttl;
  let ok=true;
  if(owner===null){ok=false;issue("invalid_owner",[row]);}
  if(!int(ttl,0,2147483647)){ok=false;issue("invalid_ttl",[row]);}
  if(rdata===null){ok=false;issue("invalid_value",[row]);}
  if(!ok){invalid++;rows.push({row,type_label:value.type,status:"invalid"});return;}
  valid++;byType[value.type]++;rows.push({row,type_label:value.type,status:"supported_syntax"});
  const item={row,type:value.type,ttl,rdata};
  add(exact,JSON.stringify([owner,value.type,ttl,rdata]),row);
  add(rrsets,JSON.stringify([owner,value.type]),item);
  add(owners,owner,item);
  if(value.type==="CNAME"&&owner===rdata)issue("cname_self_target",[row]);
  if(value.type==="CAA"&&rdata[0]!==0&&rdata[0]!==128)issue("caa_reserved_flags",[row]);
 });
 for(const group of exact.values())if(group.length>1)issue("duplicate_record",group);
 for(const group of rrsets.values()){
  if(new Set(group.map(x=>x.ttl)).size>1)issue("rrset_ttl_mismatch",group.map(x=>x.row));
  if(group[0].type==="CNAME"&&new Set(group.map(x=>x.rdata)).size>1)issue("cname_multiple_targets",group.map(x=>x.row));
  if(group[0].type==="MX"&&group.some(x=>x.rdata[1]===".")&&group.some(x=>x.rdata[1]!=="."))issue("null_mx_coexistence",group.map(x=>x.row));
 }
 for(const group of owners.values())
  if(group.some(x=>x.type==="CNAME")&&group.some(x=>x.type!=="CNAME"))issue("cname_coexistence",group.map(x=>x.row));
 issues.sort((a,b)=>a.rows[0]-b.rows[0]||a.code.localeCompare(b.code));
 return {kind:"offline_dns_record_screening_v1",record_count:values.length,supported_syntax_count:valid,invalid_count:invalid,
  unsupported_count:unsupported,supported_type_counts:byType,rows,review_prompts:issues,status:"manual_review_required",
  authoritative_dns:"not_checked",propagation:"not_checked",tls:"not_checked",changes:"not_executed"};
}
