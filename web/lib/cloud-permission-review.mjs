/** Read-only local static permission-document screening. No cloud API, policy evaluation or creation. */
import {parseValidatedJson} from './devtools-json.mjs';
const MAX=128*1024, obj=x=>x&&typeof x==="object"&&!Array.isArray(x), own=(o,k)=>Object.hasOwn(o,k);
function fail(){throw Error("Unsupported permission document shape. Use a sanitized supported provider JSON subset; this is not a full policy validator.")}
function keys(o,allowed,required=[]){if(!obj(o)||Object.keys(o).some(k=>!allowed.includes(k))||required.some(k=>!own(o,k)))fail();return o}
const text=x=>typeof x==="string"&&x.length>0&&x.length<=2048&&!/[\u0000-\u001f\u007f]/.test(x);
function strings(x,allowEmpty=false){const a=typeof x==="string"?[x]:x;if(!Array.isArray(a)||a.length>1000||(!allowEmpty&&!a.length)||a.some(v=>!text(v)))fail();return a}
function arr(x,max=200){if(!Array.isArray(x)||x.length>max)fail();return x}
const wild=s=>/[?*]/.test(s);
const baseNotes=["Static document counts and review prompts only. No cloud account, credentials, permission test, request simulation, policy creation, role assignment or effective access determination.","Wildcard or broad-looking text can have legitimate conditions; other policies and context may change permissions. Zero review flags does not establish safety.","Raw actions, resources, principals, role/member IDs, names, condition expressions, metadata and input text are not returned. Use sanitized authorized documents only."];
const note=(id,label,count,action)=>({id,label,count,action});
const result=(provider,kind,counts,findings,notes,docs)=>({kind:"openlab_permission_document_review",provider,document_kind:kind,counts,findings,notes:[...baseNotes,...notes],official_sources:docs});
function principal(p){if(p==="*")return {wild:true,n:1};if(!obj(p)||!Object.keys(p).length||Object.keys(p).some(k=>!["AWS","Service","Federated","CanonicalUser"].includes(k)))fail();const vals=Object.values(p).flatMap(v=>strings(v));return {wild:vals.some(wild),n:vals.length}}
function aws(r){
 keys(r,["Version","Id","Statement"],["Statement"]);if(own(r,"Version")&&!["2012-10-17","2008-10-17"].includes(r.Version))fail();
 let statements=Array.isArray(r.Statement)?arr(r.Statement,100):[r.Statement];if(!statements.length)fail();
 const c={statements:statements.length,allow_statements:0,deny_statements:0,allow_wildcard_action_statements:0,allow_all_action_statements:0,allow_wildcard_resource_statements:0,allow_not_action_statements:0,allow_not_resource_statements:0,allow_wildcard_or_complement_principal:0,allow_identity_management_or_delegation_mentions:0,statements_with_conditions:0,statements_without_resource_element:0};
 for(const s of statements){keys(s,["Sid","Effect","Action","NotAction","Resource","NotResource","Principal","NotPrincipal","Condition"],["Effect"]);if(!["Allow","Deny"].includes(s.Effect)||own(s,"Action")===own(s,"NotAction")||own(s,"Resource")&&own(s,"NotResource")||own(s,"Principal")&&own(s,"NotPrincipal"))fail();
 const a=strings(s.Action??s.NotAction),rs=own(s,"Resource")||own(s,"NotResource")?strings(s.Resource??s.NotResource):[];
 let p=own(s,"Principal")?principal(s.Principal):own(s,"NotPrincipal")?principal(s.NotPrincipal):null;
 if(own(s,"Condition")){if(!obj(s.Condition)||Object.keys(s.Condition).length>100)fail();c.statements_with_conditions++;}
 if(!rs.length)c.statements_without_resource_element++;
 if(s.Effect==="Deny"){c.deny_statements++;continue}c.allow_statements++;
 if(own(s,"Action")&&a.some(wild))c.allow_wildcard_action_statements++;
 if(own(s,"Action")&&a.some(x=>x==="*"||x==="*:*"))c.allow_all_action_statements++;
 if(own(s,"Resource")&&rs.some(wild))c.allow_wildcard_resource_statements++;
 if(own(s,"NotAction"))c.allow_not_action_statements++;
 if(own(s,"NotResource"))c.allow_not_resource_statements++;
 if(p&&(p.wild||own(s,"NotPrincipal")))c.allow_wildcard_or_complement_principal++;
 if(own(s,"Action")&&a.some(x=>/^(?:iam:|sts:assumerole$)/i.test(x)))c.allow_identity_management_or_delegation_mentions++;
 }
 const findings=[
 note("actions","Wildcard action in Allow",c.allow_wildcard_action_statements,"Review exact required service operations and conditions rather than interpreting wildcard text as proven access."),
 note("resources","Wildcard resource in Allow",c.allow_wildcard_resource_statements,"Review exact resource scope and service support; some actions require broader resource syntax."),
 note("complement","Complement elements in Allow",c.allow_not_action_statements+c.allow_not_resource_statements,"Review NotAction/NotResource semantics and actual context. Counts can include two elements in one statement."),
 note("principal","Wildcard/complement principal in Allow",c.allow_wildcard_or_complement_principal,"Review actual trust/resource policy attachment and conditions."),
 note("identity","IAM/assume-role action text in Allow",c.allow_identity_management_or_delegation_mentions,"Review identity-management or role-delegation scope with an authorized administrator.")].filter(x=>x.count);
 return result("AWS","IAM JSON policy structure",c,findings,["Identity/resource/session/organization policies, permissions boundaries, resource policy attachment, explicit denies and condition request context are not evaluated. No Access Analyzer or IAM simulator."],["https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_grammar.html","https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html"]);
}
function gcp(r){keys(r,["version","etag","bindings","auditConfigs"],["bindings"]);if(own(r,"version")&&![0,1,3].includes(r.version))fail();
 const c={bindings:0,member_entries:0,conditional_bindings:0,public_member_binding_count:0,all_users_entries:0,all_authenticated_users_entries:0,basic_role_bindings:0,custom_role_binding_hints:0,service_account_member_entries:0,group_member_entries:0,audit_configs_reported:null};
 if(own(r,"auditConfigs"))c.audit_configs_reported=arr(r.auditConfigs,200).length;
 for(const b of arr(r.bindings,200)){keys(b,["role","members","condition"],["role","members"]);if(!text(b.role)||! /^(?:roles\/[A-Za-z0-9_.-]+|(?:projects|organizations)\/[A-Za-z0-9_.-]+\/roles\/[A-Za-z0-9_.-]+)$/.test(b.role))fail();
 const members=arr(b.members,1000);if(!members.length||members.some(x=>!text(x)))fail();c.bindings++;c.member_entries+=members.length;
 if(own(b,"condition")){if(!obj(b.condition))fail();c.conditional_bindings++;}
 if(members.some(x=>["allUsers","allAuthenticatedUsers"].includes(x)))c.public_member_binding_count++;
 c.all_users_entries+=members.filter(x=>x==="allUsers").length;c.all_authenticated_users_entries+=members.filter(x=>x==="allAuthenticatedUsers").length;
 c.service_account_member_entries+=members.filter(x=>x.startsWith("serviceAccount:")).length;c.group_member_entries+=members.filter(x=>x.startsWith("group:")).length;
 if(["roles/owner","roles/editor","roles/viewer"].includes(b.role))c.basic_role_bindings++;
 if(!b.role.startsWith("roles/"))c.custom_role_binding_hints++;
 }
 const findings=[note("public","Bindings with special public principal",c.public_member_binding_count,"Review whether any public or all-authenticated access is intended and allowed."),note("basic","Basic role bindings",c.basic_role_bindings,"Review actual minimum task-specific permissions; broad role names are not enough to determine access."),note("custom","Custom role references",c.custom_role_binding_hints,"Review the actual custom role permission definitions separately.")].filter(x=>x.count);
 return result("Google Cloud","IAM allow policy bindings",c,findings,["Ancestor inheritance, group/identity membership, role definitions, deny policies, Principal Access Boundary, conditions and resource-specific rules not evaluated. Audit configs count only."],["https://cloud.google.com/iam/docs/allow-policies"]);
}
function azure(r){
 // Support one explicitly documented CLI flattened role definition or REST properties permission array, not role assignments.
 let permissions,scopes,condition=0,kind;
 if(own(r,"properties")){keys(r,["properties","id","name","type"],["properties"]);const p=keys(r.properties,["roleName","description","type","roleType","permissions","assignableScopes","condition","conditionVersion","createdOn","updatedOn","createdBy","updatedBy"],["permissions","assignableScopes"]);permissions=arr(p.permissions,100);scopes=arr(p.assignableScopes,1000);condition=own(p,"condition")&&p.condition!==null?1:0;kind="Azure REST role definition";}
 else{keys(r,["roleName","name","id","roleType","type","description","actions","notActions","dataActions","notDataActions","assignableScopes","condition","conditionVersion","createdOn","updatedOn","createdBy","updatedBy"],["actions","notActions","dataActions","notDataActions","assignableScopes"]);permissions=[{actions:r.actions,notActions:r.notActions,dataActions:r.dataActions,notDataActions:r.notDataActions}];scopes=arr(r.assignableScopes,1000);condition=own(r,"condition")&&r.condition!==null?1:0;kind="Azure CLI role definition";}
 if(!permissions.length||!scopes.length||scopes.some(x=>!text(x)))fail();
 const c={permission_blocks:permissions.length,control_plane_actions:0,control_plane_wildcard_entries:0,control_plane_exclusion_entries:0,data_plane_actions:0,data_plane_wildcard_entries:0,data_plane_exclusion_entries:0,assignable_scope_entries:scopes.length,root_assignable_scope_entries:scopes.filter(x=>x==="/").length,condition_markers:condition};
 for(const p of permissions){keys(p,["actions","notActions","dataActions","notDataActions","condition","conditionVersion"],["actions","notActions","dataActions","notDataActions"]);for(const k of ["actions","notActions","dataActions","notDataActions"])if(!Array.isArray(p[k]))fail();
 const a=strings(p.actions,true),na=strings(p.notActions,true),d=strings(p.dataActions,true),nd=strings(p.notDataActions,true);
 c.control_plane_actions+=a.length;c.control_plane_wildcard_entries+=a.filter(wild).length;c.control_plane_exclusion_entries+=na.length;c.data_plane_actions+=d.length;c.data_plane_wildcard_entries+=d.filter(wild).length;c.data_plane_exclusion_entries+=nd.length;if(own(p,"condition")&&p.condition!==null)c.condition_markers++;
 }
 const findings=[note("control","Control-plane wildcard entries",c.control_plane_wildcard_entries,"Review required control-plane operations and assignment scope."),note("data","Data-plane wildcard entries",c.data_plane_wildcard_entries,"Review actual data access scope and least privilege."),note("root","Root assignable scope declarations",c.root_assignable_scope_entries,"Assignable scope is not an actual assignment; review where the role is assigned."),note("exclusions","NotActions / NotDataActions entries",c.control_plane_exclusion_entries+c.data_plane_exclusion_entries,"These exclusions do not independently establish globally denied access; review all role assignments and context.")].filter(x=>x.count);
 return result("Microsoft Azure",kind,c,findings,["Role definition is not role assignment; identities, actual assignment scope, inheritance, deny assignments, conditions and effective permissions are not evaluated. Only one explicitly supported camelCase definition, not PowerShell or arbitrary exports."],["https://learn.microsoft.com/en-us/azure/role-based-access-control/role-definitions"]);
}
export function reviewCloudPermission(provider,textInput){let r;try{r=parseValidatedJson(textInput,MAX)}catch{throw Error("Malformed, duplicate-key or oversized sanitized JSON (128 KiB maximum).")}if(provider==="aws")return aws(r);if(provider==="gcp")return gcp(r);if(provider==="azure")return azure(r);fail();}
