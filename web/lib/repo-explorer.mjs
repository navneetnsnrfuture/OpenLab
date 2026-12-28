export function validRepo(name){return typeof name==="string"&&name.length<=140&&/^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})\/[A-Za-z0-9_.-]{1,100}$/.test(name)&&!name.endsWith("/.")&&!name.endsWith("/..")}
export async function getMetadata(name,fetcher=fetch,clock=()=>new Date().toISOString()){
 if(!validRepo(name))return {requested:name,status:"error",message:"Invalid owner/repo"};
 try{
 const [owner,repo]=name.split("/");const url="https://api.github.com/repos/"+encodeURIComponent(owner)+"/"+encodeURIComponent(repo);
 const res=await fetcher(url,{headers:{"Accept":"application/vnd.github+json","User-Agent":"OpenCostLab-Local-Explorer"},cache:"no-store",redirect:"error",signal:AbortSignal.timeout(8000)});
 if(!res.ok)return {requested:name,status:"error",message:res.status===403||res.status===429?"GitHub rate limit or access restriction; retry later.":res.status===404?"Public repository not found.":"GitHub metadata unavailable."};
 const data=await res.json();
 if(!validRepo(data.full_name)||data.private!==false||typeof data.archived!=="boolean"||!Number.isSafeInteger(data.stargazers_count)||data.stargazers_count<0||typeof data.disabled!=="boolean")return {requested:name,status:"error",message:"Unexpected repository response."};
 return {requested:name,status:"ok",name:data.full_name,description:typeof data.description==="string"?data.description.slice(0,500):null,stars:data.stargazers_count,last_update:typeof data.updated_at==="string"?data.updated_at:null,last_push:typeof data.pushed_at==="string"?data.pushed_at:null,archived:data.archived,disabled:data.disabled,license:typeof data.license?.spdx_id==="string"?data.license.spdx_id:null,url:"https://github.com/"+data.full_name,source:"https://api.github.com/repos/"+data.full_name,retrieved_at:clock(),working_status:"Not tested"};
 }catch{return {requested:name,status:"error",message:"GitHub unavailable or timed out."}}
}
