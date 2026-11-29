"use strict";
const assert=require("node:assert/strict");
const {chromium}=require("playwright");
const fs=require("node:fs");
const base=process.env.LEXI_BASE_URL||"http://localhost:18560";
assert.ok(["localhost","127.0.0.1"].includes(new URL(base).hostname));
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
  try{
    const context=await browser.newContext({viewport:{width:390,height:844}});
    const page=await context.newPage(), errors=[];
    page.on("pageerror",e=>errors.push(e.message));
    await page.goto(base+"/greek/");
    await page.locator("#auth-gate").waitFor({state:"visible"});
    await page.locator("#auth-lang").selectOption("en");
    await page.locator("#auth-name").fill("Scope "+Date.now().toString(36));
    await page.locator("#auth-submit").click();
    await page.locator("#auth-enter").click();
    const picker=page.locator(".chapter-picker");await picker.waitFor();
    const read=()=>page.evaluate(()=>fetch("/greek/api/board?lang=en").then(r=>r.json()));
    async function apply(value){
      await picker.locator('input[type="text"]').fill(value);
      const saved=page.waitForResponse(r=>r.url().endsWith("/api/board")&&r.request().method()==="POST"&&r.request().postDataJSON()?.action==="scope");
      await picker.locator('button[type="submit"]').click();
      const response=await saved;
      assert.equal(response.status(),200);await picker.waitFor();
    }
    for(const [value,ids] of [["3",[3]],["1–7",[1,2,3,4,5,6,7]],["4-7",[4,5,6,7]],["1, 3, 6",[1,3,6]],["",[]]]){
      await apply(value);assert.deepEqual((await read()).selectedChapters,ids);
      await page.reload();await picker.waitFor();
      assert.equal(await picker.locator('input[type="checkbox"]:checked').count(),ids.length);
    }
    assert.equal(await page.locator(".lesson-resume button").count(),0,"empty selection has no start");
    await picker.locator('input[type="text"]').fill("99");
    await picker.locator('button[type="submit"]').click();
    assert.equal(await picker.locator('[role="alert"]').isVisible(),true);
    assert.deepEqual((await read()).selectedChapters,[]);
    await apply("3");await page.locator(".lesson-resume button").click();
    await page.locator('.lesson-answer-form input[type="radio"]').first().check();
    await page.locator('.lesson-answer-form button[type="submit"]').click();
    await page.locator(".lesson-next").waitFor();
    const answered=await read(), receipt=answered.lastReceipt;
    await page.locator(".lesson-play-top button").click();await picker.waitFor();
    await apply("6");assert.equal((await read()).lastReceipt,null,"parked feedback must not appear in another chapter");
    await page.locator(".lesson-resume button").click();
    await page.locator('.lesson-answer-form input[type="radio"]').first().check();
    await page.locator('.lesson-answer-form button[type="submit"]').click();await page.locator(".lesson-next").waitFor();
    await page.locator(".lesson-play-top button").click();await picker.waitFor();
    await apply("3");
    const restored=await read();assert.equal(restored.lastReceipt.requestId,receipt.requestId);
    assert.equal(restored.lesson.runId,answered.lesson.runId);assert.equal(restored.lesson.at,answered.lesson.at);
    await page.locator(".lesson-resume button").click();await page.locator(".lesson-next").waitFor();
    await page.locator(".lesson-next").click();await page.locator(".lesson-play-top button").click();await picker.waitFor();
    for(const width of [320,390,1280]){
      await page.setViewportSize({width,height:900});
      for(const lang of ["ru","en","zh","ar","es","pt"]){
        await page.waitForFunction(()=>document.querySelector('#board-map .chapter-picker button[type="submit"]')?.disabled===false);
        await page.locator("#lang").selectOption(lang);await picker.waitFor();
        await page.waitForFunction(l=>document.documentElement.lang===l,lang);
        await page.waitForFunction(()=>document.querySelector('#board-map .chapter-picker button[type="submit"]')?.disabled===false);
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`${lang} ${width} overflow`);
        const ordered=await page.evaluate(()=>{const a=document.querySelector(".chapter-picker")?.getBoundingClientRect(); const b=document.querySelector(".lesson-resume")?.getBoundingClientRect();return Boolean(a&&b&&a.bottom<=b.top+1);});
        assert.ok(ordered,"picker precedes start card");
        if(process.env.LEXI_ARTIFACT_DIR&&width===320&&["ru","ar"].includes(lang)){
          fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});
          await page.screenshot({path:process.env.LEXI_ARTIFACT_DIR+`/chapters-${lang}.png`,fullPage:true});
        }
      }
    }
    for(const theme of ["light","dark"]){
      await page.evaluate(t=>document.documentElement.dataset.theme=t,theme);
      const colors=await page.evaluate(()=>{
        // Resolve in this same browser task: locale refresh can replace chips
        // between a locator's element resolution and its evaluate callback.
        const el=document.querySelector("#board-map .chapter-option:has(input:checked)");
        const style=getComputedStyle(el),color=style.color,bg=style.backgroundColor;
        const sample=document.createElement("span");sample.style.color="var(--accent-text)";el.append(sample);
        const text=getComputedStyle(sample).color;sample.remove();return {text,color,bg};
      });
      assert.equal(colors.color,colors.text,"selected chip uses the theme's readable text color");
      assert.notEqual(colors.bg,"rgba(0, 0, 0, 0)");
      const luminance=rgb=>rgb.match(/[\d.]+/g).slice(0,3).map(Number).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
      const a=luminance(colors.color),b=luminance(colors.bg);
      assert.ok((Math.max(a,b)+.05)/(Math.min(a,b)+.05)>=4.5,"selected chapter text has readable painted contrast");
    }
    const first=picker.locator('input[type="checkbox"]').first();
    await first.focus();const checked=await first.isChecked();await page.keyboard.press("Space");
    assert.equal(await first.isChecked(),!checked,"chapter checkbox works with keyboard");
    assert.deepEqual(errors,[]);
    console.log("PASS chapter selection single/range/multi/empty, reload, parked feedback, six locales at 320/390/1280px");
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
