import test from "node:test";
import assert from "node:assert/strict";
import { formatJson,decodeJwt,validateUuid,generateUuid,explainCron,reviewDockerfile,reviewHttpHeaders } from "./lab/devtools.mjs";

const codes=result=>result.findings.map(f=>f.code);

test("JSON preserves exact numbers, property order and string meaning without evaluation",()=>{
  const source=' { "big":900719925474099312345, "huge":1e400, "negative_zero":-0, "x":[true,null,"<script>😀</script>"] } ';
  const r=formatJson(source,4);
  assert.equal(r.top_level_type,"object");
  assert.ok(r.formatted.includes("900719925474099312345"));
  assert.ok(r.formatted.includes("1e400"));
  assert.ok(r.formatted.includes("-0"));
  assert.ok(r.formatted.includes("\n    \"big\""));
  assert.ok(!r.formatted.includes("<script>"));
  assert.equal(JSON.parse(r.compact).x[2],"<script>😀</script>");
  assert.equal(r.compact,'{"big":900719925474099312345,"huge":1e400,"negative_zero":-0,"x":[true,null,"\\u003cscript\\u003e😀\\u003c/script\\u003e"]}');
  assert.equal(formatJson("0").top_level_type,"number");
  assert.equal(formatJson("null").top_level_type,"null");
  assert.equal(formatJson('"synthetic"').top_level_type,"string");
});

test("JSON rejects duplicates, malformed structures, invalid Unicode and prototype side effects",()=>{
  for(const bad of ['{"a":1,"\\u0061":2}', '{"a":1,}', '[1,]', '01', '1.', '1e+', 'NaN', 'Infinity', '/*x*/{}',
    '{"text":"\\ud800"}','{"text":"\\udc00"}','{"text":"line\nbreak"}','{unquoted:1}','{} extra',' {"x": } ']){
    assert.throws(()=>formatJson(bad),/Invalid JSON|Duplicate/);
  }
  const prototype=formatJson('{"__proto__":{"polluted":true},"constructor":{"prototype":{"polluted":true}}}');
  assert.ok(prototype.compact.includes("__proto__"));
  assert.equal(({}).polluted,undefined);
  assert.throws(()=>formatJson('{}',3),/indentation/);
});

test("JSON bounded input, nesting, node count and formatted output",()=>{
  assert.throws(()=>formatJson(" ".repeat(128*1024+1)),/size/);
  assert.throws(()=>formatJson("[".repeat(66)+"0"+"]".repeat(66)),/nesting/);
  assert.throws(()=>formatJson("["+Array.from({length:50001},()=>"0").join(",")+"]"),/item count/);
  assert.throws(()=>formatJson("[".repeat(60)+Array.from({length:5000},()=>"0").join(",")+"]".repeat(59)+"]"),/Invalid JSON|output capacity/);
  const validLarge="[".repeat(60)+Array.from({length:5000},()=>"0").join(",")+"]".repeat(60);
  assert.throws(()=>formatJson(validLarge,4),/output capacity/);
});

const b64=text=>Buffer.from(text,"utf8").toString("base64url");
const jwt=(header,payload,signature="AA")=>b64(header)+"."+b64(payload)+"."+signature;

test("JWT decodes synthetic token only to exact formatted JSON strings; no signature or verification",()=>{
  const token=jwt('{"alg":"HS256","typ":"JWT"}','{"sub":"synthetic","large":900719925474099312345}');
  const result=decodeJwt(token);
  assert.equal(result.kind,"jwt_decode_only");
  assert.ok(result.header.includes('"alg": "HS256"'));
  assert.ok(result.payload.includes("900719925474099312345"));
  assert.equal(result.signature_present,true);
  assert.ok(!Object.hasOwn(result,"signature"));
  assert.ok(!JSON.stringify(result).includes(token));
  assert.ok(result.notice.includes("not verified"));
  const unsigned=decodeJwt(jwt('{"alg":"none"}','{"demo":true}',""));
  assert.equal(unsigned.signature_present,false);
  assert.equal(decodeJwt(" \n"+token+"\n").payload,result.payload);
});

