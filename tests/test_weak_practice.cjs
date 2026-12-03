/* Real local server, synthetic learner; no paid provider or production records. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs");
const {chromium}=require("playwright");
const base=process.env.LEXI_BASE_URL||"http://localhost:18560";
assert.ok(["localhost","127.0.0.1"].includes(new URL(base).hostname));
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
  const page=await browser.newPage({viewport:{width:390,height:844}}),errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.setDefaultTimeout(15000);
  const read=()=>page.evaluate(()=>fetch("/greek/api/weak?lang=en").then(r=>r.json()));
  const waitPost=action=>page.waitForResponse(r=>r.url().endsWith("/api/weak")&&r.request().method()==="POST"&&r.request().postDataJSON()?.action===action);
  const home=page.locator("#weak-map"),play=page.locator("#weak-play");
  async function skills(values){
    for(const value of await home.locator('input[name="weak-skill"]').evaluateAll(xs=>xs.map(x=>x.value))){
      const input=home.locator(`input[name="weak-skill"][value="${value}"]`),checked=values.includes(value);
      if(await input.isChecked()===checked)continue;
      const saved=waitPost("skills");await input.setChecked(checked);assert.equal((await saved).status(),200);
      await page.waitForFunction(()=>!document.querySelector('#weak-map input[name="weak-skill"]')?.disabled);
    }
  }
  const skill=value=>skills([value]);
  async function scope(value){
    const picker=home.locator(".chapter-picker");await picker.locator('input[type="text"]').fill(value);
    const saved=waitPost("scope");await picker.locator('button[type="submit"]').click();assert.equal((await saved).status(),200);
    await page.waitForFunction(()=>!document.querySelector('#weak-map .chapter-picker button[type="submit"]')?.disabled);
  }
  async function start(){await home.locator(".lesson-resume .primary").click();await play.locator(".lesson-answer-form:visible,.lesson-feedback:visible").waitFor();}
  async function back(){await play.locator(".lesson-play-top button").click();await home.waitFor({state:"visible"});await page.waitForFunction(()=>!document.querySelector('#weak-map input[name="weak-skill"]')?.disabled);}
  async function answer(){await play.locator('input[type="radio"]').first().check();const saved=waitPost("answer");await play.locator('.lesson-answer-form button[type="submit"]').click();assert.equal((await saved).status(),200);await play.locator(".lesson-next").waitFor();}
  try{
    await page.goto(base+"/greek/");await page.locator("#auth-gate").waitFor({state:"visible"});
    await page.locator("#auth-lang").selectOption("en");await page.locator("#auth-name").fill("Skills "+Date.now().toString(36));
    await page.locator("#auth-submit").click();await page.locator("#auth-enter").click();await page.locator("#board-map .chapter-picker").waitFor();
    assert.deepEqual(await page.locator(".tabs > button").evaluateAll(xs=>xs.map(x=>x.dataset.page)),["board","tracks","weak","exam"]);
    await page.locator('.tabs > button[data-page="weak"]').click();await home.locator(".weak-skills").waitFor();
    assert.equal(new URL(page.url()).hash,"#weak","navigation URL names the visible section");
    assert.equal(await home.locator(".chapter-picker").count(),0,"skill comes first");
    assert.equal(await home.locator('input[name="weak-skill"][type="checkbox"]').count(),6);
    await skills(["words","dialogue"]);await scope("1,3,6");
    assert.deepEqual((await read()).selectedSkills,["words","dialogue"]);
    await page.reload();await home.waitFor({state:"visible"});
    await page.waitForFunction(()=>!document.querySelector('.site').inert&&!document.querySelector('#weak-map input[name="weak-skill"]')?.disabled);
    assert.deepEqual(await home.locator('input[name="weak-skill"]:checked').evaluateAll(xs=>xs.map(x=>x.value)),["words","dialogue"]);
    await start();assert.equal((await read()).lesson.question.practiceSkill,"words");
    await answer();await play.locator(".lesson-next").click();
    await play.locator(".lesson-answer-form").waitFor();assert.equal((await read()).lesson.question.practiceSkill,"dialogue");
    const mixedRun=(await read()).lesson.runId;
    await answer();const mixedReceipt=(await read()).lastReceipt.requestId;await back();
    await skill("grammar");await skills(["words","dialogue"]);
    assert.equal((await read()).lesson.runId,mixedRun);assert.equal((await read()).lastReceipt.requestId,mixedReceipt);
    await skills([]);assert.equal(await home.locator(".chapter-picker").count(),0);
    assert.equal((await read()).poolSize,0);
    await skills(["reading","words","listening"]);await scope("3");
    assert.deepEqual((await read()).unavailableSkills,["listening"]);
    await home.locator(".weak-unavailable").waitFor();assert.ok((await read()).poolSize>0);
    await skills([]);
    assert.equal(await home.locator('input[value="speech"]').count(),0,"disabled AI has no speech entry");
    await skill("words");await scope("1,3,6");await start();await answer();
    const saved=await read(),run=saved.lesson.runId,receipt=saved.lastReceipt.requestId;
    await back();await skill("grammar");await scope("6");await start();await back();
    await skill("words");await scope("1,3,6");assert.equal((await read()).lesson.runId,run);
    await start();assert.equal((await read()).lastReceipt.requestId,receipt);
    // Returning to setup while the acknowledgement response is delayed must
    // not let the response reopen the question or lose the saved position.
    let releaseAck,ackHeld;
    const ackGate=new Promise(resolve=>{releaseAck=resolve;});
    const ackReady=new Promise(resolve=>{ackHeld=resolve;});
    await page.route('**/api/weak',async route=>{
      if(route.request().postDataJSON()?.action!=="ack_feedback")return route.continue();
      const response=await route.fetch();ackHeld();await ackGate;await route.fulfill({response});
    });
    await play.locator(".lesson-next").click();await ackReady;
    await play.locator(".lesson-play-top button").click();await home.waitFor({state:"visible"});
    releaseAck();await page.waitForFunction(()=>!document.querySelector('#weak-map input[name="weak-skill"]')?.disabled);
    await home.waitFor({state:"visible"});assert.equal((await read()).lastReceipt,null);
    await page.unroute('**/api/weak');
    // Keep navigation inert until old-session recovery has finished; a fast
    // tab click must not be overwritten by a late startup redirect.
    let releaseStartup,startupHeld;
    const startupGate=new Promise(resolve=>{releaseStartup=resolve;});
    const startupReady=new Promise(resolve=>{startupHeld=resolve;});
    await page.route('**/api/session',async route=>{
      if(route.request().method()!=="GET")return route.continue();
      const response=await route.fetch();startupHeld();await startupGate;await route.fulfill({response});
    });
    await page.reload();await startupReady;
    assert.equal(await page.locator('.site').evaluate(el=>el.inert),true,"startup recovery keeps navigation inert");
    releaseStartup();await page.waitForFunction(()=>!document.querySelector('.site').inert);
    await page.unroute('**/api/session');
    await page.locator('.tabs > button[data-page="weak"]').click();await home.locator(".weak-skills").waitFor();
    assert.equal((await read()).lesson.runId,run,"reload preserves run");
    await skills(["words","grammar","dialogue"]);
    for(const width of [320,390,1280])for(const locale of ["ru","en","zh","ar","es","pt"]){
      await page.setViewportSize({width,height:900});await page.locator("#lang").selectOption(locale);
      await page.waitForFunction(l=>document.documentElement.lang===l&&document.querySelector('#weak-map h1')?.textContent===window.LexiUI.t("weakPoints"),locale);
      await page.waitForFunction(()=>!document.querySelector('#weak-map input[name="weak-skill"]')?.disabled);
      assert.equal(await home.locator('input[name="weak-skill"]:checked').count(),3);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`${locale} ${width} overflow`);
      assert.ok(await home.locator(".weak-skills").evaluate(el=>el.getBoundingClientRect().bottom<=document.querySelector('#weak-map .chapter-picker').getBoundingClientRect().top));
      if(process.env.LEXI_ARTIFACT_DIR&&((width===320&&["ru","ar"].includes(locale))||(width===1280&&locale==="en"))){
        fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});await page.screenshot({path:process.env.LEXI_ARTIFACT_DIR+`/weak-${locale}-${width}.png`});
      }
    }
    let releaseLocale,localeHeld;
    const localeGate=new Promise(resolve=>{releaseLocale=resolve;});
    const localeReady=new Promise(resolve=>{localeHeld=resolve;});
    await page.route('**/api/weak?lang=en',async route=>{
      const response=await route.fetch();localeHeld();await localeGate;await route.fulfill({response});
    });
    await page.locator("#lang").selectOption("en");await localeReady;
    assert.equal(await home.locator('input[name="weak-skill"]').first().isDisabled(),true,"locale refresh cannot silently discard a skill change");
    assert.equal(await home.locator('.chapter-picker button[type="submit"]').isDisabled(),true);
    releaseLocale();await page.waitForFunction(()=>!document.querySelector('#weak-map input[name="weak-skill"]')?.disabled);
    await page.unroute('**/api/weak?lang=en');
    await skill("reading");await scope("3");
    assert.equal((await read()).poolSize,4);await start();
    const chapterReading=(await read()).lesson.question;
    assert.equal(chapterReading.readingSource,"chapter");assert.equal(chapterReading.chapter,3);
    assert.deepEqual(chapterReading.requiredChapters,[3]);
    assert.equal(await play.locator(".weak-reading-texts article").count(),1);
    assert.equal(await play.locator(".weak-reading-texts article p").innerText(),chapterReading.passages[0].text);
    await answer();await back();
    await scope("1–10");assert.equal((await read()).poolSize,160,"40 chapter questions plus 120 legacy questions");
    await start();const cumulativeReading=(await read()).lesson.question;
    const passageCount=cumulativeReading.readingSource==="chapter"?1:6;
    assert.equal(await play.locator(".weak-reading-texts article").count(),passageCount);
    assert.deepEqual(await play.locator(".weak-reading-texts article p").allInnerTexts(),cumulativeReading.passages.map(p=>p.text));
    assert.ok(cumulativeReading.passages.every(p=>p.text.trim().length>60),"connected passages, not word substitution");
    await answer();await back();
    await skill("listening");assert.equal((await read()).poolSize,0,"offline audio never turns into reading");
    await scope("");assert.equal(await home.locator(".lesson-resume .primary").count(),0);
    await page.locator('.tabs > button[data-page="tracks"]').click();await page.locator("#track-content").waitFor({state:"visible"});
    await page.waitForFunction(()=>document.querySelector("#track-content")?.innerText.length>10);
    await page.locator('[data-direction="culture"]').click();await page.locator("#culture-view").waitFor({state:"visible"});assert.equal(new URL(page.url()).hash,"#culture");
    await page.locator('[data-direction="greek"]').click();await page.locator('.tabs > button[data-page="exam"]').click();await page.locator("#exam-view").waitFor({state:"visible"});
    for(const route of ["practice","classic","life","route","periptero","likes"]){
      await page.goto(base+"/greek/?page="+route);await home.waitFor({state:"visible"});
      await home.locator(".weak-skills").waitFor();
      assert.equal(await page.locator("#practice-view").isVisible(),false);assert.equal(await page.locator("#life-view").isVisible(),false);
    }
    // Both renderers can remain in the DOM; IDs and labels must stay unique.
    const duplicates=await page.evaluate(()=>{const ids=[...document.querySelectorAll("[id]")].map(x=>x.id);return ids.filter((id,i)=>ids.indexOf(id)!==i);});
    assert.deepEqual(duplicates,[]);assert.deepEqual(errors,[]);
    console.log("PASS Weak Points: real grading, multiple skills, mixed rotation, legacy/mixed receipt recovery, empty/partial selection, scope/receipt/reload, connected reading, empty pools, six locales/RTL/mobile, Flashcards/Exams/Culture and legacy routing.");
  }catch(error){if(process.env.LEXI_ARTIFACT_DIR)await page.screenshot({path:process.env.LEXI_ARTIFACT_DIR+"/weak-failure.png",fullPage:true});throw error;}
  finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
