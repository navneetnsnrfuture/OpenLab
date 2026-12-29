"use client";
import {useRef,useState,type FormEvent} from "react";
import {parseDiagnosticReport,type DiagnosticReport} from "../lib/diagnostic-report-view.mjs";
import {download} from "../lib/api";
const value=(x:string|number|boolean|null)=>x===null?"Unknown / not reported":typeof x==="boolean"?x?"Yes":"No":String(x);
function DetailGrid({rows}:{rows:[string,string|number|boolean|null][]}){
 return <div className="grid">{rows.map(([label,val])=><article className="panel" key={label}><h3>{label}</h3><p style={{overflowWrap:"anywhere"}}><strong>{value(val)}</strong></p></article>)}</div>
}
function ReportDetails({report:r}:{report:DiagnosticReport}){
 if(r.kind==="offline_public_certificate_metadata")return <><h2>Public certificate metadata</h2>
  <p className="notice">Reported certificate interval, key details and exact SAN-match flag are not trust, endpoint validity, hostname verification, or proof of deployment. No live check was performed.</p>
  <DetailGrid rows={[
   ["Declared interval",r.declared_interval_state==="within_declared_interval"?"Within declared interval":r.declared_interval_state==="expired"?"Expired at reported check time":"Not yet valid at reported check time"],
   ["Checked at UTC",r.checked_at_utc],["Not before UTC",r.not_before_utc],["Not after UTC",r.not_after_utc],
   ["Reported seconds until not after",r.remaining_seconds_to_not_after],["Key algorithm",r.public_key_algorithm],
   ["Public key bits",r.public_key_bits],["Signature algorithm OID",r.signature_algorithm_oid],
   ["Declared CA flag",r.ca_flag_declared],["DNS SAN entries",r.san_dns_count],["IP SAN entries",r.san_ip_count],
   ["Wildcard DNS entries",r.wildcard_dns_entries],["Exact SAN match for supplied identity",r.exact_san_match_for_supplied_identity],
   ["Certificate DER SHA256",r.sha256_der_fingerprint],["Input bytes SHA256",r.sha256_input_bytes]
  ]}/></>;
 if(r.kind==="local_loopback_http_smoke")return <><h2>Local HTTP smoke sample</h2>
   <p className="notice">One reported loopback sample to response headers. No uptime, availability, security-policy, or performance guarantee. No response body or header values.</p>
   <DetailGrid rows={[["Method",r.method],["Observed status",r.observed_status],["Elapsed to headers (ms)",r.elapsed_to_headers_ms],
    ["Redirect not followed",r.redirect_not_followed],["Response body read",r.response_body_read],["Credentials sent",r.credentials_sent]]}/>
   <h3 className="section">Reported header presence (not correctness)</h3>
   <DetailGrid rows={Object.entries(r.header_presence)}/></>;
 return <><h2>Local hardware capacity snapshot</h2>
  <p className="notice">Reported OS capacity only, not usable memory, benchmarking, or AI-model fit. Container limits can differ. Unknown hardware values stay unknown.</p>
  <DetailGrid rows={[["OS family",r.os_family],["Architecture",r.architecture],["Logical CPU count",r.logical_cpu_count],
   ["Physical memory bytes",r.physical_memory_bytes],["GPU model",r.gpu_model],["GPU VRAM bytes",r.gpu_vram_bytes],
   ["Current filesystem total bytes",r.disk_capacity_bytes],["Measured average watts",r.measured_average_watts]]}/></>;
}
export default function DiagnosticReportView(){
 const input=useRef<HTMLTextAreaElement>(null);
 const [report,setReport]=useState<DiagnosticReport|null>(null),[error,setError]=useState("");
 function analyze(e:FormEvent<HTMLFormElement>){
  e.preventDefault();const text=input.current?.value??"";if(input.current)input.current.value="";
  setReport(null);setError("");
  try{setReport(parseDiagnosticReport(text))}catch{setError("Only exact sanitized OpenLab diagnostic CLI reports are accepted. No raw certificate, header/body, hostname, log or system dump.")}
 }
 function clear(){if(input.current)input.current.value="";setReport(null);setError("")}
 return <><header className="section" style={{marginTop:0}}><span className="eyebrow">Local diagnostics · reported data</span>
  <h1>Review diagnostic reports.</h1><p className="muted">Import a local sanitized CLI report. This browser-side viewer does not connect to an endpoint, inspect a device, scan, benchmark, or make trust decisions.</p></header>
  <section className="panel section"><h2>1. Generate a local report</h2>
   <p className="notice">Review the CLI output locally before importing. Never paste raw certificates, private keys, identities, URLs, credentials, response bodies/headers, or detailed system dumps. Even aggregate metadata and fingerprints may reveal operational information.</p>
   <div className="grid">
    <article className="panel"><h3>Public certificate metadata</h3><p className="muted">Trusted public PEM only, offline. No chain or hostname validation.</p><a href="https://github.com/navneetnsnrfuture/OpenLab/blob/main/tools/inspect_certificate.py" target="_blank" rel="noreferrer">CLI source / usage ↗</a></article>
    <article className="panel"><h3>Local HTTP smoke</h3><p className="muted">Optional authorized local loopback only, no remote targets; default HEAD.</p><a href="https://github.com/navneetnsnrfuture/OpenLab/blob/main/tools/local_http_smoke.py" target="_blank" rel="noreferrer">CLI source / usage ↗</a></article>
    <article className="panel"><h3>Local hardware capacity</h3><p className="muted">Optional generic CPU/RAM report; opt-in current filesystem capacity; no hardware identifiers.</p><a href="https://github.com/navneetnsnrfuture/OpenLab/blob/main/tools/system_profile.py" target="_blank" rel="noreferrer">CLI source / usage ↗</a></article>
   </div><p className="muted"><a href="https://github.com/navneetnsnrfuture/OpenLab#readme" target="_blank" rel="noreferrer">Local workspace documentation ↗</a></p>
  </section>
  <form className="panel section" onSubmit={analyze}><h2>2. Inspect sanitized report</h2>
   <label>OpenLab diagnostic JSON<textarea ref={input} maxLength={64*1024} rows={8} autoComplete="off" spellCheck={false} placeholder="Paste a sanitized diagnostic CLI JSON report only"/></label>
   <div className="row"><button type="submit" className="primary">Review diagnostic</button><button type="button" className="secondary" onClick={clear}>Clear report</button></div>
   {error&&<p className="notice" role="alert">{error}</p>}
   <p className="muted">Input clears on submit. Processing is local and session-only; no file upload, network request or persistence.</p>
  </form>
  {report&&<section className="panel section" aria-live="polite"><ReportDetails report={report}/>
   <h3 className="section">Limitations</h3><ul>{report.limitations.map(line=><li key={line}>{line}</li>)}</ul>
   <button className="secondary" type="button" onClick={()=>download("openlab-diagnostic-report.json",JSON.stringify(report,null,2))}>Download normalized report</button>
  </section>}
 </>
}
