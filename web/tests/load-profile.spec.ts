import {test,expect} from "@playwright/test";
test("measure clean initial workspace JavaScript and advanced route load",async({page},testInfo)=>{
 const scripts=new Map<string,Buffer>(),pending=new Set<Promise<void>>();
 page.on("response",r=>{const u=new URL(r.url());if(!u.pathname.startsWith("/_next/static/chunks/")||!u.pathname.endsWith(".js")||r.status()!==200)return;const p=r.body().then(b=>{scripts.set(u.pathname,b)}).catch(()=>{}).finally(()=>pending.delete(p));pending.add(p)});
 await page.goto("/");await expect(page.getByRole("heading",{name:"Build my project."})).toBeVisible();await page.waitForLoadState("networkidle");await Promise.all([...pending]);
 const measure=()=>({js_responses:scripts.size,decoded_js_bytes:[...scripts.values()].reduce((n,b)=>n+b.length,0),metadata_code:[...scripts.values()].some(b=>b.includes("Inspect database metadata.")),price_code:[...scripts.values()].some(b=>b.includes("Review a public rate source."))});
 const first=measure();
 const mobile=page.getByLabel("Workspace section");if(await mobile.isVisible())await mobile.selectOption("Database metadata");else await page.getByRole("navigation").getByRole("button",{name:"Database metadata",exact:true}).click();
 await expect(page.getByRole("heading",{name:"Inspect database metadata."})).toBeVisible();await page.waitForLoadState("networkidle");await Promise.all([...pending]);const after=measure();
 console.log("OPENLAB_LOAD_PROFILE "+JSON.stringify({project:testInfo.project.name,first,after}));
 expect(first.metadata_code).toBe(false);expect(first.price_code).toBe(false);expect(after.js_responses).toBeGreaterThan(first.js_responses);expect(first.js_responses).toBeGreaterThan(0);expect(first.decoded_js_bytes).toBeGreaterThan(0);expect(after.metadata_code).toBe(true);
});
