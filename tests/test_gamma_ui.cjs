/* Real isolated server and synthetic account; no paid services or learner records. */
"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {spawnSync}=require("node:child_process");
const {chromium}=require("playwright");
const base=process.env.LEXI_BASE_URL||"http://localhost:18560";
assert.ok(["localhost","127.0.0.1"].includes(new URL(base).hostname));
const loaded=spawnSync("python3",["-c","import json;from verb_gamma_cards import CARDS;print(json.dumps({c['id']:c for c in CARDS},ensure_ascii=False))"],{cwd:path.resolve(__dirname,".."),encoding:"utf8"});
assert.equal(loaded.status,0,loaded.stderr);
const cards=JSON.parse(loaded.stdout);

(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[];page.on("pageerror",error=>errors.push(error.message));page.setDefaultTimeout(15000);
  const home=page.locator("#weak-map"),play=page.locator("#weak-play");
  const read=()=>page.evaluate(()=>fetch("/greek/api/weak?lang=ru").then(r=>r.json()));
  const waitPost=action=>page.waitForResponse(r=>r.url().endsWith("/api/weak")&&r.request().method()==="POST"&&r.request().postDataJSON()?.action===action);
  async function screenshot(name){
    if(!process.env.LEXI_ARTIFACT_DIR)return;
    fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});
    await page.screenshot({path:path.join(process.env.LEXI_ARTIFACT_DIR,name),fullPage:true});
  }
  try{
    await page.goto(base+"/greek/");
    await page.locator("#auth-gate").waitFor({state:"visible"});
    await page.locator("#auth-lang").selectOption("ru");
    await page.locator("#auth-name").fill("Gamma "+Date.now().toString(36));
    await page.locator("#auth-submit").click();await page.locator("#auth-enter").click();
    await page.locator("#board-map .chapter-picker").waitFor();
    await page.locator('.tabs > button[data-page="weak"]').click();
    const skill=home.locator('input[name="weak-skill"][value="grammar"]');
    const chosen=waitPost("skills");await skill.check();assert.equal((await chosen).status(),200);
    await home.locator(".chapter-picker").waitFor();
    await home.locator('.chapter-picker input[type="text"]').fill("9");
    const scoped=waitPost("scope");await home.locator('.chapter-picker button[type="submit"]').click();assert.equal((await scoped).status(),200);
    await page.waitForFunction(()=>!document.querySelector('#weak-map .chapter-picker button[type="submit"]')?.disabled);
    await home.locator(".lesson-resume .primary").click();
    const input=play.locator("#weak-lesson-typed-answer");
    await input.waitFor();
    const first=(await read()).lesson.question;
    assert.ok(cards[first.id],"chapter9 grammar begins with the new productive content");
    assert.equal(first.typedAnswer,true);assert.deepEqual(first.choices,[]);
    assert.equal(await play.locator('input[type="radio"]').count(),0);
    assert.ok(!first.note.includes(cards[first.id].correct),"the cue must not print the inflected answer");
    await screenshot("gamma-question-mobile.png");
    let variantTested=false;
    for(let n=0;n<6;n++){
      const view=await read(),q=view.lesson.question,card=cards[q.id];
      assert.ok(card);await input.waitFor();
      const answer=card.acceptedForms.find(form=>form!==card.correct)||card.correct;
      if(answer!==card.correct)variantTested=true;
      await input.fill(answer);
      const scored=waitPost("answer");await play.locator('.lesson-answer-form button[type="submit"]').click();
      const response=await scored;assert.equal(response.status(),200);
      const result=await response.json(),feedback=result.lastReceipt.feedback;
      assert.equal(feedback.correct,true);
      assert.equal(feedback.acceptedVariant,answer!==card.correct);
      await play.locator(".lesson-feedback:visible").waitFor();
      assert.equal(await play.locator("#weak-lesson-question-heading").textContent(),card.prompt.replace("___",answer));
      assert.ok((await play.locator(".lesson-feedback").textContent()).includes(feedback.clozeFormHint),"correct responses also teach the form");
      assert.ok((await play.locator(".lesson-feedback").textContent()).includes(card.fullTranslations.ru));
      if(n===0){
        for(const width of [320,390,1280]){
          await page.setViewportSize({width,height:844});
          assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),"feedback fits the viewport");
        }
        await page.setViewportSize({width:390,height:844});
        await screenshot("gamma-feedback-mobile.png");
        await page.reload();await play.locator(".lesson-feedback:visible").waitFor();
        assert.ok((await play.locator(".lesson-feedback").textContent()).includes(feedback.clozeFormHint),"saved feedback survives reload");
      }
      const ack=waitPost("ack_feedback");await play.locator(".lesson-next").click();assert.equal((await ack).status(),200);
    }
    assert.ok(variantTested,"a normative longer present form is accepted through the actual UI");
    assert.deepEqual(errors,[]);
    console.log("PASS Γ practice mobile: productive Greek entry, accepted variant, complete sentence, explanation, meaning, saved feedback and 320/390/1280 layout");
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exit(1);});
