/* Isolated browser checks; no accounts, provider calls or real billing data. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),http=require("node:http"),path=require("node:path");
const {chromium}=require("playwright"),root=path.resolve(__dirname,"..");
const fixture={visible:true,accountKey:"fixture-a",asOf:"2026-11-29T12:00:00Z",
  day:{remainingPercent:95.08,usedPercent:4.92,reservedPercent:1,hasReservations:true},
  month:{remainingPercent:98.5},requests:{remainingPercent:55},
  grant:{state:"active",remainingPercent:99.08,usedPercent:0.92,hasReservations:false,
    endsAt:"2026-12-27T20:01:31Z",checkedAt:"2026-11-29T11:00:00Z",reconciliationStale:false}};
const html=`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/styles.css"><select id="lang"><option>ru</option><option>en</option><option>zh</option><option>ar</option><option>es</option><option>pt</option></select>
<aside id="ai-budget" class="ai-budget" hidden></aside><main><h1>Λέξη</h1></main>
<script>window.owner='fixture-a';window.signedIn=true;window.reconciles=0;
window.LexiApp={accountKey:()=>window.owner,loggedIn:()=>window.signedIn,currentLang:()=>document.querySelector('#lang').value,
reconcileAccount:()=>window.reconciles++,api:async path=>{const r=await fetch('/api/'+path);if(!r.ok)throw Error('offline');return r.json();}};</script>
<script src="/ai_budget_ui.js"></script>`;
const server=http.createServer((req,res)=>{
  if(["/ai_budget_ui.js","/styles.css"].includes(req.url)){
    res.writeHead(200,{"Content-Type":req.url.endsWith(".js")?"application/javascript":"text/css"});res.end(fs.readFileSync(path.join(root,req.url)));return;
  }
  res.writeHead(200,{"Content-Type":"text/html; charset=utf-8"});res.end(html);
});
(async()=>{
  await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
  const browser=await chromium.launch({headless:true,args:["--no-sandbox"],...(process.env.LEXI_CHROME_CHANNEL?{channel:process.env.LEXI_CHROME_CHANNEL}:{})});
  try{
    const page=await browser.newPage(),errors=[];page.on("pageerror",e=>errors.push(e.message));
    let response=structuredClone(fixture),delayed=null,fail=false;
    await page.route("**/api/ai/budget",async route=>{
      if(delayed){const release=delayed;delayed=null;await release;}
      await route.fulfill({status:fail?503:200,contentType:"application/json",body:JSON.stringify(response)});
    });
    const base="http://127.0.0.1:"+server.address().port;
    await page.goto(base);await page.locator("#ai-budget summary").waitFor();
    assert.match(await page.locator("#ai-budget summary").innerText(),/99,08/);
    assert.match(await page.locator("#ai-budget summary").innerText(),/95,08/);
    await page.locator("#ai-budget summary").click();
    assert.match(await page.locator("#ai-budget").innerText(),/резерв/);
    assert.match(await page.locator("#ai-budget").innerText(),/UTC/);
    for(const lang of ["ru","en","zh","ar","es","pt"]){
      await page.selectOption("#lang",lang);
      await page.evaluate(l=>document.documentElement.dir=l==="ar"?"rtl":"ltr",lang);
      for(const width of [360,1280]){
        await page.setViewportSize({width,height:900});
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),lang+" fits "+width);
      }
      assert.doesNotMatch(await page.locator("#ai-budget").innerText(),/\$|USD|undefined|NaN/);
      if(process.env.LEXI_ARTIFACT_DIR&&["ru","en","ar"].includes(lang)){
        fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});
        await page.screenshot({path:path.join(process.env.LEXI_ARTIFACT_DIR,"ai-budget-"+lang+".png"),fullPage:true});
      }
    }
    await page.selectOption("#lang","en");response.grant.reconciliationStale=true;
    await page.getByRole("button",{name:"Refresh",exact:true}).click();
    await page.getByText(/over a day old/).waitFor();
    response.grant.state="expired";
    await page.getByRole("button",{name:"Refresh",exact:true}).click();
    await page.getByText(/credit period has ended/).waitFor();
    fail=true;await page.getByRole("button",{name:"Refresh",exact:true}).click();
    await page.getByText("AI limits are currently unavailable").waitFor();
    assert.doesNotMatch(await page.locator("#ai-budget summary").innerText(),/95|99/);
    fail=false;response=structuredClone(fixture);response.accountKey="fixture-b";
    await page.getByRole("button",{name:"Refresh",exact:true}).click();
    await page.waitForFunction(()=>window.reconciles===1);
    assert.equal(await page.locator("#ai-budget").isVisible(),false);
    response=structuredClone(fixture);await page.reload();await page.locator("#ai-budget summary").waitFor();
    let release;delayed=new Promise(r=>release=r);
    await page.locator("#ai-budget summary").click();
    await page.getByRole("button",{name:/Обновить/}).click();
    await page.evaluate(()=>{window.signedIn=false;document.dispatchEvent(new Event("lexi:logout"));});
    release();await page.waitForTimeout(50);
    assert.equal(await page.locator("#ai-budget").isVisible(),false);
    assert.deepEqual(errors,[]);
    console.log("PASS percentage-only allowance, six locales, mobile/RTL, stale/expired/offline states, account change and late logout response");
  }finally{await browser.close();await new Promise(resolve=>server.close(resolve));}
})().catch(error=>{console.error(error);server.close();process.exitCode=1;});