test("JWT rejects invalid or noncanonical encoding and malformed JSON with sanitized errors",()=>{
  for(const token of ["no-token",jwt('[]','{}'),jwt('{}','[]'),jwt('{}','{"a":1,"a":2}'),
    jwt('{}','{}',"AB"),jwt('{}','{}',"="),jwt('{}','{}',"a"),"abc=.abc.AA",
    b64('{}')+"."+Buffer.from([255]).toString("base64url")+".AA",
    "x".repeat(16*1024+1)]){
    assert.throws(()=>decodeJwt(token),err=>!err.message.includes(token));
  }
});

test("UUID canonical version/variant inspection and secure bounded v4 batch",()=>{
  const v4="550e8400-e29b-41d4-a716-446655440000";
  const r=validateUuid(v4.toUpperCase());
  assert.equal(r.valid,true);
  assert.equal(r.normalized,v4);
  assert.equal(r.version,4);
  assert.equal(r.variant,"rfc9562");
  assert.equal(validateUuid("00000000-0000-0000-0000-000000000000").variant,"nil");
  assert.equal(validateUuid("ffffffff-ffff-ffff-ffff-ffffffffffff").variant,"max");
  assert.equal(validateUuid("550e8400-e29b-91d4-a716-446655440000").valid,false);
  assert.equal(validateUuid("550e8400-e29b-41d4-0716-446655440000").variant,"ncs_reserved");
  assert.equal(validateUuid(v4+"\n").format_valid,false);
  assert.equal(validateUuid(null).valid,false);
  const batch=generateUuid(10);
  assert.equal(batch.uuids.length,10);
  assert.equal(new Set(batch.uuids).size,10);
  assert.ok(batch.uuids.every(value=>validateUuid(value).version===4));
  for(const count of [0,51,1.5,"2"])assert.throws(()=>generateUuid(count),/1–50/);
});

test("five numeric cron fields, lists, ranges and explicit day semantics",()=>{
  const r=explainCron("*/15 8-18/2 1,15 1-12 1-5");
  assert.deepEqual(r.fields[0].matches,[0,15,30,45]);
  assert.deepEqual(r.fields[1].matches,[8,10,12,14,16,18]);
  assert.deepEqual(r.fields[2].matches,[1,15]);
  assert.deepEqual(r.fields[4].matches,[1,2,3,4,5]);
  assert.ok(r.day_semantics.includes("OR"));
  assert.ok(explainCron("0 0 * * *").day_semantics.includes("Both"));
  assert.ok(explainCron("0 0 * * 1").day_semantics.includes("day-of-week"));
  assert.ok(explainCron("0 0 1 * *").day_semantics.includes("day-of-month"));
  assert.ok(explainCron("0 0 */2 * 1").day_semantics.includes("Wildcards")||explainCron("0 0 */2 * 1").day_semantics.includes("Wildcard steps"));
  assert.ok(r.limitations.some(x=>x.includes("29–31")));
});

test("cron rejects commands, names, macros, invalid values and extensions",()=>{
  for(const value of ["@daily","0 0 * * MON","0 0 * * 7","60 0 * * *","0 24 * * *","0 0 0 * *",
    "0 0 * 13 *","*/0 * * * *","5/2 * * * *","5-1 * * * *","1, * * * *",
    "0 0 * * * echo surprise","0 0 0 * * *","TZ=UTC 0 0 * * *","0 0 * * *\u0000","x".repeat(513)]){
    assert.throws(()=>explainCron(value));
  }
});

test("Dockerfile static prompts, generic output and line references without raw input",()=>{
  const source="FROM alpine:latest\nARG MY_SECRET_TOKEN=private-value\nCOPY . .\nRUN curl https://hidden.example/script \\\n | sh\nUSER root";
  const result=reviewDockerfile(source);
  assert.equal(result.stage_count,1);
  assert.equal(result.instruction_count,5);
  for(const code of ["unpinned_base","sensitive_setting_pattern","broad_context","download_pipe_pattern","explicit_root_user","healthcheck_not_visible"]){
    assert.ok(codes(result).includes(code));
  }
  assert.equal(result.findings.find(f=>f.code==="download_pipe_pattern").line,4);
  for(const raw of ["alpine:latest","MY_SECRET_TOKEN","private-value","https://hidden.example/script"]){
    assert.ok(!JSON.stringify(result).includes(raw));
  }
  const pinned="FROM alpine@sha256:"+"a".repeat(64)+" AS build\nRUN echo synthetic\nFROM build\nUSER 65532\nHEALTHCHECK CMD test";
  const multi=reviewDockerfile(pinned);
  assert.equal(multi.stage_count,2);
  assert.ok(!codes(multi).includes("unpinned_base"));
  assert.ok(!codes(multi).includes("explicit_root_user"));
  assert.ok(!codes(multi).includes("healthcheck_not_visible"));
});

