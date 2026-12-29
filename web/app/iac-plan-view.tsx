"use client";
import {useRef,useState,type FormEvent} from "react";
import {ACTIONS,parseIacPlanReport,type IacPlanReport,type PlanAction,type PlanSection} from "../lib/iac-plan-view.mjs";
import {download} from "../lib/api";

const labels:Record<PlanAction,string>={
 create:"Create",update:"Update",read:"Read","no-op":"No change",delete:"Delete",
 "replace-delete-first":"Replace (delete then create)","replace-create-first":"Replace (create then delete)"
};
const flag=(v:boolean|null)=>v===null?"Not reported":v?"True":"False";
const number=(v:number|null)=>v===null?"Not reported":String(v);
function PlanChanges({title,section}:{title:string;section:PlanSection|null}){
 return <section className="panel section"><h2>{title}</h2>
  {section===null?<p className="notice">Not reported in the imported summary. Do not interpret missing information as zero changes.</p>:
   <><p className="muted">{section.entries} reported change entries (not necessarily distinct live resources).</p>
    <div className="grid">{ACTIONS.map(action=><article className="panel stat" key={action}>
      <span className="eyebrow">{labels[action]}</span><strong>{section.action_counts[action]}</strong>
    </article>)}</div>
    <div className="grid section">
      <p><strong>{section.entries_with_delete_in_action}</strong> entries containing delete</p>
      <p><strong>{section.entries_with_create_in_action}</strong> entries containing create</p>
      <p><strong>{section.moved_markers}</strong> moved markers</p>
      <p><strong>{section.import_markers}</strong> import markers</p>
    </div>
    <p className="muted">Replacement entries count once in the action grid. Create/delete-inclusive counts include replacements. A data-resource delete may only reflect state bookkeeping.</p>
    {section.by_mode_type_action.length>0&&<details className="section"><summary>Resource type / mode breakdown ({section.by_mode_type_action.length} groups)</summary>
      <div className="grid section">{section.by_mode_type_action.map(row=><article className="panel" key={row.mode+"/"+row.type_label+"/"+row.action}>
        <h3>{row.type_label==="other_type"?"Other resource type":row.type_label}</h3><p className="muted">{row.mode} · {labels[row.action]}</p><strong>{row.count}</strong>
      </article>)}</div><p className="muted">Fixed public type labels are unverified claims from the plan, not provider identity.</p></details>}
   </>}
 </section>
}
export default function IacPlanView(){
 const input=useRef<HTMLTextAreaElement>(null);
 const [report,setReport]=useState<IacPlanReport|null>(null),[error,setError]=useState("");
 function analyze(event:FormEvent<HTMLFormElement>){
  event.preventDefault();setReport(null);setError("");
  const text=input.current?.value??"";
  if(input.current)input.current.value="";
  try{setReport(parseIacPlanReport(text))}catch{setError("Invalid or unsupported aggregate report. Import only the sanitized OpenLab CLI report, never a raw plan.")}
 }
 function clear(){setReport(null);setError("");if(input.current)input.current.value=""}
 return <>
  <header className="section" style={{marginTop:0}}><span className="eyebrow">Infrastructure review · local planning</span>
   <h1>Review infrastructure changes.</h1><p className="muted">Inspect a previously exported sanitized OpenLab plan summary entirely in this browser session. No plan execution, provider connection, approval, or live costs.</p>
  </header>
  <section className="panel section"><h2>1. Generate a local aggregate report</h2>
   <p className="notice"><strong>Never paste a raw Terraform or OpenTofu plan.</strong> Plan JSON may contain cleartext credentials, identifiers and other sensitive values. Keep the original offline in a private local directory. Only import the sanitized aggregate produced by OpenLab’s local CLI after reviewing the output.</p>
   <pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}><code>python tools/iac_plan_review.py --file /your/private/local-plan.json --confirm-local-plan-only</code></pre>
   <div className="row"><a className="secondary" href="https://github.com/navneetnsnrfuture/OpenLab/blob/main/docs/phase-offline-iac-plan-review.md" target="_blank" rel="noreferrer">Local CLI guide ↗</a>
    <a className="secondary" href="https://opentofu.org/docs/v1.12/internals/json-format/" target="_blank" rel="noreferrer">OpenTofu format ↗</a>
    <a className="secondary" href="https://developer.hashicorp.com/terraform/internals/json-format" target="_blank" rel="noreferrer">Terraform format ↗</a></div>
  </section>
  <form className="panel section" onSubmit={analyze}>
   <h2>2. Inspect the sanitized report</h2><label>OpenLab IaC aggregate JSON<textarea ref={input} maxLength={128*1024} rows={8} autoComplete="off" spellCheck={false} placeholder="Paste only the OpenLab CLI aggregate report"/></label>
   <div className="row"><button className="primary" type="submit">Review aggregate</button><button className="secondary" type="button" onClick={clear}>Clear report</button></div>
   {error&&<p className="notice" role="alert">{error}</p>}
   <p className="muted">Input is processed locally and cleared after review. No server upload or persistence; aggregate counts can still reveal workload information.</p>
  </form>
  {report&&<>
   <section className="panel section" aria-live="polite"><h2>Manual review required</h2>
    <p className="notice">The summary is not evidence of a safe or valid plan. Provenance, provider capabilities, security, costs, checks and side effects have not been evaluated. No changes were executed.</p>
    <div className="grid">
     <article className="panel"><h3>Declared JSON format</h3><strong>{report.declared_format_version}</strong></article>
     <article className="panel"><h3>Reported applyable</h3><strong>{flag(report.reported_flags.applyable)}</strong></article>
     <article className="panel"><h3>Reported complete</h3><strong>{flag(report.reported_flags.complete)}</strong></article>
     <article className="panel"><h3>Reported errored</h3><strong>{flag(report.reported_flags.errored)}</strong></article>
     <article className="panel"><h3>Deferred changes (unreviewed)</h3><strong>{number(report.additional_unreviewed_structure_counts.deferred_changes)}</strong></article>
     <article className="panel"><h3>Action invocations (unreviewed)</h3><strong>{number(report.additional_unreviewed_structure_counts.action_invocations)}</strong></article>
    </div><p className="muted">Reported flags are not independently verified, nor approval to apply.</p>
    <button type="button" className="secondary" onClick={()=>download("openlab-iac-aggregate.json",JSON.stringify(report,null,2))}>Download normalized summary</button>
   </section>
   <PlanChanges title="Proposed resource changes" section={report.planned_resource_changes}/>
   <PlanChanges title="Reported resource drift (separate)" section={report.reported_resource_drift}/>
  </>}
 </>
}
