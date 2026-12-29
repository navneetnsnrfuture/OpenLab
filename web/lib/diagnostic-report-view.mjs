/** Strict browser-local viewer of sanitized OpenLab diagnostic CLI reports. */
import {parseValidatedJson} from "./devtools-json.mjs";
const ERROR="Invalid or unsupported diagnostic report. Use only sanitized OpenLab CLI output; raw certificates, requests, logs and system dumps are refused.";
const bad=()=>{throw Error(ERROR)};
const object=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const shape=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const int=(x,min,max)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
const bool=x=>typeof x==="boolean";
const nullableBool=x=>x===null||bool(x);
const hash=x=>typeof x==="string"&&x.length===64&&/^[0-9a-f]{64}$/.test(x);
export const LIMITATIONS=Object.freeze({
 certificate:Object.freeze([
  "Metadata from explicit trusted public certificate file only. No endpoint connection, chain/signature/trust/revocation validation or current server certificate check.",
  "Exact ASCII requested SAN matching only; wildcard, IDNA conversion, CN fallback and full hostname verification unsupported. No actual SAN/subject/issuer names, serial number or identity value exported.",
  "Time/key metadata and exact match do not establish TLS security, certificate ownership, CA trust or correct deployment. Clock accuracy and source provenance depend on operator."
 ]),
 http:Object.freeze([
  "One explicit authorized local development request to 127.0.0.1 only. No DNS, port scanning, remote endpoint, redirect follow, credentials or header/body disclosure.",
  "Elapsed time to response headers is one observed local sample, not performance/uptime/availability/security guarantee. Header presence not policy correctness.",
  "HEAD is default; optional GET requires explicit operator confirmation for a safe test endpoint. Do not use against unknown or state-changing paths. No POST/PUT/DELETE/PATCH or automatic scheduling."
 ]),
 hardware:Object.freeze([
  "Local OS-reported logical CPU count, physical-memory capacity and explicitly requested filesystem capacity when available. Container/cgroup limits, actual available memory and usable performance can differ; not a load test.",
  "No GPU enumeration, disk content traversal, network, internet/public IP, machine serial, hostname, hardware identifiers, environment credentials, benchmarks or electricity measurement. Optional disk capacity reports only the filesystem containing the current directory, not free space or total machine storage.",
  "Missing fields are unknown. Enter independently measured average system watts, runtime, tariff and incremental expenses in Personal Cloud. This report cannot establish local AI model fit or deployment capacity."
 ])
});
const LEGACY_HARDWARE_LIMITS=[...LIMITATIONS.hardware];LEGACY_HARDWARE_LIMITS[0]='Only local OS-reported logical CPU count and physical-memory capacity when available. Container/cgroup limits, actual available memory and usable performance can differ; not a load test.';LEGACY_HARDWARE_LIMITS[1]='No GPU enumeration, disk inspection, network, internet/public IP, machine serial, hostname, hardware identifiers, environment credentials, benchmarks or electricity measurement.';
const exactLimits=(x,expected)=>Array.isArray(x)&&x.length===expected.length&&x.every((v,i)=>v===expected[i]);
const HEADER_KEYS=Object.freeze(["content-type","content-security-policy","x-content-type-options","referrer-policy","x-frame-options"]);
const CERT_KEYS=["version","kind","sha256_der_fingerprint","sha256_input_bytes","checked_at_utc","not_before_utc","not_after_utc","declared_interval_state","remaining_seconds_to_not_after","public_key_algorithm","public_key_bits","signature_algorithm_oid","ca_flag_declared","san_dns_count","san_ip_count","wildcard_dns_entries","exact_san_match_for_supplied_identity","limitations"];
const HTTP_KEYS=["kind","method","observed_status","elapsed_to_headers_ms","redirect_not_followed","header_presence","response_body_read","credentials_sent","limitations"];
const SYSTEM_KEYS=["kind","os_family","architecture","logical_cpu_count","physical_memory_bytes","gpu_model","gpu_vram_bytes","disk_capacity_bytes","measured_average_watts","limitations"];

