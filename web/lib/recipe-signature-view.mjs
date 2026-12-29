/** Verify exact offline declarative manifest bytes, not arbitrary recipes, publisher identity or trust. */
import {parseValidatedJson} from "./devtools-json.mjs";
const MAX_MANIFEST=16384;
const OPS=new Set([
 "billing-import-review","billing-intelligence-review","cost-estimate","rate-comparison",
 "architecture-review","resource-usage-review","schema-metadata-review","migration-readiness-review",
 "sql-static-review","dependency-inventory-review","report-export-plan","budget-review"
]);
const LICENSES=new Set(["Apache-2.0","MIT","CC0-1.0","CC-BY-4.0"]);
const SPKI_PREFIX=[0x30,0x2a,0x30,0x05,0x06,0x03,0x2b,0x65,0x70,0x03,0x21,0x00];
const badManifest=()=>{throw Error("Invalid closed v1 manifest or noncanonical JSON bytes.")};
const badKey=()=>{throw Error("Canonical Ed25519 SPKI PEM public key required. Do not provide private keys.")};
function copy(bytes,min,max,error){
 if(!(bytes instanceof Uint8Array)||bytes.byteLength<min||bytes.byteLength>max)error();
 return new Uint8Array(bytes);
}
function ascii(bytes,error){
 if(bytes.some(n=>n>127))error();
 return String.fromCharCode(...bytes);
}
function hex(bytes){return [...new Uint8Array(bytes)].map(n=>n.toString(16).padStart(2,"0")).join("");}
function shape(obj,keys){
 return obj!==null&&typeof obj==="object"&&!Array.isArray(obj)&&Object.keys(obj).length===keys.length&&keys.every(k=>Object.hasOwn(obj,k));
}
function canonicalManifest(bytes){
 const text=ascii(bytes,badManifest);
 let parsed;
 try{parsed=parseValidatedJson(text,MAX_MANIFEST);}catch{badManifest();}
 if(!shape(parsed,["schema_version","recipe_id","recipe_version","license","operations"])
    ||parsed.schema_version!==1||typeof parsed.recipe_id!=="string"||!(/^[a-z][a-z0-9-]{0,62}$(?![\s\S])/).test(parsed.recipe_id)
    ||typeof parsed.recipe_version!=="string"||!(/^(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})$(?![\s\S])/).test(parsed.recipe_version)
    ||!LICENSES.has(parsed.license)||!Array.isArray(parsed.operations)||parsed.operations.length<1
    ||parsed.operations.length>OPS.size||parsed.operations.some(op=>!OPS.has(op))
    ||new Set(parsed.operations).size!==parsed.operations.length)badManifest();
 // Exact canonical ASCII v1 property order, whitespace and string encodings.
 const canonical=JSON.stringify({
   license:parsed.license,operations:parsed.operations,recipe_id:parsed.recipe_id,
   recipe_version:parsed.recipe_version,schema_version:parsed.schema_version
 });
 if(canonical!==text)badManifest();
}
function publicDer(pemBytes){
 const text=ascii(pemBytes,badKey);
 const match=/^-----BEGIN PUBLIC KEY-----\n([A-Za-z0-9+/=]{60})\n-----END PUBLIC KEY-----\n$/.exec(text);
 if(!match||match[0]!==text)badKey();
 let binary;
 try{binary=atob(match[1]);}catch{badKey();}
 if(btoa(binary)!==match[1])badKey();
 const der=Uint8Array.from(binary,c=>c.charCodeAt(0));
 if(der.length!==44||!SPKI_PREFIX.every((b,i)=>der[i]===b))badKey();
 return der;
}
export async function verifyRecipeSignature(manifestBytes,signatureBytes,pemBytes,trustedFingerprint){
 if(typeof trustedFingerprint!=="string"||!(/^[0-9a-f]{64}$/).test(trustedFingerprint)||trustedFingerprint.length!==64)
   throw Error("Independently confirmed lowercase SHA256 public key fingerprint required.");
 const manifest=copy(manifestBytes,1,MAX_MANIFEST,badManifest);
 const signature=copy(signatureBytes,64,64,()=>{throw Error("Detached signature must be exactly 64 raw bytes.")});
 const pem=copy(pemBytes,100,256,badKey);
 // Validate the closed profile before any crypto; these bounded bytes are copied.
 canonicalManifest(manifest);
 const der=publicDer(pem);
 const subtle=globalThis.crypto?.subtle;
 if(!subtle)throw Error("Secure-context WebCrypto Ed25519 verification is unavailable. Use the local CLI.");
 let fingerprint,key,valid,digest;
 try{
   fingerprint=hex(await subtle.digest("SHA-256",der));
 }catch{throw Error("WebCrypto SHA256 is unavailable. Use the local CLI.");}
 if(fingerprint!==trustedFingerprint)throw Error("Public key fingerprint does not match the independently confirmed trust value.");
 try{
   key=await subtle.importKey("spki",der,{name:"Ed25519"},false,["verify"]);
   if(key.type!=="public"||key.algorithm.name!=="Ed25519"||key.usages.length!==1||key.usages[0]!=="verify")badKey();
   valid=await subtle.verify({name:"Ed25519"},key,signature,manifest);
   digest=hex(await subtle.digest("SHA-256",manifest));
 }catch{
   throw Error("Ed25519 verification unavailable or invalid public key. Use a supported secure-context browser or local CLI.");
 }
 if(!valid)throw Error("Ed25519 signature verification failed.");
 return {
  manifest_schema_version:1,manifest_sha256:digest,public_key_spki_sha256:fingerprint,
  signature_status:"valid_for_operator_selected_public_key",
  schema_status:"valid_closed_planning_manifest_v1",publisher_security:"not_verified",execution_status:"not_executed"
 };
}
