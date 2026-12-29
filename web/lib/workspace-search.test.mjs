import test from "node:test";import assert from "node:assert/strict";
// Pure TypeScript module import via Node 22 type stripping would require JSON import attributes and extension resolution;
// browser E2E covers actual bundled global search. Unit coverage uses stable data directly.
import {readFileSync} from "node:fs";
test("expanded curriculum contains target providers and database profile names",()=>{const learning=JSON.parse(readFileSync(new URL("./cloud-learning.json",import.meta.url),"utf8"));for(const n of ["IBM Cloud","Akamai Cloud / Linode","Netlify","Fly.io","AWS","Supabase"])assert(learning.some(x=>x.name===n));});