test("Dockerfile unsupported syntax and output cap fail closed",()=>{
  for(const source of ["RUN test","FROM alpine\nUNKNOWN x","FROM alpine\nRUN <<EOF\nsecret\nEOF",
    "# escape=\x60\nFROM alpine","FROM alpine\nRUN echo \\", "FROM alpine\n"+"RUN echo x\n".repeat(201)]){
    assert.throws(()=>reviewDockerfile(source),err=>!err.message.includes("secret")&&!err.message.includes(source));
  }
  const capped=reviewDockerfile("FROM scratch\n"+"ADD . .\n".repeat(90));
  assert.equal(capped.findings.length,80);
  assert.equal(capped.findings_truncated,true);
  assert.ok(capped.total_findings>80);
});

test("HTTP response-header static review accepts redacted cookies and returns no raw values",()=>{
  const good=[
    "HTTP/1.1 200 OK","Content-Security-Policy: default-src 'self'; frame-ancestors 'none'",
    "Strict-Transport-Security: max-age=31536000","X-Content-Type-Options: nosniff",
    "Referrer-Policy: no-referrer","Cache-Control: no-store",
    "Set-Cookie: internal_cookie=REDACTED; Secure; HttpOnly; SameSite=Lax","",""
  ].join("\r\n");
  const r=reviewHttpHeaders(good);
  assert.equal(r.status_code,200);
  assert.equal(r.header_count,6);
  assert.deepEqual(codes(r),[]);
  assert.ok(!JSON.stringify(r).includes("internal_cookie"));
  const weird=reviewHttpHeaders([
    "HTTP/2 200","Content-Security-Policy: script-src 'unsafe-eval' https://private.example",
    "Strict-Transport-Security: max-age=0","Access-Control-Allow-Origin: *",
    "Access-Control-Allow-Credentials: true","X-Frame-Options: DENY","X-Frame-Options: SAMEORIGIN",
    "Set-Cookie: secret_name=synthetic; SameSite=None"
  ].join("\n"));
  for(const code of ["csp_unsafe_keyword","hsts_zero_age","cors_wildcard_credentials","repeated_policy_fields","cookie_attributes_review","samesite_none_without_secure"]){
    assert.ok(codes(weird).includes(code));
  }
  assert.ok(!JSON.stringify(weird).includes("private.example"));
  assert.ok(!JSON.stringify(weird).includes("secret_name"));
});

test("HTTP rejects unredacted credentials, folded fields, response bodies and excessive input",()=>{
  for(const text of ["Authorization: Bearer private-token","Cookie: secret=private-token","Set-Cookie: session=private-token; HttpOnly",
    "X-API-Key: private-token","HTTP/1.1 200 OK\nX: y\n\nresponse body"," X: y","X : y","X: y\rX2: z",
    Array.from({length:101},(_,i)=>"Header-"+i+": v").join("\n"),"X: "+"x".repeat(16*1024)]){
    assert.throws(()=>reviewHttpHeaders(text),err=>!err.message.includes("private-token")&&!err.message.includes(text));
  }
});

import {AI_GPU_DIRECTORY,searchAiGpuDirectory,AI_GPU_DIRECTORY_NOTICE} from "./lab/devtools-model-directory.mjs";
test("Curated 14 source links and bounded filtering",()=>{assert.equal(AI_GPU_DIRECTORY.length,14);assert.equal(new Set(AI_GPU_DIRECTORY.map(x=>x.id)).size,14);assert.ok(AI_GPU_DIRECTORY.every(x=>new URL(x.source_url).protocol==="https:"));assert.equal(searchAiGpuDirectory("NVIDIA","gpu").length,3);assert.equal(searchAiGpuDirectory("Qwen","model").length,1);assert.equal(searchAiGpuDirectory("NVIDIA","model").length,0);assert.throws(()=>searchAiGpuDirectory("x".repeat(121)));assert.match(AI_GPU_DIRECTORY_NOTICE,/not a live catalog/)});
