import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {join} from "node:path";
import {LIMITATIONS,parseDiagnosticReport} from "./diagnostic-report-view.mjs";
const cert=()=>({version:1,kind:"offline_public_certificate_metadata",sha256_der_fingerprint:"a".repeat(64),
 sha256_input_bytes:"b".repeat(64),checked_at_utc:"2026-12-29T03:00:00.123456+00:00",
 not_before_utc:"2026-12-28T03:00:00+00:00",not_after_utc:"2026-12-29T04:00:00+00:00",
 declared_interval_state:"within_declared_interval",remaining_seconds_to_not_after:3599,public_key_algorithm:"RSA",
 public_key_bits:2048,signature_algorithm_oid:"1.2.840.113549.1.1.11",ca_flag_declared:false,san_dns_count:2,
 san_ip_count:1,wildcard_dns_entries:1,exact_san_match_for_supplied_identity:null,limitations:[...LIMITATIONS.certificate]});
const http=()=>({kind:"local_loopback_http_smoke",method:"HEAD",observed_status:302,elapsed_to_headers_ms:"4.123",
 redirect_not_followed:true,header_presence:{"content-type":true,"content-security-policy":false,
 "x-content-type-options":true,"referrer-policy":false,"x-frame-options":false},
 response_body_read:false,credentials_sent:false,limitations:[...LIMITATIONS.http]});
const hardware=()=>({kind:"local_hardware_capacity_snapshot",os_family:"Linux",architecture:"x86_64",
 logical_cpu_count:8,physical_memory_bytes:"8589934592",gpu_model:null,gpu_vram_bytes:null,disk_capacity_bytes:null,
 measured_average_watts:null,limitations:[...LIMITATIONS.hardware]});
const parse=x=>parseDiagnosticReport(JSON.stringify(x));
test("normalized certificate with time microsecond consistency and unknown",()=>{
 assert.deepEqual(parse(cert()),cert());
 const x=cert();x.checked_at_utc="2026-12-29T04:00:01+00:00";x.declared_interval_state="expired";x.remaining_seconds_to_not_after=-1;
 assert.deepEqual(parse(x),x);
});
test("HTTP status, header presence, exact elapsed string and hardware capacity",()=>{
 assert.deepEqual(parse(http()),http());assert.deepEqual(parse(hardware()),hardware());
 const x=hardware();x.logical_cpu_count=null;x.physical_memory_bytes=null;assert.deepEqual(parse(x),x);
});
test("raw data and unknown sensitive fields rejected with sanitized error",()=>{
 const canary="synthetic-sensitive-hostname";
 for(const obj of [
  {...cert(),hostname:canary}, {...cert(),signature_algorithm_oid:canary},
  {...http(),response_body:canary}, {...http(),header_presence:{...http().header_presence,authorization:canary}},
  {...hardware(),gpu_model:canary}, {...hardware(),limitations:[canary]},
  {url:canary,body:canary},
 ])assert.throws(()=>parse(obj),err=>!err.message.includes(canary));
});
test("inconsistent fields, times, statuses, mode and numeric bounds rejected",()=>{
 for(const obj of [
  {...cert(),checked_at_utc:"2026-02-30T03:00:00+00:00"},
  {...cert(),remaining_seconds_to_not_after:5000},
  {...cert(),declared_interval_state:"expired"},
  {...cert(),wildcard_dns_entries:3},
  {...cert(),public_key_algorithm:"Ed25519",public_key_bits:2048},
  {...cert(),sha256_input_bytes:"z".repeat(64)},
  {...http(),observed_status:200},{...http(),elapsed_to_headers_ms:"1.00"},{...http(),response_body_read:true},
  {...http(),credentials_sent:0},{...http(),header_presence:{...http().header_presence,"content-type":"true"}},
  {...hardware(),logical_cpu_count:0},{...hardware(),physical_memory_bytes:"18446744073709551616"},
  {...hardware(),measured_average_watts:0},{...hardware(),architecture:"custom"},
 ])assert.throws(()=>parse(obj));
});
test("duplicate decoded fields, decimal/exponent precision traps and bounds rejected",()=>{
 const raw=JSON.stringify(hardware());
 for(const text of [raw.replace('"logical_cpu_count":8','"logical_cpu_count":8,"\\u006cogical_cpu_count":8'),
  raw.replace('"logical_cpu_count":8','"logical_cpu_count":8.00000000001'),
  raw.replace('"logical_cpu_count":8','"logical_cpu_count":8e0'),
  raw.replace('"logical_cpu_count":8','"logical_cpu_count":-0'),
  raw.replace('"logical_cpu_count":8','"logical_cpu_count":9007199254740993'),
  raw+"x","[".repeat(2000)+"]".repeat(2000)," ".repeat(65536)+raw])
  assert.throws(()=>parseDiagnosticReport(text));
});
test("actual synthetic certificate, isolated local HTTP and generic hardware CLI outputs",
 {skip:!process.env.OPENLAB_DIAGNOSTIC_FIXTURES},()=>{
 const read=name=>parseDiagnosticReport(readFileSync(join(process.env.OPENLAB_DIAGNOSTIC_FIXTURES,name),"utf8"));
 const c=read("certificate.json"),h=read("http.json"),s=read("hardware.json");
 assert.equal(c.kind,"offline_public_certificate_metadata");assert.equal(c.exact_san_match_for_supplied_identity,true);
 assert.equal(c.public_key_algorithm,"Ed25519");assert.equal(c.public_key_bits,256);
 assert.equal(h.kind,"local_loopback_http_smoke");assert.equal(h.observed_status,302);assert.equal(h.redirect_not_followed,true);
 assert.equal(h.header_presence["content-security-policy"],true);assert.equal(h.response_body_read,false);
 assert.equal(s.logical_cpu_count,8);assert.equal(s.physical_memory_bytes,"8589934592");
 assert.ok(!JSON.stringify([c,h,s]).includes("fixture-secret-not-real"));
 for(const x of [c,h,s])assert.deepEqual(parse(x),x);
});

test("opt-in filesystem capacity is exact, bounded and legacy reports remain usable",()=>{
 const x=hardware();x.disk_capacity_bytes="123456789012345";assert.deepEqual(parse(x),x);
 const legacy=hardware();legacy.limitations[0]='Only local OS-reported logical CPU count and physical-memory capacity when available. Container/cgroup limits, actual available memory and usable performance can differ; not a load test.';legacy.limitations[1]="No GPU enumeration, disk inspection, network, internet/public IP, machine serial, hostname, hardware identifiers, environment credentials, benchmarks or electricity measurement.";
 assert.deepEqual(parse(legacy),hardware());
 for(const disk of ["0","-1","18446744073709551616","10\n",5,{},true]){
  assert.throws(()=>parse({...hardware(),disk_capacity_bytes:disk}));
 }
 assert.throws(()=>parse({...legacy,disk_capacity_bytes:"100"}));
});
