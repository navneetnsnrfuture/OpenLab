"use client";
import {useRef,useState,type FormEvent} from "react";
import {verifyRecipeSignature,type RecipeSignatureResult} from "../lib/recipe-signature-view.mjs";
import {download} from "../lib/api";

async function readFile(file:File|null,min:number,max:number,message:string){
 if(!file||file.size<min||file.size>max)throw Error(message);
 const bytes=new Uint8Array(await file.arrayBuffer());
 if(bytes.length!==file.size||bytes.length<min||bytes.length>max)throw Error(message);
 return bytes;
}
export default function RecipeSignatureView(){
 const form=useRef<HTMLFormElement>(null),manifest=useRef<HTMLInputElement>(null),
  signature=useRef<HTMLInputElement>(null),key=useRef<HTMLInputElement>(null),fingerprint=useRef<HTMLInputElement>(null);
 const [busy,setBusy]=useState(false),[result,setResult]=useState<RecipeSignatureResult|null>(null),[error,setError]=useState("");
 const inProgress=useRef(false);
 async function verify(e:FormEvent<HTMLFormElement>){
  e.preventDefault();if(inProgress.current)return;inProgress.current=true;
  setBusy(true);setResult(null);setError("");
  // Capture only local file references, then reset controls. No filename or file data is exported.
  const mf=manifest.current?.files?.[0]??null,sf=signature.current?.files?.[0]??null,
   kf=key.current?.files?.[0]??null,expected=fingerprint.current?.value??"";
  form.current?.reset();
  try{
   const m=await readFile(mf,1,16384,"Choose the exact canonical manifest (up to 16 KiB).");
   const s=await readFile(sf,64,64,"Choose the detached raw 64-byte signature file.");
   const k=await readFile(kf,100,256,"Choose the canonical Ed25519 SPKI public PEM (not a private key).");
   setResult(await verifyRecipeSignature(m,s,k,expected));
  }catch(e){
   // Only verifier-defined messages are surfaced; file-read errors can include implementation details.
   const allowed=["Choose the exact canonical manifest (up to 16 KiB).","Choose the detached raw 64-byte signature file.",
    "Choose the canonical Ed25519 SPKI public PEM (not a private key).",
    "Invalid closed v1 manifest or noncanonical JSON bytes.","Canonical Ed25519 SPKI PEM public key required. Do not provide private keys.",
    "Independently confirmed lowercase SHA256 public key fingerprint required.","Detached signature must be exactly 64 raw bytes.",
    "Secure-context WebCrypto Ed25519 verification is unavailable. Use the local CLI.","WebCrypto SHA256 is unavailable. Use the local CLI.",
    "Public key fingerprint does not match the independently confirmed trust value.",
    "Ed25519 verification unavailable or invalid public key. Use a supported secure-context browser or local CLI.",
    "Ed25519 signature verification failed."];
   setError(e instanceof Error&&allowed.includes(e.message)?e.message:"Verification failed safely. Check the local file inputs.");
  }finally{inProgress.current=false;setBusy(false)}
 }
 function clear(){if(inProgress.current)return;form.current?.reset();setResult(null);setError("")}
 return <>
  <header className="section" style={{marginTop:0}}><span className="eyebrow">Recipe security · local verification</span>
   <h1>Verify a signed planning manifest.</h1><p className="muted">Check exact bytes with browser Ed25519 WebCrypto against an independently confirmed publisher public-key fingerprint. This does not establish publisher identity or security.</p>
  </header>
  <section className="panel section"><h2>Trust before verification</h2><p className="notice"><strong>Never select a private key.</strong> Obtain the public key fingerprint over a separate authenticated trusted channel. A fingerprint supplied with the same manifest cannot by itself establish trust. This verifies only the strict OpenLab closed v1 manifest, not arbitrary Recipe Desk text, an attached bundle, code, or a published recipe.</p>
   <div className="row"><a className="secondary" href="https://github.com/navneetnsnrfuture/OpenLab/blob/main/docs/phase-offline-recipe-signature.md" rel="noreferrer" target="_blank">Local verifier and manifest guide ↗</a>
    <a className="secondary" href="https://www.rfc-editor.org/rfc/rfc8032" rel="noreferrer" target="_blank">Ed25519 reference ↗</a></div>
  </section>
  <form ref={form} className="panel section" onSubmit={verify}><h2>Choose three public verification files</h2>
   <label>Canonical manifest JSON<input type="file" ref={manifest} required disabled={busy} accept=".json,application/json"/></label>
   <label>Detached raw signature (64 bytes)<input type="file" ref={signature} required disabled={busy} accept=".bin,.sig,application/octet-stream"/></label>
   <label>Ed25519 public key SPKI PEM<input type="file" ref={key} required disabled={busy} accept=".pem,application/x-pem-file"/></label>
   <label>Independently confirmed SHA256 fingerprint<input ref={fingerprint} type="text" required disabled={busy} maxLength={64} pattern="[0-9a-f]{64}" autoComplete="off" autoCapitalize="none" spellCheck={false} placeholder="64 lowercase hexadecimal characters"/></label>
   <p className="muted">Selected files are read locally, not uploaded or retained. Verification requires a secure-context browser with Ed25519 WebCrypto. No signing or execution.</p>
   <div className="row"><button className="primary" type="submit" disabled={busy}>{busy?"Verifying…":"Verify signature"}</button><button className="secondary" type="button" disabled={busy} onClick={clear}>Clear verification</button></div>
   {error&&<p className="notice" role="alert">{error}</p>}
  </form>
  {result&&<section className="panel section" aria-live="polite"><h2>Signature valid for selected public key</h2>
   <p className="notice">The signature matches the exact manifest bytes and independently supplied fingerprint. Publisher identity/security, revocation, ownership and safety are not verified. Nothing executed or signed.</p>
   <div className="grid"><article className="panel"><h3>Manifest SHA256</h3><code style={{overflowWrap:"anywhere"}}>{result.manifest_sha256}</code></article>
    <article className="panel"><h3>Public key SPKI SHA256</h3><code style={{overflowWrap:"anywhere"}}>{result.public_key_spki_sha256}</code></article></div>
   <p className="muted">Closed planning manifest schema v1 validated. No publisher or marketplace approval.</p>
   <button type="button" className="secondary" onClick={()=>download("openlab-recipe-verification.json",JSON.stringify(result,null,2))}>Download verification summary</button>
  </section>}
 </>
}
