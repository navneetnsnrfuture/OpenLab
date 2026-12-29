"use client";
import {useRef,useState,type FormEvent} from "react";
import {reviewDnsRecords,type DnsScreening,type DnsPromptCode} from "../lib/dns-record-review.mjs";
import {download} from "../lib/api";
const issueCopy:Record<DnsPromptCode,string>={
 invalid_shape:"Record must contain exactly owner, type, ttl and value.",
 unsupported_type:"Record type is outside this supported subset. Review it separately.",
 invalid_owner:"Owner is not in the supported absolute ASCII name format.",
 invalid_ttl:"TTL must be an integer in the supported 0–2,147,483,647 second range.",
 invalid_value:"Record value is outside the supported syntax for that type.",
 duplicate_record:"Duplicate normalized record data and TTL. Review whether redundant.",
 rrset_ttl_mismatch:"Records with the same owner and type have differing TTLs.",
 cname_multiple_targets:"CNAME records at the same owner have different targets.",
 cname_coexistence:"CNAME shares an owner with other supported record types. Confirm the actual RRset.",
 cname_self_target:"CNAME directly targets its own owner in the submitted records.",
 null_mx_coexistence:"Null MX (no mail service) coexists with other MX records.",
 caa_reserved_flags:"CAA flags include bits outside the usual known 0 or 128 values. Review meaning."
};
const example='[\n  {"owner":"www.example.invalid.","type":"A","ttl":300,"value":"192.0.2.10"},\n  {"owner":"example.invalid.","type":"MX","ttl":300,"value":{"preference":10,"exchange":"mail.example.invalid."}}\n]';
export default function DnsRecordReview(){
 const input=useRef<HTMLTextAreaElement>(null);
 const [report,setReport]=useState<DnsScreening|null>(null),[error,setError]=useState("");
 function analyze(e:FormEvent<HTMLFormElement>){
  e.preventDefault();const text=input.current?.value??"";if(input.current)input.current.value="";
  setReport(null);setError("");
  try{setReport(reviewDnsRecords(text))}catch{setError("Use a valid sanitized normalized JSON array with 1–200 records. Raw zone files and duplicate JSON keys are refused.")}
 }
 function clear(){if(input.current)input.current.value="";setReport(null);setError("")}
 return <><header className="section" style={{marginTop:0}}><span className="eyebrow">DNS toolkit · offline syntax screening</span>
  <h1>Review DNS records before changes.</h1><p className="muted">Review an explicitly supplied sanitized subset of record declarations. Nothing is resolved, tested against authoritative DNS, checked for propagation or changed.</p></header>
  <section className="panel section"><h2>Supported input format</h2>
   <p className="notice">Use a sanitized normalized IN-class JSON array, not a zone file or live provider export containing secrets. Replace private names, addresses and TXT values before pasting. Row references in the summary correspond to your submitted order.</p>
   <pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}><code>{example}</code></pre>
   <ul><li>Exactly owner, type, ttl and value per record. Owner and hostname targets use absolute ASCII names with a final dot. Relative names, @, root owner and raw escapes are unsupported.</li>
    <li>A: dotted IPv4. AAAA: IPv6 literal, no zone IDs. CNAME / NS: absolute hostname. TXT: one printable ASCII string, up to 255 bytes.</li>
    <li>MX: value object with integer preference and absolute exchange; null MX only preference 0, exchange <code>.</code>. CAA: value object with integer flags, alphanumeric tag (up to 15), printable ASCII value (up to 255).</li>
    <li>Uppercase record types only; unsupported types marked unknown. TTL integer 0–2,147,483,647. Subset up to 200 records, not a full DNS zone validator.</li></ul>
   <div className="row"><a href="https://www.rfc-editor.org/rfc/rfc1035.html" target="_blank" rel="noreferrer">DNS record formats ↗</a>
    <a href="https://www.rfc-editor.org/rfc/rfc2181.html" target="_blank" rel="noreferrer">RRset and TTL rules ↗</a>
    <a href="https://www.rfc-editor.org/rfc/rfc3596.html" target="_blank" rel="noreferrer">AAAA ↗</a>
    <a href="https://www.rfc-editor.org/rfc/rfc8659.html" target="_blank" rel="noreferrer">CAA ↗</a>
    <a href="https://www.rfc-editor.org/rfc/rfc7505.html" target="_blank" rel="noreferrer">Null MX ↗</a></div>
  </section>
  <form className="panel section" onSubmit={analyze}><h2>Inspect sanitized record declarations</h2>
   <label>Normalized DNS record JSON<textarea ref={input} maxLength={128*1024} rows={8} autoComplete="off" spellCheck={false} placeholder="Paste sanitized normalized record array only"/></label>
   <div className="row"><button className="primary" type="submit">Review records</button><button className="secondary" type="button" onClick={clear}>Clear report</button></div>
   {error&&<p className="notice" role="alert">{error}</p>}
   <p className="muted">Input is processed locally and cleared on submit. Only row numbers, fixed type labels, counts and review prompts are kept in the session summary.</p>
  </form>
  {report&&<section className="panel section" aria-live="polite"><h2>Manual DNS review required</h2>
   <p className="notice">Supported syntax is not evidence of DNS correctness. No DNS lookup, authoritative/zone/delegation check, mail deliverability, DNSSEC, propagation, CAA policy enforcement, SSL validation or provider changes.</p>
   <div className="grid">{[["Submitted records",report.record_count],["Supported syntax",report.supported_syntax_count],["Invalid records",report.invalid_count],["Unsupported types",report.unsupported_count]].map(([label,count])=><article className="panel stat" key={label}><span className="eyebrow">{label}</span><strong>{count}</strong></article>)}</div>
   <h3 className="section">Supported type counts (syntax only)</h3><div className="grid">{Object.entries(report.supported_type_counts).map(([type,count])=><article className="panel" key={type}><h3>{type}</h3><strong>{count}</strong></article>)}</div>
   <h3 className="section">Review prompts ({report.review_prompts.length})</h3>
   {report.review_prompts.length===0?<p className="muted">No prompts in this limited submitted subset. Manual review is still required.</p>:
    <div className="grid">{report.review_prompts.map((p,i)=><article className="panel" key={p.code+"/"+i}><strong>Rows {p.rows.join(", ")}</strong><p>{issueCopy[p.code]}</p></article>)}</div>}
   <details className="section"><summary>Row syntax status ({report.rows.length})</summary><div className="grid">{report.rows.map(row=><article className="panel" key={row.row}><strong>Row {row.row}</strong><p>{row.type_label} · {row.status==="supported_syntax"?"Supported syntax":row.status==="unsupported"?"Unsupported":"Invalid"}</p></article>)}</div></details>
   <button className="secondary" type="button" onClick={()=>download("openlab-dns-review.json",JSON.stringify(report,null,2))}>Download redacted summary</button>
  </section>}
 </>
}
