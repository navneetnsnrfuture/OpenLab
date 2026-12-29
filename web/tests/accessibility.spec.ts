import {test,expect,type Page,type Locator,type TestInfo} from "@playwright/test";

// Focused 320 CSS px Chromium smoke; not WCAG conformance, screen-reader,
// assistive technology, zoom/OS text scaling, target-size or all-route certification.
test.setTimeout(90000);
async function start(page:Page){
 await page.setViewportSize({width:320,height:720});
 await page.route("**/*",route=>{
  const url=new URL(route.request().url());
  return ["127.0.0.1","localhost"].includes(url.hostname)||url.protocol==="data:"||url.protocol==="blob:"?route.continue():route.abort();
 });
 await page.goto("/");
 await expect(page.getByRole("heading",{name:"Build my project."})).toBeVisible();
 await page.evaluate(()=>document.fonts.ready);
 expect(await page.evaluate(()=>window.innerWidth)).toBe(320);
 await expect(page.getByRole("main")).toHaveCount(1);
 await expect(page.getByLabel("Workspace section")).toBeVisible();
 await expect(page.getByRole("navigation",{name:"Mobile quick navigation"})).toBeVisible();
}
async function open(page:Page,section:string,heading:RegExp|string){
 await page.getByLabel("Workspace section").selectOption(section);
 await expect(page.getByRole("heading",{name:heading,level:1})).toBeVisible();
 await expect(page.getByLabel("Workspace section")).toHaveValue(section);
 await page.evaluate(()=>document.fonts.ready);
}
async function layout(page:Page,label:string,testInfo:TestInfo){
 const report=await page.evaluate(()=>{
  const width=document.documentElement.clientWidth;
  const rootWidth=document.documentElement.scrollWidth,bodyWidth=document.body.scrollWidth;
  const outliers=Array.from(document.querySelectorAll("main *, .sidebar *")).filter(e=>{
   const r=e.getBoundingClientRect(),s=getComputedStyle(e);
   return s.display!=="none"&&s.visibility!=="hidden"&&r.width>0&&r.right>width+1&&!e.closest(".scroll-table");
  }).slice(0,8).map(e=>({tag:e.tagName,cls:e.getAttribute("class")||"",right:Math.round(e.getBoundingClientRect().right)}));
  return {width,rootWidth,bodyWidth,outliers};
 });
 await testInfo.attach(label+"-layout",{body:JSON.stringify(report,null,2),contentType:"application/json"});
 expect.soft(report.rootWidth,label+" document overflow: "+JSON.stringify(report)).toBeLessThanOrEqual(report.width+1);
 expect.soft(report.bodyWidth,label+" body overflow: "+JSON.stringify(report)).toBeLessThanOrEqual(report.width+1);
 expect.soft(report.outliers,label+" non-scroll-table overflow: "+JSON.stringify(report)).toEqual([]);
}
async function names(page:Page,label:string){
 const controls=page.getByRole("main").locator("input:not([type=hidden]), textarea, select, button, a[href], summary");
 for(let i=0;i<await controls.count();i++){
  const element=controls.nth(i);
  if(await element.isVisible()){
   const tag=await element.evaluate(e=>e.tagName);
   await expect.soft(element,label+" visible "+tag+" #"+(i+1)+" must have an accessible name").toHaveAccessibleName(/\S/,{timeout:1500});
  }
 }
}
async function contrast(element:Locator){
 // Sample opaque solid-color text/background only; no gradients/images,
 // overlays, interaction states or anti-aliased pixel/visual validation.
 // WCAG normal-text conservative sample threshold: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
 return element.evaluate(el=>{
  const rgba=(s:string)=>{const m=/^rgba?\((\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?)(?:,\s*(\d+(?:\.\d+)?))?\)$/.exec(s);return m?[Number(m[1]),Number(m[2]),Number(m[3]),m[4]===undefined?1:Number(m[4])]:null;};
  const fg=rgba(getComputedStyle(el).color);if(!fg||fg[3]!==1)return null;
  let bg:number[]|null=null;
  for(let node=el as Element|null;node;node=node.parentElement){
   const style=getComputedStyle(node),c=rgba(style.backgroundColor);
   if(style.backgroundImage!=="none"||style.opacity!=="1"||!c)return null;
   if(c[3]===1){bg=c;break;}
   if(c[3]!==0)return null;
  }
  if(!bg)return null;
  const luminance=(c:number[])=>{
   const linear=c.slice(0,3).map(x=>x/255).map(s=>s<=0.04045?s/12.92:Math.pow((s+0.055)/1.055,2.4));
   return 0.2126*linear[0]+0.7152*linear[1]+0.0722*linear[2];
  };
  const a=luminance(fg),b=luminance(bg);return {ratio:(Math.max(a,b)+0.05)/(Math.min(a,b)+0.05),foreground:fg,background:bg};
 });
}
async function contrastSamples(page:Page,theme:string,testInfo:TestInfo){
 const samples=[
  ["wizard body copy",page.locator("main header.hero p")],
  ["search label",page.locator(".global-search label")],
  ["calculate button",page.getByRole("button",{name:"Calculate project plan"})],
  ["project currency input",page.getByLabel("Currency",{exact:true}).first()]
 ] as const;
 for(const [label,element] of samples){
  const measured=await contrast(element);
  await testInfo.attach(theme+"-"+label+"-contrast",{body:JSON.stringify(measured),contentType:"application/json"});
  expect.soft(measured,theme+" "+label+" sample must use opaque solid colors").not.toBeNull();
  if(measured)expect.soft(measured.ratio,theme+" "+label+" sampled contrast").toBeGreaterThanOrEqual(4.5);
 }
}
test("320px fresh light theme, dark theme, keyboard skip link and sampled contrast",async({page},testInfo)=>{
 await start(page);
 const app=page.locator(".app");
 await expect(app).toHaveAttribute("data-theme","light");
 await expect(app).toHaveCSS("background-color","rgb(255, 255, 255)");
 const skip=page.getByRole("link",{name:"Skip to content"});
 await page.keyboard.press("Tab");
 await expect(skip).toBeFocused();
 const box=await skip.boundingBox();
 expect(box).not.toBeNull();expect(box!.x).toBeGreaterThanOrEqual(0);expect(box!.x+box!.width).toBeLessThanOrEqual(320);
 await expect(skip).toHaveCSS("outline-style","solid");
 await page.screenshot({path:testInfo.outputPath("light-keyboard-skip-320.png")});
 await page.keyboard.press("Enter");
 await expect(page).toHaveURL(/#content$/);
 // Fragment navigation must place next sequential focus in main, not the sidebar.
 await page.keyboard.press("Tab");
 await expect(page.getByRole("main").locator(":focus")).toHaveCount(1);
 await layout(page,"wizard-light",testInfo);
 await contrastSamples(page,"light",testInfo);
 await page.getByRole("button",{name:"Toggle light or dark theme"}).click();
 await expect(app).toHaveAttribute("data-theme","dark");
 await expect(app).toHaveCSS("background-color","rgb(16, 16, 16)");
 await layout(page,"wizard-dark",testInfo);
 await contrastSamples(page,"dark",testInfo);
 await page.evaluate(()=>window.scrollTo(0,0));
 await page.screenshot({path:testInfo.outputPath("dark-wizard-320.png")});
 await page.getByRole("button",{name:"Toggle light or dark theme"}).click();
 await expect(app).toHaveAttribute("data-theme","light");
});
test("320px wizard, Cloud Learning, project workspace and status/navigation smoke",async({page},testInfo)=>{
 await start(page);
 const nav=page.getByRole("navigation",{name:"Mobile quick navigation"});
 await expect(nav.getByRole("button",{name:"Build",exact:true})).toHaveAttribute("aria-current","page");
 for(const label of ["Project type","Expected active users/month","Target region","Monthly budget (optional)","Requests per user/month"])
  await expect(page.getByLabel(label)).toBeVisible();
 await names(page,"wizard");
 await page.getByRole("button",{name:"Calculate project plan"}).click();
 await expect(page.getByRole("main").getByRole("alert")).toContainText(/\S/);
 await layout(page,"wizard-invalid",testInfo);
 await nav.getByRole("button",{name:"Learn",exact:true}).click();
 await expect(page.getByRole("heading",{name:"Understand and use your cloud"})).toBeVisible();
 await expect(nav.getByRole("button",{name:"Learn",exact:true})).toHaveAttribute("aria-current","page");
 await expect(page.getByLabel("Search provider or service")).toBeVisible();
 await expect(page.getByLabel("Provider walkthrough")).toBeVisible();
 await page.getByLabel("Learning mode").selectOption("advanced");
 await expect(page.getByLabel("Learning mode")).toHaveValue("advanced");
 await layout(page,"cloud-learning-advanced",testInfo);
 await names(page,"cloud-learning");
 await page.evaluate(()=>window.scrollTo(0,0));
 await page.screenshot({path:testInfo.outputPath("cloud-learning-320.png")});
 await nav.getByRole("button",{name:"Tools",exact:true}).click();
 await expect(page.getByLabel("Workspace section")).toBeFocused();
 await open(page,"Projects","Organize your builds.");
 await expect(page.getByLabel("Project name (generic)")).toBeVisible();
 await page.getByLabel("Project name (generic)").fill("Synthetic mobile project");
 await page.getByRole("button",{name:"Create session project"}).click();
 await expect(page.getByRole("status").filter({hasText:"Project created in this session."})).toBeVisible();
 await expect(page.getByRole("heading",{name:"Review project plan"})).toBeVisible();
 await expect(page.getByLabel("Task 1 status")).toBeVisible();
 await page.getByLabel("Task 1 status").selectOption("done");
 await page.getByRole("button",{name:"Save project changes"}).click();
 await expect(page.getByRole("status").filter({hasText:"Saved in session."})).toBeVisible();
 await layout(page,"projects-created",testInfo);await names(page,"projects-created");
 await page.evaluate(()=>window.scrollTo(0,document.documentElement.scrollHeight));
 const footer=await page.locator("main footer").boundingBox(),navBox=await nav.boundingBox();
 expect.soft(footer).not.toBeNull();expect.soft(navBox).not.toBeNull();
 if(footer&&navBox)expect.soft(footer.y+footer.height,"footer not obscured by fixed quick navigation").toBeLessThanOrEqual(navBox.y+1);
 await page.screenshot({path:testInfo.outputPath("project-footer-320.png")});
});
test("320px database metadata table, invalid report and other key route states",async({page},testInfo)=>{
 await start(page);
 await open(page,"Database metadata","Inspect database metadata.");
 await expect(page.getByLabel("Choose metadata JSON file")).toBeVisible();
 await page.getByLabel("Sanitized metadata JSON").fill('{"raw":true}');
 await page.getByRole("button",{name:"Review database metadata"}).click();
 await expect(page.getByRole("main").getByRole("alert")).toContainText("Unsupported or unsafe");
 await layout(page,"metadata-invalid",testInfo);
 const fixture={"version":1,"mode":"local_metadata_only","schema":"app","tables":[{"name":"orders","columns":[{"name":"synthetic_long_column_name_for_mobile_table_abcdefghijklmnopqrstuvwxyz","ordinal":1,"type":"int8","type_schema":"pg_catalog","nullable":false,"generated":false}],"indexes":[{"name":"orders_pkey","unique":true,"primary":true,"valid":true,"partial":false,"keys":[{"column":"synthetic_long_column_name_for_mobile_table_abcdefghijklmnopqrstuvwxyz","expression":false,"included":false}]}],"foreign_keys":[]}],"limitations":["Synthetic fixture"]};
 await page.getByLabel("Sanitized metadata JSON").fill(JSON.stringify(fixture));
 await page.getByRole("button",{name:"Review database metadata"}).click();
 await expect(page.getByRole("heading",{name:"PostgreSQL metadata report"})).toBeVisible();
 await page.getByText("orders · 1 columns / 1 indexes / 0 FK entries").click();
 await expect(page.getByRole("cell",{name:"orders_pkey",exact:true})).toBeVisible();
 await expect(page.getByLabel("Filter table, collection or column")).toBeVisible();
 await layout(page,"metadata-table",testInfo);await names(page,"metadata-table");
 await page.getByRole("cell",{name:"orders_pkey",exact:true}).scrollIntoViewIfNeeded();
 await page.screenshot({path:testInfo.outputPath("metadata-open-320.png")});
 const routes:[string,RegExp|string][]=[
  ["Stack review","Understand your project's stack."],
  ["Overview",/One Platform\. Every Cloud\. Endless Possibilities\./],
  ["Cost calculator",/cost calculator|estimate/i],
  ["Developer tools","Work with everyday data."],
  ["IaC plan review","Review infrastructure changes."]
 ];
 for(const [section,heading] of routes){
  await open(page,section,heading);
  await layout(page,section,testInfo);
  await names(page,section);
 }
});
