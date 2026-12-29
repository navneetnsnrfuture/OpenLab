import {parseStrictIntegerJson} from './devtools-json.mjs';
const err=()=>{throw Error("Unsupported or unsafe metadata report. Use a sanitized metadata-only export from the listed OpenLab CLI; row previews are refused.")};
const object=x=>x&&typeof x==="object"&&!Array.isArray(x);
const str=x=>typeof x==="string"&&x.length<=512&&!/[\u0000-\u001f\u007f]/.test(x);
const bool=x=>typeof x==="boolean";
const int=x=>Number.isSafeInteger(x);
const nullable=check=>x=>x===null||check(x);
const array=(check,max=5000)=>x=>Array.isArray(x)&&x.length<=max&&x.every(check);
const shape=spec=>x=>object(x)&&Object.keys(x).length===Object.keys(spec).length&&Object.entries(spec).every(([k,v])=>Object.hasOwn(x,k)&&v(x[k]));
const named={name:str}, col={name:str,ordinal:int,type:str,nullable:bool,generated:bool};
const dbfk={name:str,target:str,columns:array(nullable(str)),target_columns:array(nullable(str))};
const pgTable=shape({...named,columns:array(shape({...col,type_schema:str})),indexes:array(shape({...named,unique:bool,primary:bool,valid:bool,partial:bool,keys:array(shape({column:nullable(str),expression:bool,included:bool}))})),foreign_keys:array(shape({...dbfk,validated:bool}))});
const mysqlTable=expressions=>shape({...named,engine:str,columns:array(shape(col)),indexes:array(shape({...named,unique:bool,primary:bool,type:str,keys:array(shape({column:nullable(str),sequence:int,prefix_length:nullable(int),...(expressions?{expression:bool}:{})}))})),foreign_keys:array(shape(dbfk))});
const sqliteTable=shape({...named,column_count:int,without_rowid:bool,strict:bool,columns:array(shape({cid:int,name:str,declared_type:str,type_affinity_hint:str,not_null:bool,primary_key_position:int,default_present:bool,column_kind:str})),indexes:array(shape({...named,sequence:int,unique:bool,origin:str,partial:bool,columns:array(shape({ordinal:int,cid:int,column:nullable(str),kind:str,descending:bool,collation:nullable(str),key_column:bool}))})),foreign_keys:array(shape({id:int,sequence:int,referenced_table:nullable(str),target_in_scope:bool,from_column:str,to_column:nullable(str),on_update:str,on_delete:str,match:str}))});
const duckTable=shape({...named,schema:str,has_primary_key:bool,columns:array(shape({name:str,ordinal:int,type_family:str,nullable:bool,generated:bool})),secondary_indexes:array(shape({...named,unique:bool}))});
const clickTable=shape({...named,engine:str,columns:array(shape({name:str,ordinal:int,type_family:str,primary_key:bool,sorting_key:bool,default_kind:nullable(str)}))});
const mongoCollection=shape({...named,indexes:array(shape({...named,keys:array(shape({field:str,kind:x=>str(x)||int(x)}))}))});
const redisNum=nullable(x=>int(x)&&x>=0);
const qdrantCollection=shape({...named,status:nullable(str),reported_points_count:redisNum,reported_indexed_vectors_count:redisNum,reported_segments_count:redisNum,shard_number:redisNum,replication_factor:redisNum,dense_vector_config_count:redisNum,sparse_vector_config_count:redisNum,payload_index_field_count:redisNum});
const limits=array(str,20);
const flags=shape({uri_mode_ro:bool,immutable_snapshot:bool,query_only:bool,trusted_schema:bool,extension_loading_disabled:bool,defensive_config_available_and_enabled:bool,statement_cache_disabled:bool,authorizer_default_deny:bool});
const fixed=n=>x=>x===n;
const root=(mode,extra)=>shape({version:fixed(1),mode:fixed(mode),limitations:limits,...extra});
const sqlite=shape({kind:fixed("trusted_local_sqlite_snapshot_metadata"),sqlite_runtime:str,snapshot_bytes:int,ordinary_table_count:int,inspected_table_count:int,excluded_schema_objects:shape({internal:int,view:int,virtual:int,shadow:int,other:int}),protections:flags,tables:array(sqliteTable,100),row_values_included:fixed(false),preview:fixed(null),limitations:limits});
const modes=[
 ["SQLite",sqlite],
 ["PostgreSQL",root("local_metadata_only",{schema:str,tables:array(pgTable,100)})],
 ["MariaDB",root("local_mariadb_metadata_only",{tables:array(mysqlTable(false),100)})],
 ["MySQL",root("local_mysql_metadata_only",{tables:array(mysqlTable(true),100)})],
 ["DuckDB",root("local_duckdb_snapshot_metadata_only",{tables:array(duckTable,100)})],
 ["ClickHouse",root("local_clickhouse_metadata_only",{tables:array(clickTable,100)})],
 ["MongoDB",root("local_mongodb_metadata_only",{collections:array(mongoCollection,100)})],
 ["Qdrant",root("local_qdrant_metadata_only",{collections:array(qdrantCollection,20)})],
 ["Redis",root("local_redis_aggregates_only",{memory_bytes:shape({used_memory:redisNum,used_memory_rss:redisNum,used_memory_peak:redisNum,maxmemory:redisNum}),maxmemory_configured:nullable(bool),cumulative_stats:shape({keyspace_hits:redisNum,keyspace_misses:redisNum,evicted_keys:redisNum,expired_keys:redisNum,total_commands_processed:redisNum,total_connections_received:redisNum}),keyspace:shape({reported_db_entries:redisNum,reported_key_count:redisNum,reported_keys_with_expiry:redisNum})})]
];
function label(x){return x===null?"Unknown":typeof x==="boolean"?(x?"Yes":"No"):String(x)}
function line(x){return Object.entries(x).map(([k,v])=>k.replaceAll("_"," ")+": "+(Array.isArray(v)?v.map(z=>object(z)?line(z):label(z)).join(" · "):label(v))).join(" | ")}
export function inspectMetadata(text){
 let r;try{r=parseStrictIntegerJson(text)}catch{throw Error("Malformed, duplicate-key or oversized JSON (128 KiB maximum).")}
 const match=modes.find(([,check])=>check(r));if(!match)err();
 const engine=match[0],items=r.tables||r.collections||[];
 const metadata=(engine==="Qdrant"?[]:items).map(t=>({name:(t.schema?t.schema+".":"")+t.name,columns:(t.columns||[]).map(c=>({name:c.name,detail:line(c)})),indexes:(t.indexes||t.secondary_indexes||[]).map(i=>({name:i.name,detail:line(i)})),foreign_keys:(t.foreign_keys||[]).map((key,i)=>({name:key.name||"FK "+(i+1),detail:line(key)}))}));
 const aggregates=engine==="Redis"?[["Memory bytes",r.memory_bytes],["Cumulative stats",r.cumulative_stats],["Keyspace",r.keyspace]].flatMap(([group,x])=>Object.entries(x).map(([name,value])=>({group,name,value:label(value)}))):engine==="Qdrant"?items.flatMap(({name,...fields})=>Object.entries(fields).map(([metric,value])=>({group:name,name:metric,value:label(value)}))):[];
 return {kind:"openlab_metadata_view",engine,metadata,aggregates,limitations:["Imported metadata only: source identity, freshness, actual permissions, performance and correctness are not verified.","No database connection, SQL, row values, credentials, provider writes or uploaded data. Unknown fields and SQLite row previews are rejected.","Identifiers and type declarations may themselves be private. Sanitize before import; results stay in this browser session. Numeric values outside JavaScript safe integer range are refused rather than rounded."]};
}
