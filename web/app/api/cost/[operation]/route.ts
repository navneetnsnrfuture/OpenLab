import {NextRequest,NextResponse} from "next/server";
const paths:Record<string,string>={calculate:"/v1/calculate",billing:"/v1/billing/import",export:"/v1/billing/export",scenario:"/v1/scenario",recommend:"/v1/recommend",architecture:"/v1/architecture",intelligence:"/v1/billing/intelligence",map:"/v1/billing/map","map-wide":"/v1/billing/map-wide"};
const maxBytes=2*1024*1024;
const failure=(message:string,status:number)=>NextResponse.json({error:message},{status,headers:{"Cache-Control":"no-store"}});
export async function POST(req:NextRequest,{params}:{params:Promise<{operation:string}>}){
  const {operation}=await params;
  if(!Object.hasOwn(paths,operation)) return failure("Unknown operation",404);
  const allowed=(process.env.OCL_WEB_ORIGINS||"http://127.0.0.1:3000,http://localhost:3000").split(",").map(s=>s.trim());
  const origin=req.headers.get("origin"); const host=req.headers.get("host");
  if(!origin||!allowed.includes(origin)||host!==new URL(origin).host||req.headers.get("sec-fetch-site")==="cross-site"||req.headers.get("x-opencostlab-request")!=="1")return failure("Request origin not allowed",403);
  if((req.headers.get("content-type")||"").split(";")[0]!=="application/json")return failure("JSON required",415);
  const declared=req.headers.get("content-length"); if(declared!==null&&(!/^\d+$/.test(declared)||Number(declared)>maxBytes))return failure("Body too large",413);
  const token=process.env.OCL_API_TOKEN; if(!token||token.length<32)return failure("Cost engine not configured. See local setup guide.",503);
  let base:URL; try{base=new URL(process.env.OCL_API_URL||"http://127.0.0.1:8000");if(base.protocol!=="http:"||!["127.0.0.1","localhost","api"].includes(base.hostname)||base.username||base.password||base.pathname!=="/"||base.search||base.hash)throw Error();}catch{return failure("Invalid internal engine configuration",503)}
  try{
    const reader=req.body?.getReader();if(!reader)return failure("JSON body required",400);
    const chunks:Uint8Array[]=[];let size=0;
    while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>maxBytes){await reader.cancel();return failure("Body too large",413)}chunks.push(value)}
    const bytes=new Uint8Array(size);let offset=0;for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length}
    const response=await fetch(new URL(paths[operation],base),{method:"POST",headers:{"Content-Type":"application/json","X-OpenCostLab-Token":token},body:bytes,cache:"no-store",redirect:"error",signal:AbortSignal.timeout(15000)});
    if(response.status>=500)return failure("Cost engine unavailable; check local logs.",502);
    return new NextResponse(response.body,{status:response.status,headers:{"Content-Type":operation==="export"&&response.ok?"text/csv; charset=utf-8":"application/json","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});
  }catch{return failure("Local cost engine unavailable or timed out.",502)}
}
