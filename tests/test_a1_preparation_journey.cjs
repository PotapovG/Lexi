/* Real index, routes, grading, Greek keyboard and persisted progress.
 * Only for a disposable loopback app with tmpfs state and AI/exams disabled.
 * No API responses are mocked and no provider jobs are permitted.
 */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const {chromium}=require("playwright");
const baseURL=new URL(process.env.LEXI_BASE_URL||"http://127.0.0.1:18560");
assert.ok(["localhost","127.0.0.1"].includes(baseURL.hostname));
assert.equal(process.env.LEXI_A1_PREPARATION_DISPOSABLE,"1","Requires disposable synthetic canary");
assert.equal(baseURL.pathname,"/");
const base=baseURL.origin,root=path.resolve(__dirname,".."),artifactDir=process.env.LEXI_ARTIFACT_DIR;
const cards=JSON.parse(fs.readFileSync(path.join(root,"content/grammar/a1_preparation_20261209.json"),"utf8"));
const answers=new Map(cards.map(card=>[card.id,card]));
const syllabus=JSON.parse(fs.readFileSync(path.join(root,"content/a1_preparation.json"),"utf8"));
const objective=syllabus.topics.flatMap(topic=>topic.objectives).find(obj=>obj.id==="shopping_quantity");
assert.ok(objective?.cardIds?.length>=2&&objective.cardIds.every(id=>answers.has(id)),"Real new typed quantity objective");
const nickname="A1 canary "+Date.now().toString(36);
const redact=value=>String(value).replaceAll(nickname,"[synthetic account]").replace(/\b\d{8}\b/g,"[redacted code]");
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
  const context=await browser.newContext({viewport:{width:390,height:900},locale:"ru",reducedMotion:"reduce",serviceWorkers:"block"});
  const page=await context.newPage(),errors=[],blocked=[],writes=[];
  page.setDefaultTimeout(15000);page.on("pageerror",error=>errors.push(redact(error.message)));
  await context.route("**/*",async route=>{
    const request=route.request(),url=new URL(request.url());
    if(url.origin!==base){blocked.push("external request");return route.abort("blockedbyclient");}
    if(request.method()==="POST"){
      const endpoint=url.pathname.replace(/^\/greek(?=\/)/,"");
      if(endpoint.startsWith("/api/ai")||endpoint.startsWith("/api/exam")){
        blocked.push("paid or exam POST");return route.abort("blockedbyclient");
      }
      if(["/api/board","/api/weak"].includes(endpoint)){
        const payload=request.postDataJSON();
        writes.push({endpoint,action:payload.action});
      }
    }
    await route.continue();
  });
  const read=namespace=>page.evaluate(n=>LexiApp.api(n+"?lang=ru"),namespace);
  const post=(namespace,action)=>page.waitForResponse(r=>new URL(r.url()).pathname==="/greek/api/"+namespace&&r.request().method()==="POST"&&r.request().postDataJSON()?.action===action);
  const weakHome=page.locator("#weak-map"),play=page.locator("#weak-play");
  const readyPrep=()=>page.locator('[data-prep-topic="shopping"]').waitFor({state:"visible"});
  const returned=async()=>{
    const result=post("weak","preparation_end");await play.locator('[data-prep="return"]').click();
    assert.equal((await result).status(),200);await readyPrep();
  };
  async function shot(name){
    if(!artifactDir)return;
    fs.mkdirSync(artifactDir,{recursive:true});
    await page.screenshot({path:path.join(artifactDir,name+".png"),fullPage:false,
      mask:[page.locator("#auth-created-code:visible,#account-code:visible,#auth-input-code:visible,#auth-name:visible,#student-nickname:visible,#account-nickname:visible")]});
  }
  async function startObjective(){
    const detail=page.locator('[data-prep-objective="'+objective.id+'"]');
    if(!await detail.evaluate(el=>el.open))await detail.locator("summary").first().click();
    const response=post("weak","preparation_start");
    await detail.locator('[data-prep-start="'+objective.id+'"]').click();
    assert.equal((await response).status(),200);
    await play.locator(".lesson-answer-form:visible,.lesson-feedback:visible").waitFor();
  }
  async function wrong(){
    await page.locator("#weak-lesson-typed-answer").fill("λάθος");
    const result=post("weak","answer");await play.locator('.lesson-answer-form button[type="submit"]').click();
    const response=await result;assert.equal(response.status(),200);
    const data=await response.json();assert.equal(data.feedback.correct,false);
    await play.locator(".lesson-feedback").waitFor({state:"visible"});return data;
  }
  try{
    await page.goto(base+"/greek/?prep=1#exam");
    await page.locator("#auth-gate").waitFor({state:"visible"});
    await page.locator("#auth-lang").selectOption("ru");await page.locator("#auth-name").fill(nickname);
    await page.locator("#auth-submit").click();await page.locator("#auth-enter").click();await readyPrep();
    assert.equal(await page.locator("[data-prep-topic]").count(),5);
    assert.equal(await page.locator("[data-prep-dialogue]").count(),6);
    assert.deepEqual(await page.locator(".tabs > button").evaluateAll(xs=>xs.map(x=>x.dataset.page)),["board","tracks","weak","exam"]);
    assert.equal(writes.length,0,"Direct preparation opening is read-only");
    const initial=await read("a1-preparation");
    assert.ok(initial.topics.every(x=>x.cardCount>0));
    const beforeSelf=structuredClone(initial.summary);
    await page.locator("[data-prep-self-check]").first().check();
    assert.deepEqual((await read("a1-preparation")).summary,beforeSelf,"Self-check is not grading or mastery");
    assert.equal(writes.length,0);
    for(const width of [320,390]){
      await page.setViewportSize({width,height:1000});await page.evaluate(()=>scrollTo(0,0));
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),width+" prep overflow");
      await shot("a1-preparation-real-"+width);
    }
    // Ordinary board chapter preference and a real unfinished Weak Points receipt.
    await page.locator('.tabs > button[data-page="board"]').click();
    const picker=page.locator("#board-map .chapter-picker");await picker.waitFor();
    await page.waitForFunction(()=>!document.querySelector("#board-map .chapter-picker button[type=submit]")?.disabled);
    await picker.locator('input[type="text"]').fill("2,4");
    const scope=post("board","scope");await picker.locator('button[type="submit"]').click();assert.equal((await scope).status(),200);
    assert.deepEqual((await read("board")).selectedChapters,[2,4]);
    await page.evaluate(async()=>{await lexiWeak.applyPlan({skills:["grammar"],chapters:[9],focus:"verb:verb_G1"});LexiApp.setPage("weak");});
    await weakHome.locator(".lesson-resume .primary").waitFor();await weakHome.locator(".lesson-resume .primary").click();
    await play.locator(".lesson-answer-form").waitFor();
    assert.ok((await read("weak")).lesson.question.typedAnswer);
    await wrong();
    const ordinary=await read("weak");
    assert.deepEqual(ordinary.selectedChapters,[9]);assert.deepEqual(ordinary.selectedSkills,["grammar"]);
    assert.ok(ordinary.lastReceipt?.requestId);const ordinaryRun=ordinary.lesson.runId,ordinaryReceipt=ordinary.lastReceipt.requestId;
    await play.locator(".lesson-play-top button").click();
    await page.waitForFunction(()=>!document.querySelector('#weak-map input[name="weak-skill"]')?.disabled);
    await page.locator('.tabs > button[data-page="exam"]').click();await readyPrep();
    await startObjective();
    let state=await read("weak");
    assert.equal(state.preparation.objectiveId,objective.id);assert.ok(state.lesson.question.typedAnswer);
    assert.ok(objective.cardIds.includes(state.lesson.question.id));assert.equal(state.lastReceipt,null);
    assert.deepEqual((await read("board")).selectedChapters,[2,4]);
    assert.equal(new URL(page.url()).hash,"#weak","Preparation launch persists the visible route");
    const prepRun=state.lesson.runId,first=state.lesson.question.id;
    const failed=await wrong(),tip=answers.get(first).fullTips.ru;
    const feedback=failed.feedback.explanation||failed.feedback.clozeFormHint||failed.feedback.grammarTip;
    assert.ok(tip.length>45&&feedback.includes(tip),"Actual contextual morphology explanation reaches authoritative feedback");
    assert.ok((await play.locator(".lesson-feedback").innerText()).includes(tip));
    await page.setViewportSize({width:390,height:1000});
    await play.locator(".lesson-feedback").scrollIntoViewIfNeeded();await shot("a1-preparation-grammar-feedback");
    const prepReceipt=(await read("weak")).lastReceipt.requestId;
    await page.reload();await play.locator(".lesson-feedback").waitFor({state:"visible"});
    state=await read("weak");assert.equal(state.preparation.objectiveId,objective.id);
    assert.equal(state.lesson.runId,prepRun);assert.equal(state.lastReceipt.requestId,prepReceipt);
    assert.ok((await play.locator(".lesson-feedback").innerText()).includes(tip),"Feedback survives reload");
    await returned();
    assert.equal(new URL(page.url()).hash,"#exam","Return persists the preparation route");
    state=await read("weak");
    assert.equal(state.preparation,null);assert.equal(state.lesson.runId,ordinaryRun);
    assert.equal(state.lastReceipt.requestId,ordinaryReceipt);
    assert.deepEqual(state.selectedChapters,[9]);assert.deepEqual(state.selectedSkills,["grammar"]);assert.equal(state.focus,"verb:verb_G1");
    assert.deepEqual((await read("board")).selectedChapters,[2,4]);
    // Re-enter the exact preparation run; its unread receipt is intact.
    await startObjective();state=await read("weak");
    assert.equal(state.lesson.runId,prepRun);assert.equal(state.lastReceipt.requestId,prepReceipt);
    const ack=post("weak","ack_feedback");await play.locator(".lesson-next").click();assert.equal((await ack).status(),200);
    await play.locator(".lesson-answer-form").waitFor();
    state=await read("weak");assert.equal(state.lesson.at,1);
    const next=answers.get(state.lesson.question.id);assert.ok(next&&state.lesson.question.typedAnswer);
    // Enter the real authored answer through the user's existing on-screen keyboard.
    const keyboard=play.locator(".greek-input"),field=page.locator("#weak-lesson-typed-answer");
    if(!await keyboard.locator(".greek-input-panel").isVisible())await keyboard.locator(".greek-input-toggle").click();
    await field.fill("");
    for(const ch of Array.from(next.correct)){
      if(ch===" ")await keyboard.locator('[data-action="space"]').click();
      else{
        const shift=keyboard.locator('[data-action="uppercase"]'),upper=ch!==ch.toLowerCase();
        if((await shift.getAttribute("aria-pressed")==="true")!==upper)await shift.click();
        await keyboard.locator('[data-letter="'+ch.toLowerCase()+'"]').click();
      }
    }
    assert.equal(await field.inputValue(),next.correct);
    const success=post("weak","answer");await play.locator('.lesson-answer-form button[type="submit"]').click();
    const successResponse=await success;assert.equal(successResponse.status(),200);
    assert.equal((await successResponse.json()).feedback.correct,true,"Existing server grades the keyboard answer");
    await play.locator(".lesson-feedback").waitFor({state:"visible"});
    await returned();
    const report=await read("a1-preparation"),reported=report.topics.flatMap(x=>x.objectives).find(x=>x.id===objective.id);
    assert.ok(reported.progress.practicedCards>=2);assert.equal(reported.progress.answers,2);
    assert.equal(reported.progress.correctAnswers,1);assert.equal(reported.progress.typedAnswers,2);assert.equal(reported.progress.errorCards,1);
    assert.equal((await read("weak")).lastReceipt.requestId,ordinaryReceipt,"Both prep visits preserve earlier unread ordinary feedback");
    await page.setViewportSize({width:390,height:1000});await page.evaluate(()=>scrollTo(0,0));await shot("a1-preparation-real-390");
    assert.deepEqual(blocked,[]);assert.deepEqual(errors,[]);
    console.log("PASS real A1 journey: direct authenticated prep, 5 topics/6 dialogues, no-cost reads/self-check,320/390px, actual typed wrong/correct+Greek keyboard, useful feedback+reload, parked ordinary chapters/run/receipt, resumable preparation and independent scoped progress; zero paid/exam POSTs");
  }catch(error){
    await shot("a1-preparation-journey-failure");throw Error(redact(error.stack||error));
  }finally{await context.close();await browser.close();}
})().catch(error=>{console.error(redact(error.stack||error));process.exitCode=1;});
