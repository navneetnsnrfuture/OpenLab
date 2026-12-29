/** Local-only display of sanitized OpenLab migration readiness CLI v1 output. */
import {parseStrictIntegerJson} from './devtools-json.mjs';
const MAX=128*1024;
const string=x=>typeof x==="string"&&x.length>=1&&x.length<=512&&!/[\u0000-\u001f\u007f]/.test(x);
const bool=x=>typeof x==="boolean";const number=x=>Number.isSafeInteger(x)&&x>=0;
const nullable=fn=>x=>x===null||fn(x), one=(...values)=>x=>values.includes(x), list=(fn,n=128)=>x=>Array.isArray(x)&&x.length<=n&&x.every(fn);
const shape=fields=>x=>x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===Object.keys(fields).length&&Object.entries(fields).every(([k,f])=>Object.hasOwn(x,k)&&f(x[k]));
const id=shape({schema:nullable(string),name:string});
const hash=x=>typeof x==="string"&&/^[0-9a-f]{64}$/.test(x);
const engines=["sqlite","postgresql","mariadb","mysql","duckdb","clickhouse"];
const scopeBase={reported_tables:number,coverage:one("bounded_report_only")};
const scope=shape(scopeBase),sqliteScope=shape({...scopeBase,source_snapshot_ordinary_table_count:number,partial_table_selection:bool});
const typeFamily=nullable(one("integer","decimal","floating","text","binary","boolean","date","datetime","time","interval","uuid","json","enum","structured"));
const col=shape({family:typeFamily,type_basis:one("sqlite_affinity_hint","coarse_reported_type"),nullable_declaration:nullable(bool),generated_reported:nullable(bool)});
const state=one("unknown_review","same_reported_value_not_equivalence","different_reported_value_review");
const common=shape({name:string,source:col,target:col,family_status:state,nullable_status:state,generated_status:state});
const featuresBase={storage_engine:nullable(one("InnoDB","MergeTree","ReplacingMergeTree","SummingMergeTree","AggregatingMergeTree","CollapsingMergeTree","VersionedCollapsingMergeTree","GraphiteMergeTree","Memory","Log","TinyLog","StripeLog"))};
const features=x=>shape(featuresBase)(x)||shape({...featuresBase,sqlite_strict:nullable(bool),sqlite_without_rowid:nullable(bool)})(x)||shape({...featuresBase,duckdb_reported_primary_key:nullable(bool)})(x);
const indexShape=shape({columns:list(string),unique:bool,count:number});
const indexes=x=>shape({status:one("unknown_key_shapes"),source_reported_count:nullable(number),target_reported_count:nullable(number)})(x)||shape({status:one("known_simple_key_shapes_only_not_semantic_equivalence"),source_uncompared_complex_indexes:number,target_uncompared_complex_indexes:number,source_shapes_not_reported_in_target:list(indexShape),target_shapes_not_reported_in_source:list(indexShape),matching_shape_count:number})(x);
const relation=shape({target_table:id,columns:list(string),referenced_columns:list(string),count:number});
const fks=x=>shape({status:one("unknown_relation_metadata")})(x)||shape({status:one("reported_relation_shapes_only_not_semantic_equivalence"),source_uncompared_relationships:number,target_uncompared_relationships:number,source_relationships_not_reported_in_target:list(relation),target_relationships_not_reported_in_source:list(relation),matching_shape_count:number})(x);
const table=shape({source:id,target:id,mapping:one("explicit","exact_name"),source_only_reported_columns:list(string),target_only_reported_columns:list(string),common_columns:list(common),source_engine_features:features,target_engine_features:features,indexes,foreign_keys:fks});
const reportShape=shape({version:one(1),mode:one("offline_metadata_migration_readiness_review"),status:one("manual_review_required"),source_engine:one(...engines),target_engine:one(...engines),source_reported_table_count:number,target_reported_table_count:number,source_scope:x=>scope(x)||sqliteScope(x),target_scope:x=>scope(x)||sqliteScope(x),paired_table_count:number,source_tables_not_paired:list(id,100),target_tables_not_paired:list(id,100),tables:list(table,100),limitations:list(string,20),input_sha256:shape({source:hash,target:hash,mapping:nullable(hash)})});
const idKey=x=>JSON.stringify([x.schema,x.name]);const stateFor=(a,b)=>a===null||b===null?"unknown_review":a===b?"same_reported_value_not_equivalence":"different_reported_value_review";
function consistent(r){
 if(r.paired_table_count!==r.tables.length||r.source_reported_table_count!==r.tables.length+r.source_tables_not_paired.length||r.target_reported_table_count!==r.tables.length+r.target_tables_not_paired.length||r.source_scope.reported_tables!==r.source_reported_table_count||r.target_scope.reported_tables!==r.target_reported_table_count)return false;
 const scoped=(engine,source)=>engine==="sqlite"?sqliteScope(source)&&source.source_snapshot_ordinary_table_count>=source.reported_tables&&source.partial_table_selection===(source.source_snapshot_ordinary_table_count>source.reported_tables):scope(source);
 if(!scoped(r.source_engine,r.source_scope)||!scoped(r.target_engine,r.target_scope))return false;
 const s=[...r.tables.map(t=>idKey(t.source)),...r.source_tables_not_paired.map(idKey)],t=[...r.tables.map(t=>idKey(t.target)),...r.target_tables_not_paired.map(idKey)];
 if(new Set(s).size!==s.length||new Set(t).size!==t.length)return false;
 return r.tables.every(t=>t.common_columns.every(c=>c.family_status===stateFor(c.source.family,c.target.family)&&c.nullable_status===stateFor(c.source.nullable_declaration,c.target.nullable_declaration)&&c.generated_status===stateFor(c.source.generated_reported,c.target.generated_reported)));
}
export function inspectMigrationReview(text){let r;try{r=parseStrictIntegerJson(text,MAX)}catch{throw Error("Malformed, duplicate-key or oversized sanitized migration review JSON (128 KiB).")}if(!reportShape(r)||!consistent(r))throw Error("Unsupported or inconsistent migration readiness report. Use exact sanitized v1 CLI output only, no raw reports or rows.");
 const common=r.tables.flatMap(t=>t.common_columns);const states=common.flatMap(c=>[c.family_status,c.nullable_status,c.generated_status]);
 const counts={paired_tables:r.paired_table_count,source_unpaired:r.source_tables_not_paired.length,target_unpaired:r.target_tables_not_paired.length,common_columns:common.length,source_only_reported_columns:r.tables.reduce((n,t)=>n+t.source_only_reported_columns.length,0),target_only_reported_columns:r.tables.reduce((n,t)=>n+t.target_only_reported_columns.length,0),unknown_flags:states.filter(x=>x==="unknown_review").length,different_flags:states.filter(x=>x==="different_reported_value_review").length,same_reported_flags:states.filter(x=>x==="same_reported_value_not_equivalence").length};
 return {...r,limitations:["Manual review required. Reported metadata only; no compatibility guarantee or actual migration result. Same reported type/key/relation shape is not semantic equivalence.","Source hashes are declared report provenance, not independently verified against underlying files. No connection, SQL generation, row reads, migration, backup, restore or execution.","Sanitize identifiers before import; input remains in browser session. Unpaired tables and unknown/partial data mean further investigation."],counts};
}
