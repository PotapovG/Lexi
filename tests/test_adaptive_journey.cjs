/* Actual app routes with a disposable learner; no AI provider or fixture grading. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const {chromium}=require("playwright");
const base=process.env.LEXI_BASE_URL||"http://localhost:18560";
assert.ok(["localhost","127.0.0.1"].includes(new URL(base).hostname));
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
  try{
    const page=await browser.newPage({viewport:{width:390,height:900}}),errors=[];
    page.setDefaultTimeout(15000);page.on("pageerror",error=>errors.push(error.message));
    const read=namespace=>page.evaluate(n=>fetch("/greek/api/"+n+"?lang="+document.documentElement.lang).then(r=>r.json()),namespace);
    const post=action=>page.waitForResponse(r=>r.url().endsWith("/api/weak")&&r.request().method()==="POST"&&r.request().postDataJSON()?.action===action);
    const weakHome=page.locator("#weak-map"),play=page.locator("#weak-play");
    await page.goto(base+"/greek/");await page.locator("#auth-gate").waitFor({state:"visible"});
    await page.locator("#auth-lang").selectOption("en");await page.locator("#auth-name").fill("Adaptive "+Date.now().toString(36));
    await page.locator("#auth-submit").click();await page.locator("#auth-enter").click();
    const picker=page.locator("#board-map .chapter-picker");await picker.waitFor();
    await page.waitForFunction(()=>!document.querySelector("#board-map .chapter-picker button[type=submit]")?.disabled);
    await picker.locator('input[type="text"]').fill("1,3,9");
    const scoped=page.waitForResponse(r=>r.url().endsWith("/api/board")&&r.request().method()==="POST"&&r.request().postDataJSON()?.action==="scope");
    await picker.locator('button[type="submit"]').click();assert.equal((await scoped).status(),200);
    assert.deepEqual((await read("board")).selectedChapters,[1,3,9]);
    assert.equal((await read("board")).recommendations.status,"collecting");
    // Use the existing focused-practice entry, as available from Statistics.
    await page.evaluate(async()=>{await lexiWeak.applyPlan({skills:["grammar"],chapters:[9],focus:"verb:verb_G1"});LexiApp.setPage("weak");});
    await weakHome.locator(".lesson-resume .primary").waitFor();
    await weakHome.locator(".lesson-resume .primary").click();await play.locator(".lesson-answer-form").waitFor();
    const original=(await read("weak")).lesson.runId,failed=new Set();
    for(let i=0;i<4;i++){
      const before=await read("weak"),q=before.lesson.question;assert.ok(q.typedAnswer);
      assert.equal(q.chapter,9);failed.add(q.id);
      await page.locator("#weak-lesson-typed-answer").fill("λάθος");
      const answered=post("answer");await play.locator('.lesson-answer-form button[type="submit"]').click();
      const response=await answered;assert.equal(response.status(),200);
      const result=await response.json();assert.equal(result.feedback.correct,false);
      const acknowledged=post("ack_feedback");await play.locator(".lesson-next").click();
      assert.equal((await acknowledged).status(),200);await play.locator(".lesson-answer-form").waitFor();
    }
    assert.equal(failed.size,4,"Evidence comes from different real questions");
    await play.locator(".lesson-play-top button").click();
    await page.waitForFunction(()=>!document.querySelector('#weak-map input[name="weak-skill"]')?.disabled);
    const recommendation=(await read("weak")).recommendations.items.find(r=>r.focus==="verb:verb_G1");
    assert.ok(recommendation);assert.equal(recommendation.responseType,"typed");
    assert.equal(recommendation.counts.answers,4);assert.equal(recommendation.counts.errors,4);
    assert.equal(recommendation.counts.targets,4);
    await page.locator('.tabs > button[data-page="board"]').click();
    await page.locator("#board-map .lesson-recommendation-start").waitFor();
    const boardRec=(await read("board")).recommendations.items.find(r=>r.id===recommendation.id);
    assert.deepEqual(boardRec.counts,recommendation.counts,"Weak Points mistakes inform ordinary Lessons recommendations");
    await page.locator("#lang").selectOption("ru");
    await page.waitForFunction(()=>!document.querySelector("#board-map .lesson-recommendation-start")?.disabled&&document.querySelector("#board-map .lesson-recommendations")?.lang==="ru");
    const displayed=page.locator("#board-map .lesson-recommendation").filter({has:page.locator('[data-recommendation-start="'+recommendation.id+'"]')});
    assert.match(await displayed.innerText(),/4 из 4/);
    if(process.env.LEXI_ARTIFACT_DIR){
      fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});
      await page.setViewportSize({width:320,height:1100});
      await page.locator("#board-map .lesson-recommendations").screenshot({path:path.join(process.env.LEXI_ARTIFACT_DIR,"adaptive-recommendations-real-mobile.png")});
    }
    const started=post("recommendation_start");
    await page.locator('#board-map [data-recommendation-start="'+recommendation.id+'"]').click();
    const response=await started;assert.equal(response.status(),200);
    assert.deepEqual(response.request().postDataJSON().chapters,[1,3,9],"Recommendation validates the source chapter selection");
    await play.locator(".lesson-answer-form").waitFor();
    const current=await read("weak");assert.notEqual(current.lesson.runId,original);
    assert.deepEqual(current.selectedChapters,[9]);assert.deepEqual(current.selectedSkills,["grammar"]);
    assert.equal(current.focus,"verb:verb_G1");assert.ok(current.lesson.question.typedAnswer);
    assert.ok(current.lesson.cardCount<=12);assert.ok(current.lesson.adaptiveCount>0);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    // The recommendation must preserve the partly completed earlier practice.
    await play.locator(".lesson-play-top button").click();
    await page.waitForFunction(()=>!document.querySelector('#weak-map input[name="weak-skill"]')?.disabled);
    await page.evaluate(async()=>{await lexiWeak.applyPlan({skills:["grammar"],chapters:[9],focus:"verb:verb_G1"});await lexiWeak.refresh();});
    const restored=await read("weak");assert.equal(restored.lesson.runId,original);assert.equal(restored.lesson.at,4);
    assert.deepEqual(errors,[]);
    console.log("PASS real adaptive journey: four distinct scored errors in unfinished Weak Points → scoped Lessons recommendation → direct typed Γ1 practice; source chapter scope and parked run preserved");
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
