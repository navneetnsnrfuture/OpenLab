/** Browser-local viewer for exact sanitized OpenLab CLI aggregate reports, never raw IaC plans. */
import {parseValidatedJson} from "./devtools-json.mjs";

export const ACTIONS = Object.freeze(["create","update","read","no-op","delete","replace-delete-first","replace-create-first"]);
const TYPES = Object.freeze([
  "terraform_data","aws_instance","aws_s3_bucket","aws_lambda_function",
  "aws_db_instance","aws_ecs_service","aws_vpc","aws_iam_role",
  "google_compute_instance","google_storage_bucket","google_sql_database_instance",
  "azurerm_linux_virtual_machine","azurerm_storage_account","azurerm_resource_group",
  "kubernetes_deployment","kubernetes_service","other_type"
]);
const MODES = ["managed","data"];
const error = () => {throw Error("Invalid or unsupported aggregate report. Use only the sanitized OpenLab IaC plan review CLI output. Raw plans are refused.");};
const object = x => x!==null&&typeof x==="object"&&!Array.isArray(x);
const shape = (x,keys) => object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const count = x => Number.isSafeInteger(x)&&x>=0&&x<=5000;
const nullableCount = x => x===null||count(x);
const nullableBool = x => x===null||typeof x==="boolean";
const ROW_KEYS = ["mode","type_label","action","count"];
const ARRAY_KEYS = ["entries","action_counts","entries_with_delete_in_action","entries_with_create_in_action","moved_markers","import_markers","by_mode_type_action"];
const TOP_KEYS = ["kind","declared_format_version","reported_flags","planned_resource_changes","reported_resource_drift","additional_unreviewed_structure_counts","status","plan_provenance","cost_status","execution_status","checks_and_side_effects"];
const sum = values => values.reduce((a,b)=>a+b,0);

function parseSection(x) {
  if(x===null)return null;
  if(!shape(x,ARRAY_KEYS)||!count(x.entries)||!shape(x.action_counts,ACTIONS)
      ||!ACTIONS.every(a=>count(x.action_counts[a]))||sum(ACTIONS.map(a=>x.action_counts[a]))!==x.entries
      ||!count(x.entries_with_delete_in_action)||!count(x.entries_with_create_in_action)
      ||!count(x.moved_markers)||!count(x.import_markers)
      ||x.moved_markers>x.entries||x.import_markers>x.entries
      ||!Array.isArray(x.by_mode_type_action)||x.by_mode_type_action.length>MODES.length*TYPES.length*ACTIONS.length)error();
  const replace=x.action_counts["replace-delete-first"]+x.action_counts["replace-create-first"];
  if(x.entries_with_delete_in_action!==x.action_counts.delete+replace
      ||x.entries_with_create_in_action!==x.action_counts.create+replace)error();
  const seen=new Set();
  const totals=Object.fromEntries(ACTIONS.map(a=>[a,0]));
  const rows=x.by_mode_type_action.map(row=>{
    if(!shape(row,ROW_KEYS)||!MODES.includes(row.mode)||!TYPES.includes(row.type_label)||!ACTIONS.includes(row.action)
        ||!count(row.count)||row.count===0
        ||(row.mode==="data"&&!["read","no-op","delete"].includes(row.action)))error();
    const identity=[row.mode,row.type_label,row.action].join("/");
    if(seen.has(identity))error();
    seen.add(identity);totals[row.action]+=row.count;
    return {mode:row.mode,type_label:row.type_label,action:row.action,count:row.count};
  });
  if(!ACTIONS.every(a=>totals[a]===x.action_counts[a]))error();
  rows.sort((a,b)=>(a.mode+"/"+a.type_label+"/"+a.action).localeCompare(b.mode+"/"+b.type_label+"/"+b.action,"en"));
  return {entries:x.entries,action_counts:Object.fromEntries(ACTIONS.map(a=>[a,x.action_counts[a]])),
    entries_with_delete_in_action:x.entries_with_delete_in_action,
    entries_with_create_in_action:x.entries_with_create_in_action,
    moved_markers:x.moved_markers,import_markers:x.import_markers,by_mode_type_action:rows};
}

export function parseIacPlanReport(text) {
  try {
    // Existing JSON validator rejects duplicate decoded keys, malformed Unicode, depth/size bounds.
    const x=parseValidatedJson(text,128*1024);
    // Before accepting JS Number values, verify every original numeric lexeme is
    // a canonical nonnegative bounded integer. Do not accept rounded decimals,
    // exponent notation, negative zero or large integers coerced by JSON.parse.
    const nonStrings=text.replace(/"(?:[^"\\]|\\[\s\S])*"/g,'""');
    for(const match of nonStrings.matchAll(/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/g))
      if(!/^(0|[1-9][0-9]{0,3})$/.test(match[0]))error();
    if(!shape(x,TOP_KEYS)||x.kind!=="offline_iac_plan_aggregate_review_v1"
        ||!["1.0","1.1","1.2"].includes(x.declared_format_version)
        ||!shape(x.reported_flags,["applyable","complete","errored"])
        ||!["applyable","complete","errored"].every(k=>nullableBool(x.reported_flags[k]))
        ||!shape(x.additional_unreviewed_structure_counts,["deferred_changes","action_invocations"])
        ||!["deferred_changes","action_invocations"].every(k=>nullableCount(x.additional_unreviewed_structure_counts[k]))
        ||x.status!=="manual_review_required"||x.plan_provenance!=="not_verified"
        ||x.cost_status!=="not_estimated"||x.execution_status!=="not_executed"
        ||x.checks_and_side_effects!=="not_evaluated")error();
    return {
      kind:"offline_iac_plan_aggregate_review_v1",declared_format_version:x.declared_format_version,
      reported_flags:{applyable:x.reported_flags.applyable,complete:x.reported_flags.complete,errored:x.reported_flags.errored},
      planned_resource_changes:parseSection(x.planned_resource_changes),
      reported_resource_drift:parseSection(x.reported_resource_drift),
      additional_unreviewed_structure_counts:{
        deferred_changes:x.additional_unreviewed_structure_counts.deferred_changes,
        action_invocations:x.additional_unreviewed_structure_counts.action_invocations},
      status:"manual_review_required",plan_provenance:"not_verified",cost_status:"not_estimated",
      execution_status:"not_executed",checks_and_side_effects:"not_evaluated"
    };
  } catch {return error();}
}
