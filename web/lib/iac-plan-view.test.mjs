import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {ACTIONS,parseIacPlanReport} from "./iac-plan-view.mjs";

function section(){
 const counts=Object.fromEntries(ACTIONS.map(a=>[a,1]));
 return {entries:7,action_counts:counts,entries_with_delete_in_action:3,
   entries_with_create_in_action:3,moved_markers:1,import_markers:1,
   by_mode_type_action:ACTIONS.map(action=>({mode:action==="read"?"data":"managed",type_label:"terraform_data",action,count:1}))};
}
function fixture(){
 return {kind:"offline_iac_plan_aggregate_review_v1",declared_format_version:"1.0",
   reported_flags:{applyable:true,complete:false,errored:false},
   planned_resource_changes:section(),reported_resource_drift:null,
   additional_unreviewed_structure_counts:{deferred_changes:null,action_invocations:1},
   status:"manual_review_required",plan_provenance:"not_verified",cost_status:"not_estimated",
   execution_status:"not_executed",checks_and_side_effects:"not_evaluated"};
}
const parse=x=>parseIacPlanReport(JSON.stringify(x));
test("exact sanitized report, replacement counts, normalized rows, unknown retained",()=>{
 const result=parse(fixture());
 assert.equal(result.planned_resource_changes.entries,7);
 assert.equal(result.planned_resource_changes.entries_with_delete_in_action,3);
 assert.equal(result.planned_resource_changes.action_counts["replace-create-first"],1);
 assert.equal(result.planned_resource_changes.action_counts["replace-delete-first"],1);
 assert.equal(result.reported_resource_drift,null);
 assert.equal(result.additional_unreviewed_structure_counts.deferred_changes,null);
 assert.equal(result.status,"manual_review_required");
 assert.deepEqual(parse(result),result);
});
test("separate drift, no changes, absent flags",()=>{
 const x=fixture();
 x.reported_resource_drift=x.planned_resource_changes;
 x.planned_resource_changes={entries:0,action_counts:Object.fromEntries(ACTIONS.map(a=>[a,0])),
   entries_with_delete_in_action:0,entries_with_create_in_action:0,moved_markers:0,import_markers:0,by_mode_type_action:[]};
 x.reported_flags.applyable=null;
 const r=parse(x);
 assert.equal(r.planned_resource_changes.entries,0);
 assert.equal(r.reported_resource_drift.entries,7);
 assert.equal(r.reported_flags.applyable,null);
});
test("raw plan or extra field cannot leak details at any depth",()=>{
 const canary="private-canary-not-to-echo";
 for(const modify of [
   x=>({...x,variables:{password:canary}}),
   x=>({...x,resource_changes:[{address:canary,change:{before:canary}}]}),
   x=>{x.planned_resource_changes.by_mode_type_action[0].address=canary;return x;},
   x=>{x.planned_resource_changes.by_mode_type_action[0].type_label=canary;return x;},
   x=>{x.status=canary;return x;},
   x=>{x.reported_flags.applyable=canary;return x;},
   ()=>({format_version:"1.0",variables:{password:canary}}),
 ]) assert.throws(()=>parse(modify(fixture())),err=>!String(err.message).includes(canary));
});
test("duplicate decoded keys, noncanonical numeric lexemes, malformed/oversize refused",()=>{
 const raw=JSON.stringify(fixture());
 for(const text of [
   raw.replace('"entries":7','"entries":7,"entries":7'),
   raw.replace('"entries":7','"entries":7,"\\u0065ntries":7'),
   raw.replace('"entries":7','"entries":7.0000000000000000001'),
   raw.replace('"entries":7','"entries":7e0'),
   raw.replace('"moved_markers":1','"moved_markers":-0'),
   raw.replace('"entries":7','"entries":9007199254740993'),
   raw+"x","[".repeat(2000)+"]".repeat(2000)," ".repeat(128*1024)+raw
 ]) assert.throws(()=>parseIacPlanReport(text));
});
test("cross-check derived and breakdown counts, modes, duplicate groups and flags",()=>{
 for(const modify of [
   x=>x.planned_resource_changes.entries++,
   x=>x.planned_resource_changes.entries_with_create_in_action++,
   x=>x.planned_resource_changes.entries_with_delete_in_action++,
   x=>x.planned_resource_changes.moved_markers=8,
   x=>x.planned_resource_changes.by_mode_type_action[0].count=0,
   x=>x.planned_resource_changes.by_mode_type_action[0].count=2,
   x=>x.planned_resource_changes.by_mode_type_action[0].mode="data",
   x=>x.planned_resource_changes.by_mode_type_action.push({...x.planned_resource_changes.by_mode_type_action[0]}),
   x=>x.planned_resource_changes.action_counts.create=5001,
   x=>x.reported_flags.errored=0,
   x=>x.additional_unreviewed_structure_counts.deferred_changes=-1,
   x=>x.declared_format_version="2.0",
 ]){const x=fixture();modify(x);assert.throws(()=>parse(x));}
});
test("actual OpenLab CLI output from network-disabled synthetic OpenTofu fixture",
 {skip:!process.env.OPENLAB_SANITIZED_IAC_FIXTURE},()=>{
 const r=parseIacPlanReport(readFileSync(process.env.OPENLAB_SANITIZED_IAC_FIXTURE,"utf8"));
 assert.equal(r.planned_resource_changes.action_counts.create,1);
 assert.equal(r.planned_resource_changes.entries,1);
 assert.equal(r.planned_resource_changes.by_mode_type_action[0].type_label,"terraform_data");
 assert.equal(r.status,"manual_review_required");
 assert.deepEqual(parse(r),r);
 assert.ok(!JSON.stringify(r).includes("fixture-secret-not-real"));
});
