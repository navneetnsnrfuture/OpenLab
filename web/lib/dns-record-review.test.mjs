import {test} from "node:test";
import assert from "node:assert/strict";
import {reviewDnsRecords} from "./dns-record-review.mjs";
const row=(type,value,owner="test.example.invalid.",ttl=300)=>({owner,type,ttl,value});
const review=x=>reviewDnsRecords(JSON.stringify(x));
const codes=r=>r.review_prompts.map(p=>p.code);
test("seven supported types, absolute names, wildcard and service owner syntax",()=>{
 const r=review([
  row("A","192.0.2.10"),row("AAAA","2001:db8::1"),row("CNAME","target.example.invalid.","alias.example.invalid."),
  row("MX",{preference:10,exchange:"mail.example.invalid."}),
  row("NS","ns.example.invalid."),row("TXT","sanitized-value","_dmarc.example.invalid."),
  row("CAA",{flags:128,tag:"ISSUE",value:"example.invalid."},"*.example.invalid.")
 ]);
 assert.equal(r.record_count,7);assert.equal(r.supported_syntax_count,7);
 assert.equal(r.invalid_count,0);assert.equal(r.review_prompts.length,0);
 assert.equal(r.status,"manual_review_required");assert.equal(r.changes,"not_executed");
 assert.ok(!JSON.stringify(r).includes("example.invalid"));
});
test("normalized duplicate names and IPv6, CNAME conflicts / TTL, direct self target",()=>{
 const r=review([
  row("AAAA","2001:DB8::1","Test.Example.Invalid."),row("AAAA","2001:0db8:0:0:0:0:0:1"),
  row("A","192.0.2.10"),row("A","192.0.2.11","test.example.invalid.",301),
  row("CNAME","TEST.EXAMPLE.INVALID."),row("CNAME","alias.example.invalid."),
  row("TXT","not-echo"),
 ]);
 assert.ok(r.review_prompts.some(p=>p.code==="duplicate_record"&&p.rows.join(",")==="1,2"));
 assert.ok(r.review_prompts.some(p=>p.code==="rrset_ttl_mismatch"&&p.rows.join(",")==="3,4"));
 assert.ok(codes(r).includes("cname_coexistence"));assert.ok(codes(r).includes("cname_multiple_targets"));
 assert.ok(codes(r).includes("cname_self_target"));
 assert.ok(!JSON.stringify(r).includes("not-echo"));
});
test("IPv6 embedded IPv4 canonical equivalent and no zone identifiers",()=>{
 const r=review([row("AAAA","::ffff:192.0.2.1"),row("AAAA","0:0:0:0:0:ffff:c000:0201"),
  row("AAAA","::"),row("AAAA","fe80::1%eth0"),row("AAAA","1::2::3"),
  row("AAAA","1:2:3:4:5:6:7:8::"),row("AAAA","1:2:3:4:5:6:7"),row("AAAA",":::"),
  row("AAAA","::ffff:999.0.2.1")]);
 assert.equal(r.supported_syntax_count,3);assert.equal(r.invalid_count,6);
 assert.ok(codes(r).includes("duplicate_record"));
});
test("null MX and reserved CAA flags prompt; TTL boundaries and unsupported types",()=>{
 const r=review([row("MX",{preference:0,exchange:"."}),row("MX",{preference:10,exchange:"mail.example.invalid."}),
  row("MX",{preference:1,exchange:"."}),row("CAA",{flags:1,tag:"issue",value:"ca.example.invalid."}),
  row("A","192.0.2.1","example.invalid.",0),row("A","192.0.2.2","example.invalid.",2147483647),
  row("A","192.0.2.3","example.invalid.",2147483648),row("A","192.0.2.4","example.invalid.",-1),row("SRV",{private:"secret-canary"})]);
 assert.equal(r.supported_syntax_count,5);assert.equal(r.invalid_count,3);assert.equal(r.unsupported_count,1);
 assert.ok(codes(r).includes("null_mx_coexistence"));assert.ok(codes(r).includes("caa_reserved_flags"));
 assert.ok(!JSON.stringify(r).includes("secret-canary"));assert.ok(!JSON.stringify(r).includes("SRV"));
});
test("bounded invalid syntax, values and shape; no sensitive input returned",()=>{
 const r=review([
  row("A","01.2.3.4"),row("A","256.1.1.1"),row("CNAME","relative"),
  row("NS","_bad.example.invalid."),row("TXT","a".repeat(256)),row("TXT","line\nbreak"),
  row("CAA",{flags:256,tag:"issue",value:"x"}),row("CAA",{flags:0,tag:"bad tag",value:"x"}),
  row("MX",{preference:65536,exchange:"mail.example.invalid."}),row("A","192.0.2.1","owner"),
  row("A","192.0.2.1","a".repeat(64)+".invalid."),row("A","192.0.2.1","example..invalid."),
  row("A","192.0.2.1","@"),row("A","192.0.2.1","-bad.example.invalid."),
  row("A","192.0.2.1","bad\n.example.invalid."),{...row("TXT","private-canary"),secret:"private-canary"},
  null
 ]);
 assert.equal(r.invalid_count,17);assert.equal(r.supported_syntax_count,0);
 assert.ok(!JSON.stringify(r).includes("private-canary"));
});
test("duplicate decoded JSON keys, malformed numeric lexemes, size and row cap",()=>{
 const raw=JSON.stringify([row("A","192.0.2.1")]);
 for(const v of [
  raw.replace('"ttl":300','"ttl":300,"\\u0074tl":300'),
  raw.replace('"ttl":300','"ttl":300.00000000000000000001'),
  raw.replace('"ttl":300','"ttl":3e2'),raw.replace('"ttl":300','"ttl":-0'),
  raw.replace('"ttl":300','"ttl":9007199254740993'),
  "[]","{}",raw+"x"," ".repeat(128*1024)+raw,JSON.stringify(Array(201).fill(row("A","192.0.2.1")))
 ])assert.throws(()=>reviewDnsRecords(v));
});
