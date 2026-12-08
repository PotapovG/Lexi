/* Reported article error in real Weak Points; disposable server/account only. */
"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {chromium}=require("playwright");
const base=process.env.LEXI_BASE_URL||"http://localhost:18560";
assert.ok(["localhost","127.0.0.1"].includes(new URL(base).hostname));
const feedback=JSON.parse(fs.readFileSync(path.resolve(__dirname,"../content/grammar/scenario_feedback_20261208.json"),"utf8"));
const expected=feedback.g2261021_511.ru;

(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[];page.on("pageerror",error=>errors.push(error.message));page.setDefaultTimeout(15000);
  const home=page.locator("#weak-map"),play=page.locator("#weak-play");
  const read=()=>page.evaluate(()=>fetch("/greek/api/weak?lang=ru").then(r=>r.json()));
  const waitPost=action=>page.waitForResponse(r=>r.url().endsWith("/api/weak")&&r.request().method()==="POST"&&r.request().postDataJSON()?.action===action);
  try{
    await page.goto(base+"/greek/");
    await page.locator("#auth-gate").waitFor({state:"visible"});
    await page.locator("#auth-lang").selectOption("ru");
    await page.locator("#auth-name").fill("Feedback "+Date.now().toString(36));
    await page.locator("#auth-submit").click();await page.locator("#auth-enter").click();
    await page.locator("#board-map .chapter-picker").waitFor();
    const seeded=await page.evaluate(async()=>{
      const response=await fetch("/greek/api/answer",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({id:"g2261021_511",direction:"grammar_fill",lang:"ru",selected:"ένα",requestId:crypto.randomUUID()})});
      return {status:response.status,body:await response.json()};
    });
    assert.equal(seeded.status,200);assert.equal(seeded.body.correct,false);
    await page.locator('.tabs > button[data-page="weak"]').click();
    const chosen=waitPost("skills");await home.locator('input[name="weak-skill"][value="grammar"]').check();assert.equal((await chosen).status(),200);
    await home.locator(".chapter-picker").waitFor();
    // The full family scenario requires noun genitive, introduced in chapter 11.
    await home.locator('.chapter-picker input[type="text"]').fill("11");
    const scoped=waitPost("scope");await home.locator('.chapter-picker button[type="submit"]').click();assert.equal((await scoped).status(),200);
    await page.waitForFunction(()=>!document.querySelector('#weak-map .chapter-picker button[type="submit"]')?.disabled);
    await home.locator(".lesson-resume .primary").click();
    const input=play.locator("#weak-lesson-typed-answer");await input.waitFor();
    const question=(await read()).lesson.question;
    assert.equal(question.id,"g2261021_511");
    assert.ok(!JSON.stringify(question).includes(expected),"teaching is revealed only after grading");
    await input.fill("ένα");
    const scored=waitPost("answer");await play.locator('.lesson-answer-form button[type="submit"]').click();
    const response=await scored;assert.equal(response.status(),200);
    const result=await response.json(),receipt=result.lastReceipt;
    assert.equal(receipt.feedback.correct,false);
    assert.equal(receipt.feedback.answer,"έναν");
    assert.equal(receipt.feedback.explanation,expected);
    const panel=play.locator(".lesson-feedback:visible");await panel.waitFor();
    const explanation=panel.locator(".lesson-feedback-detail p").filter({hasText:"αδελφός"}).first();
    assert.equal(await explanation.textContent(),expected);
    assert.equal(await explanation.evaluate(el=>getComputedStyle(el).whiteSpace),"pre-line");
    assert.ok((await panel.textContent()).includes("μικρός"));
    assert.ok(!(await panel.textContent()).includes("По смыслу подходит"));
    assert.ok((await play.locator("#weak-lesson-question-heading").textContent()).includes("Έχω έναν αδελφό."));
    for(const width of [320,390,1280]){
      await page.setViewportSize({width,height:844});
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),"feedback fits viewport "+width);
    }
    await page.setViewportSize({width:390,height:844});
    if(process.env.LEXI_ARTIFACT_DIR){
      fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});
      await page.screenshot({path:path.join(process.env.LEXI_ARTIFACT_DIR,"scenario-feedback-mobile.png"),fullPage:true});
    }
    await page.reload();await panel.waitFor();
    assert.equal(await explanation.textContent(),expected,"restored receipt keeps the complete explanation");
    const restored=(await read()).lastReceipt;
    assert.equal(restored.requestId,receipt.requestId);
    assert.deepEqual(restored.feedback,receipt.feedback,"reload does not change grade or feedback");
    assert.deepEqual(errors,[]);
    console.log("PASS scenario feedback: exact ένα/έναν error, real scoring, explanatory paragraphs, 320/390/1280 layout and durable receipt.");
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exit(1);});
