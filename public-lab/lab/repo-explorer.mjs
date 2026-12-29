export function validRepo(name){return typeof name==="string"&&name.length<=140&&/^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})\/[A-Za-z0-9_.-]{1,100}$/.test(name)&&!name.endsWith("/.")&&!name.endsWith("/..")}
function metadata(data,requested,retrieved_at){
 if(!validRepo(data.full_name)||data.private!==false||typeof data.archived!=="boolean"||!Number.isSafeInteger(data.stargazers_count)||data.stargazers_count<0||typeof data.disabled!=="boolean")return {requested,status:"error",message:"Unexpected repository response."};
 return {requested,status:"ok",name:data.full_name,description:typeof data.description==="string"?data.description.slice(0,500):null,stars:data.stargazers_count,last_update:typeof data.updated_at==="string"?data.updated_at:null,last_push:typeof data.pushed_at==="string"?data.pushed_at:null,archived:data.archived,disabled:data.disabled,license:typeof data.license?.spdx_id==="string"?data.license.spdx_id:null,url:"https://github.com/"+data.full_name,source:"https://api.github.com/repos/"+data.full_name,retrieved_at,working_status:"Not tested"};
}
function unavailable(res){return res.status===403||res.status===429?"GitHub rate limit or access restriction; retry later.":res.status===404?"Public repository not found.":"GitHub metadata unavailable."}
function options(){return {headers:{"Accept":"application/vnd.github+json"},cache:"no-store",credentials:"omit",referrerPolicy:"no-referrer",redirect:"error",signal:AbortSignal.timeout(8000)}}
export async function getMetadata(name,fetcher=fetch,clock=()=>new Date().toISOString()){
 if(!validRepo(name))return {requested:name,status:"error",message:"Invalid owner/repo"};
 try{const [owner,repo]=name.split("/");const res=await fetcher("https://api.github.com/repos/"+encodeURIComponent(owner)+"/"+encodeURIComponent(repo),options());
 if(!res.ok)return {requested:name,status:"error",message:unavailable(res)};return metadata(await res.json(),name,clock());
 }catch{return {requested:name,status:"error",message:"GitHub unavailable or timed out."}}
}
export function validSearch(input){return input!==null&&typeof input==="object"&&typeof input.keyword==="string"&&/^[A-Za-z0-9][A-Za-z0-9 .+#_-]{0,79}$/.test(input.keyword)&&typeof input.topic==="string"&&(input.topic===""||/^[a-z0-9][a-z0-9-]{0,49}$/.test(input.topic))&&["stars","updated"].includes(input.sort)&&Number.isInteger(input.page)&&input.page>=1&&input.page<=3}
export async function searchRepositories(input,fetcher=fetch,clock=()=>new Date().toISOString()){
 if(!validSearch(input))return {status:"error",message:"Invalid search parameters."};
 try{const q=input.keyword.trim()+(input.topic?" topic:"+input.topic:"")+" is:public";
 const url=new URL("https://api.github.com/search/repositories");url.searchParams.set("q",q);url.searchParams.set("sort",input.sort);url.searchParams.set("order","desc");url.searchParams.set("per_page","10");url.searchParams.set("page",String(input.page));
 const res=await fetcher(url.toString(),options());if(!res.ok)return {status:"error",message:unavailable(res)};
 const data=await res.json();if(!Array.isArray(data.items)||!Number.isSafeInteger(data.total_count)||data.total_count<0)return {status:"error",message:"Unexpected GitHub search response."};
 const retrieved_at=clock();return {status:"ok",total_count:data.total_count,incomplete:data.incomplete_results===true,query:q,page:input.page,sort:input.sort,retrieved_at,source:url.toString(),results:data.items.slice(0,10).map(r=>metadata(r,typeof r.full_name==="string"?r.full_name:"Unknown",retrieved_at))};
 }catch{return {status:"error",message:"GitHub unavailable or timed out."}}
}
