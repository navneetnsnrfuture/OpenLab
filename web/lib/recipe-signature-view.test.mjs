import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {join} from "node:path";
import {verifyRecipeSignature} from "./recipe-signature-view.mjs";
import {webcrypto} from "node:crypto";
const encoder=new TextEncoder(),subtle=webcrypto.subtle;
const hex=bytes=>Buffer.from(bytes).toString("hex");
const payload={license:"Apache-2.0",operations:["cost-estimate","billing-import-review"],
 recipe_id:"synthetic-planning",recipe_version:"1.0.0",schema_version:1};
function canonical(obj){return encoder.encode(JSON.stringify(Object.fromEntries(Object.entries(obj).sort(([a],[b])=>a.localeCompare(b,"en")))));}
async function fixture(){
 const pair=await subtle.generateKey({name:"Ed25519"},true,["sign","verify"]);
 const der=await subtle.exportKey("spki",pair.publicKey);
 const pem=encoder.encode("-----BEGIN PUBLIC KEY-----\n"+Buffer.from(der).toString("base64")+"\n-----END PUBLIC KEY-----\n");
 const fp=hex(await subtle.digest("SHA-256",der));
 const manifest=canonical(payload);
 const sign=async bytes=>new Uint8Array(await subtle.sign("Ed25519",pair.privateKey,bytes));
 return {manifest,pem,fp,signature:await sign(manifest),sign,pair};
}
test("real WebCrypto generated synthetic signature and exact fingerprints",async()=>{
 const f=await fixture(),r=await verifyRecipeSignature(f.manifest,f.signature,f.pem,f.fp);
 assert.equal(r.manifest_sha256,hex(await subtle.digest("SHA-256",f.manifest)));
 assert.equal(r.public_key_spki_sha256,f.fp);
 assert.equal(r.signature_status,"valid_for_operator_selected_public_key");
 assert.equal(r.publisher_security,"not_verified");assert.equal(r.execution_status,"not_executed");
 assert.ok(!JSON.stringify(r).includes("synthetic-planning"));
});
test("wrong key fingerprint, wrong signer, byte and signature tampering",async()=>{
 const f=await fixture(),other=await fixture();
 await assert.rejects(verifyRecipeSignature(f.manifest,f.signature,other.pem,f.fp),/fingerprint does not match/);
 await assert.rejects(verifyRecipeSignature(f.manifest,f.signature,other.pem,other.fp),/signature verification failed/);
 const modified=canonical({...payload,recipe_version:"1.0.1"});
 await assert.rejects(verifyRecipeSignature(modified,f.signature,f.pem,f.fp),/signature verification failed/);
 const s=f.signature.slice();s[0]^=1;
 await assert.rejects(verifyRecipeSignature(f.manifest,s,f.pem,f.fp),/signature verification failed/);
});
test("validly signed noncanonical, unsupported schema and duplicate manifest rejected",async()=>{
 const f=await fixture();
 const bytes=[
  canonical({...payload,schema_version:2}),canonical({...payload,schema_version:true}),
  canonical({...payload,operations:["execute"]}),canonical({...payload,operations:["cost-estimate","cost-estimate"]}),
  canonical({...payload,operations:[{id:"cost-estimate"}]}),
  canonical({...payload,recipe_id:"synthetic\n"}),canonical({...payload,recipe_version:"1.0.0\n"}),
  canonical({...payload,recipe_id:"../test"}),canonical({...payload,recipe_version:"01.0.0"}),
  canonical({...payload,commands:["canary-secret"]}),canonical({...payload,license:[]}),
  encoder.encode(new TextDecoder().decode(f.manifest)+"\n"),
  encoder.encode(new TextDecoder().decode(f.manifest).replace('"schema_version":1','"schema_version":1,"\\u0073chema_version":1')),
  encoder.encode(new TextDecoder().decode(f.manifest).replace('"schema_version":1','"schema_version":1.0')),
  encoder.encode(JSON.stringify(payload,null,2)),
  Uint8Array.from([239,187,191,...f.manifest]),
 ];
 for(const raw of bytes){
  await assert.rejects(verifyRecipeSignature(raw,await f.sign(raw),f.pem,f.fp),err=>/noncanonical JSON/.test(err.message)&&!err.message.includes("canary-secret"));
 }
});
test("PEM/DER framing, private key, fingerprint and size constraints",async()=>{
 const f=await fixture();
 const privateDer=await subtle.exportKey("pkcs8",f.pair.privateKey);
 const privatePem=encoder.encode("-----BEGIN PRIVATE KEY-----\n"+Buffer.from(privateDer).toString("base64")+"\n-----END PRIVATE KEY-----\n");
 for(const pem of [privatePem,encoder.encode(new TextDecoder().decode(f.pem).replace(/\n/g,"\r\n")),
                   encoder.encode(new TextDecoder().decode(f.pem)+"\n"),new Uint8Array(257)]){
  await assert.rejects(verifyRecipeSignature(f.manifest,f.signature,pem,f.fp),/public key required/);
 }
 const der=Buffer.from(new TextDecoder().decode(f.pem).split("\n")[1],"base64");der[5]^=1;
 const badDer=encoder.encode("-----BEGIN PUBLIC KEY-----\n"+der.toString("base64")+"\n-----END PUBLIC KEY-----\n");
 await assert.rejects(verifyRecipeSignature(f.manifest,f.signature,badDer,f.fp),/public key required/);
 for(const signature of [new Uint8Array(63),new Uint8Array(65)])
  await assert.rejects(verifyRecipeSignature(f.manifest,signature,f.pem,f.fp),/64 raw bytes/);
 await assert.rejects(verifyRecipeSignature(new Uint8Array(16385),f.signature,f.pem,f.fp),/noncanonical JSON/);
 await assert.rejects(verifyRecipeSignature(f.manifest,f.signature,f.pem,f.fp.toUpperCase()),/fingerprint required/);
});
test("actual Python CLI fixture verifies identically in WebCrypto",
 {skip:!process.env.OPENLAB_SIGNED_RECIPE_FIXTURE},async()=>{
 const p=process.env.OPENLAB_SIGNED_RECIPE_FIXTURE,read=name=>readFileSync(join(p,name));
 const expected=JSON.parse(read("verified.json").toString("utf8"));
 const r=await verifyRecipeSignature(read("manifest.json"),read("signature.bin"),read("public.pem"),expected.public_key_spki_sha256);
 assert.deepEqual(r,expected);
});
