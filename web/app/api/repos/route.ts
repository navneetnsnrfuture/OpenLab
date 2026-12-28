import {NextRequest,NextResponse} from "next/server";
import {getMetadata,validRepo,validSearch,searchRepositories} from "../../../lib/repo-explorer.mjs";
const allowed=(process.env.OCL_WEB_ORIGINS||"http://127.0.0.1:3000,http://localhost:3000").split(",").map(s=>s.trim());
const cache=new Map<string,{until:number;value:unknown}>();
let calls=0,windowStart=Date.now();
const bad=(error:string,status:number)=>NextResponse.json({error},{status,headers:{"Cache-Control":"no-store"}});
export async function POST(req:NextRequest){
 const origin=req.headers.get("origin");
 if(!origin||!allowed.includes(origin)||req.headers.get("host")!==new URL(origin).host||req.headers.get("x-opencostlab-request")!=="1"||req.headers.get("sec-fetch-site")==="cross-site")return bad("Origin not allowed",403);
 if((req.headers.get("content-type")||"").split(";")[0]!=="application/json")return bad("JSON required",415);
 // Small streamed bound before parsing; no credentials or arbitrary URLs.
 const reader=req.body?.getReader();if(!reader)return bad("Missing body",400);
 let size=0;const chunks:Uint8Array[]=[];while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>4096){await reader.cancel();return bad("Body too large",413)}chunks.push(value)}
 let body:unknown;try{const bytes=new Uint8Array(size);let i=0;for(const c of chunks){bytes.set(c,i);i+=c.length}body=JSON.parse(new TextDecoder().decode(bytes))}catch{return bad("Invalid JSON",400)}
 if(body&&typeof body==="object"&&"search" in body){
  if(!validSearch(body.search))return bad("Use a short keyword, optional GitHub topic, valid sort, and page 1–3.",400);
  const key="search:"+JSON.stringify(body.search);const now=Date.now();const hit=cache.get(key);if(hit&&hit.until>now)return NextResponse.json(hit.value,{headers:{"Cache-Control":"no-store"}});
  if(now-windowStart>=60000){calls=0;windowStart=now}if(calls>=15)return bad("Local lookup limit reached; retry later.",429);calls++;
  const value=await searchRepositories(body.search);if(value.status==="ok"){if(cache.size>=100)cache.delete(cache.keys().next().value!);cache.set(key,{until:Date.now()+15*60000,value})}
  return NextResponse.json(value,{headers:{"Cache-Control":"no-store"}});
 }
 if(!body||typeof body!=="object"||!("repos" in body)||!Array.isArray(body.repos)||body.repos.length<1||body.repos.length>5||!body.repos.every(validRepo))return bad("Enter 1–5 GitHub public owner/repo names",400);
 const names=Array.from(new Set(body.repos as string[]));const now=Date.now();if(now-windowStart>=60000){calls=0;windowStart=now}
 const fresh=names.filter(name=>(cache.get(name.toLowerCase())?.until??0)<=now);if(calls+fresh.length>15)return bad("Local lookup limit reached; retry later.",429);
 calls+=fresh.length;
 const results=await Promise.all(names.map(async name=>{const key=name.toLowerCase();const hit=cache.get(key);if(hit&&hit.until>now)return hit.value;
 const value=await getMetadata(name);if(value.status==="ok"){if(cache.size>=100)cache.delete(cache.keys().next().value!);cache.set(key,{until:Date.now()+15*60000,value})}return value;}));
 return NextResponse.json({results},{headers:{"Cache-Control":"no-store"}});
}
