/** Conservative browser-local PEP 508/440 subset: exact named PyPI declarations only.
 * Never installs packages, evaluates markers, follows references, resolves or logs source lines. */
import {parseValidatedJson} from './devtools-json.mjs';
const MAX=128*1024,LINES=4000,NAME=/^[A-Za-z0-9](?:[A-Za-z0-9._-]{0,98}[A-Za-z0-9])?$/,VERSION=/^(?:[0-9]{1,15}!)?[0-9]{1,15}(?:\.[0-9]{1,15}){0,9}(?:(?:a|b|rc)[0-9]{1,15})?(?:\.post[0-9]{1,15})?(?:\.dev[0-9]{1,15})?(?:\+[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+){0,9})?$/i;
const normalized=n=>n.toLowerCase().replace(/[-_.]+/g,'-');
const hint=n=>{if(n==='boto3'||n==='botocore')return 'AWS SDK';if(n.startsWith('google-cloud-'))return 'Google Cloud client';if(n.startsWith('azure-'))return 'Azure client';if(n==='supabase')return 'Supabase client';if(n==='firebase-admin')return 'Firebase Admin SDK';if(['openai','anthropic','google-genai'].includes(n))return 'AI API client';if(['stripe','razorpay'].includes(n))return 'Payment API client';if(['redis','psycopg','psycopg2','pymongo','sqlalchemy','duckdb','mysqlclient','pymysql','qdrant-client'].includes(n))return 'Database client/library';if(['fastapi','django','flask','uvicorn','starlette'].includes(n))return 'Web application framework/server';if(['torch','transformers','opencv-python','moviepy','ffmpeg-python','faster-whisper'].includes(n))return 'AI/media processing library';return null;};
function bounded(text){if(typeof text!=="string"||!text.trim()||new TextEncoder().encode(text).length>MAX)throw Error("Provide sanitized text up to 128 KiB.");}
const notes=["Exact named package==version declarations from supplied text only; not a resolved lock, installed environment, full transitive dependency inventory or trusted artifact.","Conservative version syntax subset; extras, environment markers, URL/path/VCS requirements, hash lines, ranges/includes and nonstandard syntax omitted rather than interpreted.","Names normalized by Python packaging name rules; version strings retained as written. Declaration hints do not prove code use, credentials, network access, subscription, current price or risk.","No package install, script execution, network, credential handling or live vulnerability scan. Imported names are sensitive; sanitize before use."];
export function inventoryPython(text){bounded(text);let lines=text.split(/\r?\n/);if(lines.length>LINES)throw Error("Maximum 4,000 lines.");let map=new Map,omitted={external_or_option:0,marker_or_extra:0,unresolved_version:0,unsupported:0},blank=0,identified=0;
 for(const raw of lines){let line=raw.trim();if(!line||line.startsWith("#")){blank++;continue;}if(line.length>512||/[\u0000-\u001f\u007f]/.test(line)){omitted.unsupported++;continue;}
  const comment=line.search(/\s+#/);if(comment>=0)line=line.slice(0,comment).trim();
  if(/^(?:-|https?:|git\+|file:|\.\.?[\\/]|[\\/])|\s@\s|:\/\/|\\$/.test(line)){omitted.external_or_option++;continue;}
  if(line.includes(";")||line.includes("[")||line.includes("]")){omitted.marker_or_extra++;continue;}
  const match=line.match(/^([A-Za-z0-9._-]+)\s*==\s*([^\s]+)$/);if(!match){omitted.unresolved_version++;continue;}
  let [,name,version]=match;if(!NAME.test(name)||version.length>120||!VERSION.test(version)){omitted.unsupported++;continue;}
  name=normalized(name);let k=name+"@"+version,row=map.get(k)||{name,version,declarations:0,hint:hint(name)};row.declarations++;map.set(k,row);identified++;
 }
 const packages=[...map.values()].sort((a,b)=>a.name.localeCompare(b.name)||a.version.localeCompare(b.version));const counts=new Map;for(const r of packages)counts.set(r.name,(counts.get(r.name)||0)+1);const conflicts=[...counts.entries()].filter(([,n])=>n>1).map(([name])=>name);return {kind:"python_declared_component_inventory",packages,identified_declarations:identified,unique_components:packages.length,blank_or_comment_lines:blank,omitted_lines:omitted,conflicting_names:conflicts,assumptions:notes};
}
const obj=x=>x&&typeof x==="object"&&!Array.isArray(x);
export function matchPythonOsv(inventory,text){bounded(text);if(inventory?.kind!=="python_declared_component_inventory"||!Array.isArray(inventory.packages)||inventory.packages.length>LINES)throw Error("Inspect exact declarations first.");
 let list;try{list=parseValidatedJson(text,MAX)}catch{throw Error("Malformed or duplicate-key advisory JSON.")}
 if(!Array.isArray(list))list=[list];if(!list.length||list.length>200||list.some(x=>!obj(x)))throw Error("Use one or a bounded list of supplied OSV JSON records.");
 let exact=new Set(inventory.packages.map(x=>x.name+"@"+x.version)),matches=[],ignored=0,seen=new Set,listed=0;
 for(const row of list){if(typeof row.id!=="string"||! /^[A-Za-z0-9_.:-]{1,96}$/.test(row.id)||seen.has(row.id)||!Array.isArray(row.affected)||row.affected.length>200)throw Error("Invalid or duplicate advisory identity/affected records.");seen.add(row.id);
  for(const a of row.affected){if(!obj(a)||!obj(a.package)||a.package.ecosystem!=="PyPI"||typeof a.package.name!=="string"||!NAME.test(a.package.name)){ignored++;continue;}
   if(Array.isArray(a.ranges)&&a.ranges.length)ignored++;
   if(!Array.isArray(a.versions)){ignored++;continue;}if(a.versions.length>4000)throw Error("Too many explicit advisory versions.");
   let name=normalized(a.package.name);
   for(const version of a.versions){if(++listed>10000)throw Error("Too many listed versions.");if(typeof version!=="string"||!VERSION.test(version)||version.length>120){ignored++;continue;}if(exact.has(name+"@"+version))matches.push({advisory_id:row.id,name,version});}
  }
 }
 const uniques=[...new Map(matches.map(x=>[x.advisory_id+"|"+x.name+"|"+x.version,x])).values()];return {kind:"python_explicit_osv_review",matches:uniques,explicit_versions_reviewed:listed,unsupported_or_unchecked_entries:ignored,assumptions:["Case/spelling-exact retained version strings only after normalized PyPI package name. Does not evaluate PEP 440 equivalence, affected ranges/events, withdrawals, installed components or current OSV state.","Supplied advisory data is not trusted or checked for authenticity. Zero matches is not evidence of security. Offline static comparison only."]};
}
