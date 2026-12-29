export type PlanAction="create"|"update"|"read"|"no-op"|"delete"|"replace-delete-first"|"replace-create-first";
export const ACTIONS:readonly PlanAction[];
export type PlanSection={
 entries:number;action_counts:Record<PlanAction,number>;
 entries_with_delete_in_action:number;entries_with_create_in_action:number;
 moved_markers:number;import_markers:number;
 by_mode_type_action:{mode:"managed"|"data";type_label:string;action:PlanAction;count:number}[];
};
export type IacPlanReport={
 kind:"offline_iac_plan_aggregate_review_v1";
 declared_format_version:"1.0"|"1.1"|"1.2";
 reported_flags:{applyable:boolean|null;complete:boolean|null;errored:boolean|null};
 planned_resource_changes:PlanSection|null;reported_resource_drift:PlanSection|null;
 additional_unreviewed_structure_counts:{deferred_changes:number|null;action_invocations:number|null};
 status:"manual_review_required";plan_provenance:"not_verified";cost_status:"not_estimated";
 execution_status:"not_executed";checks_and_side_effects:"not_evaluated";
};
export function parseIacPlanReport(text:string):IacPlanReport;
