export type Scalar=string|number|boolean|null;
export type RecordValue=Scalar|Record<string,unknown>|unknown[];
export async function request(operation:string,input:unknown):Promise<unknown>{
 const res=await fetch("/api/cost/"+operation,{method:"POST",headers:{"Content-Type":"application/json","X-OpenCostLab-Request":"1"},body:JSON.stringify(input),cache:"no-store"});
 if(!res.ok){let detail="Cost engine could not complete this request.";try{const body=await res.json();if(typeof body.error==="string")detail=body.error;else if(typeof body.detail==="string")detail=body.detail;else if(Array.isArray(body.detail))detail=body.detail.map((d:{loc?:unknown[];msg?:string})=>[...(d.loc||[]),d.msg||"Invalid input"].join(" ")).join("; ").slice(0,600)}catch{}throw Error(detail)}
 return operation==="export"?res.text():res.json();
}
export function download(name:string,content:string,type="application/json"){
 const url=URL.createObjectURL(new Blob([content],{type}));const a=document.createElement("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),3000);
}