// Python datetime.isoformat() UTC, exact real calendar date and six fractional digits if present.
// BigInt microseconds avoids accidental millisecond rounding when checking declared interval.
function timestamp(value){
 if(typeof value!=="string"||value.length>32)bad();
 const match=/^([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]{6}))?\+00:00$/.exec(value);
 if(!match||match[0]!==value||match[1].startsWith("0000"))bad();
 const ms=Date.parse(match[1]+"Z");
 if(!Number.isSafeInteger(ms)||new Date(ms).toISOString().slice(0,19)!==match[1])bad();
 return BigInt(ms)*1000n+BigInt(match[2]??"0");
}
function cert(x){
 if(!shape(x,CERT_KEYS)||x.version!==1||!hash(x.sha256_der_fingerprint)||!hash(x.sha256_input_bytes)
     ||!int(x.remaining_seconds_to_not_after,-315537897600,315537897600)
     ||!["RSA","EC","DSA","Ed25519","Ed448","Unknown"].includes(x.public_key_algorithm)
     ||!(x.public_key_algorithm==="Unknown"?x.public_key_bits===null:
        x.public_key_algorithm==="Ed25519"?x.public_key_bits===256:
        x.public_key_algorithm==="Ed448"?x.public_key_bits===456:int(x.public_key_bits,1,1048576))
     ||typeof x.signature_algorithm_oid!=="string"||x.signature_algorithm_oid.length>128
     ||!(/^(?:0|1|2)(?:\.(?:0|[1-9][0-9]{0,20})){1,24}$(?![\s\S])/).test(x.signature_algorithm_oid)
     ||!nullableBool(x.ca_flag_declared)||!nullableBool(x.exact_san_match_for_supplied_identity)
     ||!int(x.san_dns_count,0,1000)||!int(x.san_ip_count,0,1000)||x.san_dns_count+x.san_ip_count>1000
     ||!int(x.wildcard_dns_entries,0,x.san_dns_count)
     ||!exactLimits(x.limitations,LIMITATIONS.certificate))bad();
 const checked=timestamp(x.checked_at_utc),before=timestamp(x.not_before_utc),after=timestamp(x.not_after_utc);
 if(before>after)bad();
 const state=checked<before?"not_yet_valid":checked>after?"expired":"within_declared_interval";
 if(x.declared_interval_state!==state)bad();
 // Python datetime.total_seconds uses floating-point; allow at most one second
 // difference on extreme date boundaries, while refusing fabricated large durations.
 const delta=BigInt(x.remaining_seconds_to_not_after)-(after-checked)/1000000n;
 if(delta < -1n || delta > 1n)bad();
 return {
  version:1,kind:"offline_public_certificate_metadata",sha256_der_fingerprint:x.sha256_der_fingerprint,
  sha256_input_bytes:x.sha256_input_bytes,checked_at_utc:x.checked_at_utc,not_before_utc:x.not_before_utc,
  not_after_utc:x.not_after_utc,declared_interval_state:state,remaining_seconds_to_not_after:x.remaining_seconds_to_not_after,
  public_key_algorithm:x.public_key_algorithm,public_key_bits:x.public_key_bits,
  signature_algorithm_oid:x.signature_algorithm_oid,ca_flag_declared:x.ca_flag_declared,san_dns_count:x.san_dns_count,
  san_ip_count:x.san_ip_count,wildcard_dns_entries:x.wildcard_dns_entries,
  exact_san_match_for_supplied_identity:x.exact_san_match_for_supplied_identity,limitations:[...LIMITATIONS.certificate]
 };
}
function http(x){
 if(!shape(x,HTTP_KEYS)||!["HEAD","GET"].includes(x.method)||!int(x.observed_status,100,999)
     ||typeof x.elapsed_to_headers_ms!=="string"||!(/^(?:0|[1-9][0-9]{0,11})\.[0-9]{3}$(?![\s\S])/).test(x.elapsed_to_headers_ms)
     ||x.redirect_not_followed!==(x.observed_status>=300&&x.observed_status<=399)
     ||!shape(x.header_presence,HEADER_KEYS)||!HEADER_KEYS.every(k=>bool(x.header_presence[k]))
     ||x.response_body_read!==false||x.credentials_sent!==false||!exactLimits(x.limitations,LIMITATIONS.http))bad();
 return {kind:"local_loopback_http_smoke",method:x.method,observed_status:x.observed_status,
   elapsed_to_headers_ms:x.elapsed_to_headers_ms,redirect_not_followed:x.redirect_not_followed,
   header_presence:Object.fromEntries(HEADER_KEYS.map(k=>[k,x.header_presence[k]])),
   response_body_read:false,credentials_sent:false,limitations:[...LIMITATIONS.http]};
}
function hardware(x){
 if(!shape(x,SYSTEM_KEYS)||!["Windows","Linux","Darwin","FreeBSD","Other / unknown"].includes(x.os_family)
     ||!["amd64","x86_64","arm64","aarch64","i386","i686","riscv64","Other / unknown"].includes(x.architecture)
     ||!(x.logical_cpu_count===null||int(x.logical_cpu_count,1,1048576))
     ||!(x.physical_memory_bytes===null||(typeof x.physical_memory_bytes==="string"&&/^[1-9][0-9]{0,19}$(?![\s\S])/.test(x.physical_memory_bytes)&&BigInt(x.physical_memory_bytes)<=18446744073709551615n))
     ||x.gpu_model!==null||x.gpu_vram_bytes!==null||!(x.disk_capacity_bytes===null||(typeof x.disk_capacity_bytes==="string"&&/^[1-9][0-9]{0,19}$(?![\s\S])/.test(x.disk_capacity_bytes)&&BigInt(x.disk_capacity_bytes)<=18446744073709551615n))||x.measured_average_watts!==null
     ||!(exactLimits(x.limitations,LIMITATIONS.hardware)||(x.disk_capacity_bytes===null&&exactLimits(x.limitations,LEGACY_HARDWARE_LIMITS))))bad();
 return {kind:"local_hardware_capacity_snapshot",os_family:x.os_family,architecture:x.architecture,
  logical_cpu_count:x.logical_cpu_count,physical_memory_bytes:x.physical_memory_bytes,gpu_model:null,
  gpu_vram_bytes:null,disk_capacity_bytes:x.disk_capacity_bytes,measured_average_watts:null,limitations:[...LIMITATIONS.hardware]};
}
export function parseDiagnosticReport(text){
 try{
  const x=parseValidatedJson(text,64*1024);
  const nonStrings=text.replace(/"(?:[^"\\]|\\[\s\S])*"/g,'""');
  for(const m of nonStrings.matchAll(/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/g))
    if(!/^(?:0|-?[1-9][0-9]{0,14})$/.test(m[0]))bad();
  if(!object(x))bad();
  if(x.kind==="offline_public_certificate_metadata")return cert(x);
  if(x.kind==="local_loopback_http_smoke")return http(x);
  if(x.kind==="local_hardware_capacity_snapshot")return hardware(x);
  return bad();
 }catch{return bad();}
}
