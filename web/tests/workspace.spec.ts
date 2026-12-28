import {test,expect} from "@playwright/test";
test("local dashboard guide comparison, calculator, billing, scenarios and advisor",async({page},testInfo)=>{
 await page.goto("/");await expect(page.getByRole("heading",{name:"One platform. Every cloud. Lower costs."})).toBeVisible();
 await page.screenshot({path:testInfo.outputPath("overview.png"),fullPage:true});
 const open=async(name:string)=>page.getByRole("navigation").getByRole("button",{name,exact:true}).click();
 await open("Technology guides");await page.getByLabel("Search technologies").fill("PostgreSQL");await expect(page.getByRole("heading",{name:"PostgreSQL",exact:true})).toBeVisible();await page.screenshot({path:testInfo.outputPath("guides.png"),fullPage:true});
 await open("Compare");await page.getByLabel("First technology").selectOption("SQLite");await page.getByLabel("Second technology").selectOption("MongoDB");await expect(page.getByRole("heading",{name:"MongoDB",exact:true})).toBeVisible();
 await open("Cost calculator");await page.getByLabel("Currency (ISO, e.g. USD)").fill("USD");await page.getByLabel("Active users (optional)").fill("2");await page.getByLabel("Monthly revenue").fill("15");await page.getByLabel("Resource / service").fill("Synthetic test only");await page.getByLabel("Quantity").fill("100");await page.getByLabel("Unit (hours, GB etc.)").fill("hours");await page.getByLabel("Unit price").fill("0.10");await page.getByLabel("Region").fill("fixture-region");await page.getByLabel("Rate checked date").fill("2026-01-01");await page.getByLabel("Official source URL").fill("https://aws.amazon.com/pricing/");
 await page.getByRole("button",{name:"Calculate estimate"}).click();await expect(page.getByText("USD 10",{exact:false}).last()).toBeVisible();await page.screenshot({path:testInfo.outputPath("calculator-fixture.png"),fullPage:true});
 const dl=page.waitForEvent("download");await page.getByRole("button",{name:"Export JSON"}).click();expect((await dl).suggestedFilename()).toBe("opencostlab-estimate.json");
 await open("Billing import");await page.getByLabel("Or paste CSV").fill("date,provider,service,resource_id,region,currency,cost\n2026-01-01,Fixture,Test,synthetic,fixture,USD,1.25\n2026-01-01,Fixture,Test,synthetic,fixture,EUR,2.50\n");await page.getByRole("button",{name:"Import and validate bill"}).click();await expect(page.getByRole("heading",{name:"2 imported records"})).toBeVisible();await expect(page.getByText("EUR total")).toBeVisible();await expect(page.getByText("USD total")).toBeVisible();await page.screenshot({path:testInfo.outputPath("billing-fixture.png"),fullPage:true});
 const csv=page.waitForEvent("download");await page.getByRole("button",{name:"Export safe CSV"}).click();expect((await csv).suggestedFilename()).toBe("opencostlab-billing.csv");
 await open("Scenarios");await page.getByLabel("Fixed monthly costs").fill("10");await page.getByLabel("Current variable monthly costs").fill("20");await page.getByLabel("Current monthly runtime hours").fill("100");await page.getByLabel("Proposed monthly runtime hours").fill("50");await page.getByRole("button",{name:"Model scenario"}).click();await expect(page.getByRole("heading",{name:"Estimated comparison"})).toBeVisible();await expect(page.getByText("USD 20",{exact:false})).toBeVisible();
 await open("Optimization");await page.getByLabel("Monthly resource cost").fill("100");await page.getByLabel("Monthly runtime hours").fill("730");await page.getByLabel("Observed CPU average %").fill("8");await page.getByLabel("Observed CPU peak %").fill("25");await page.getByLabel("Observed RAM average %").fill("15");await page.getByLabel("Observed RAM peak %").fill("35");await page.getByRole("button",{name:"Review utilization"}).click();await expect(page.getByRole("heading",{name:"Review suggestions"})).toBeVisible();
 await open("Architecture");await page.getByLabel("Monthly budget").fill("25");await page.getByRole("button",{name:"Suggest architecture"}).click();await expect(page.getByRole("heading",{name:"Review suggestions"})).toBeVisible();await page.screenshot({path:testInfo.outputPath("architecture.png"),fullPage:true});
 await open("Repo Explorer");await expect(page.getByRole("heading",{name:"GitHub Repo Explorer"})).toBeVisible();await page.getByLabel("Public owner/repo list").fill("https://evil.invalid/a/b");await page.getByRole("button",{name:"Fetch real GitHub metadata"}).click();await expect(page.getByRole("alert")).toContainText("one to five");
 await page.getByLabel("Public owner/repo list").fill("fastapi/fastapi");await page.route("**/api/repos",r=>r.fulfill({json:{results:[{requested:"fastapi/fastapi",status:"error",message:"Synthetic test: GitHub rate limited"}]}}));await page.getByRole("button",{name:"Fetch real GitHub metadata"}).click();await expect(page.getByText("Synthetic test: GitHub rate limited")).toBeVisible();await page.unroute("**/api/repos");await page.screenshot({path:testInfo.outputPath("repo-explorer-fixture.png"),fullPage:true});
 await open("Overview");await expect(page.getByText("2",{exact:true})).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+2)).toBeTruthy();
});
test("proxy rejects cross-site requests, arbitrary upstreams, invalid bodies",async({request})=>{
 const base="/api/cost/calculate";expect((await request.post(base,{data:{}})).status()).toBe(403);
 const headers={origin:"http://127.0.0.1:3000","X-OpenCostLab-Request":"1","Content-Type":"application/json"};
 expect((await request.post(base,{headers:{...headers,origin:"https://evil.invalid"},data:{}})).status()).toBe(403);
 expect((await request.post("/api/cost/other",{headers,data:{}})).status()).toBe(404);
 expect((await request.post(base,{headers,data:{currency:"USD",lines:[]}})).status()).toBe(422);
 expect((await request.post("/api/repos",{headers,data:{repos:["http://169.254.169.254/a"]}})).status()).toBe(400);
});

test("public GitHub metadata lookup through actual local route",async({page},testInfo)=>{
 await page.goto("/");await page.getByRole("navigation").getByRole("button",{name:"Repo Explorer",exact:true}).click();
 await page.getByLabel("Public owner/repo list").fill("fastapi/fastapi");
 const response=page.waitForResponse(r=>r.url().endsWith("/api/repos")&&r.request().method()==="POST");
 await page.getByRole("button",{name:"Fetch real GitHub metadata"}).click();
 const res=await response;const body=await res.json();expect(res.ok()).toBeTruthy();expect(body.results).toHaveLength(1);
 const result=body.results[0];
 if(result.status==="ok"){expect(result.working_status).toBe("Not tested");expect(Number.isSafeInteger(result.stars)).toBeTruthy();await expect(page.getByText("Not tested",{exact:true})).toBeVisible();console.log("Public GitHub metadata verified",JSON.stringify(result));}
 else{await expect(page.getByText(result.message,{exact:true})).toBeVisible();console.log("External GitHub unavailable; honest UI fallback verified",result.message);}
 await page.screenshot({path:testInfo.outputPath("repo-explorer-live-response.png"),fullPage:true});
});
