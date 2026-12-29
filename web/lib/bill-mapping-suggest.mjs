/** Suggest explicit field mappings from actual sanitized CSV header, never import automatically. */
import {inspectTable} from "./csv-table-preview.mjs";
const aliases={
 date:["date","usage_date","usage date","billing_date","billing date","period","month"],
 provider:["provider","cloud_provider","cloud provider","vendor"],
 service:["service","service_name","service name","servicename","service.description","product_name","product name"],
 resource_id:["resource_id","resource id","resourceid","resource_label","resource label","resource_name","resource name"],
 region:["region","resource_region","resource region","resource_location","resourcelocation","location.region"],
 currency:["currency","billing_currency","billingcurrency","billing currency","currency_code"],
 cost:["cost","amount","net_cost","net cost","netcost","billed_cost","billed cost","billedcost","cost_in_billing_currency","costinbillingcurrency"],
 usage:["usage","usage_amount","usage amount","quantity","usage_quantity"],
 unit:["unit","usage_unit","usage unit","unit_of_measure"],
 source:["source","source_label","source label"]
};
const required=new Set(["date","provider","service","resource_id","region","currency","cost"]);
function validIso(s){if(!/^\d{4}-\d{2}-\d{2}$/.test(s))return false;const d=new Date(s+"T00:00:00Z");return Number.isFinite(+d)&&d.toISOString().slice(0,10)===s;}
export function suggestBillMapping(csv){const table=inspectTable(csv), headers=table.columns;const result=Object.entries(aliases).map(([field,names])=>{const found=headers.filter(h=>names.includes(h.trim().toLowerCase()));const unique=found.length===1?found[0]:null;return {field,required:required.has(field),candidates:found,suggested_column:unique,status:found.length===1?"exact_known_label":found.length===0?"no_known_label":"ambiguous_labels"};});const date=result.find(r=>r.field==="date");let date_format=null,date_warning="Map an explicit date field and choose exact format.";
if(date.suggested_column){const idx=headers.indexOf(date.suggested_column),values=table.rows.map(r=>r[idx]);if(values.every(validIso)){date_format="YYYY-MM-DD";date_warning="All supplied date values match YYYY-MM-DD; still confirm billing period semantics.";}else if(values.every(v=>/^20\d{2}-(?:0[1-9]|1[0-2])$/.test(v))){date_format="YYYY-MM";date_warning="All supplied values match YYYY-MM; confirm they represent billed period keys.";}else{date_warning="Date values do not all match unambiguous ISO date/month. Review format explicitly; no slash/datetime/timezone guess."}}
const use=result.find(x=>x.field==="usage"),unit=result.find(x=>x.field==="unit");if(Boolean(use.suggested_column)!==Boolean(unit.suggested_column)){use.suggested_column=null;unit.suggested_column=null;use.status="pair_review";unit.status="pair_review";}
return {kind:"suggested_header_mapping",headers,fields:result,date_format,date_warning,assumptions:["Recognized labels are generic aliases, not guaranteed AWS/GCP/Azure or other provider schema compatibility. Header names may have different semantics; confirm correct currency/date/basis and resource scope.","No automatic mapping if multiple known labels match the same field, unknown field or ambiguous date. Optional usage/unit suggested only as a pair.","Inspect and confirm edited mapping and reconcile original bill before manually normalizing. Cost may mean gross/net/credit/amortized/total; never combine total with components. No provider request or automated import."]};}
