/* Greek input acceptance using real frontend modules and synthetic HTTP responses.
 * No accounts, learner database, provider requests, or production access.
 * Run: NODE_PATH=/tmp/lexi-browser/node_modules node tests/test_greek_input.cjs
 */
"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const http=require("node:http");
const {chromium}=require("playwright");
const root=path.resolve(__dirname,"..");
const artifactDir=process.env.LEXI_ARTIFACT_DIR;
const locales=["ru","en","zh","ar","es","pt"];
const copy=value=>JSON.parse(JSON.stringify(value));
const assets=new Set(["styles.css","greek_input.css","greek_input.js","ui.js","board.js"]);
const question={id:"synthetic-greek-input",kind:"grammar",typedAnswer:true,direction:"ru-gr",lang:"ru",promptLang:"el",
  prompt:"Την Κυριακή είμαι στο πάρκο. Την ___ είμαι στο πάρκο.",note:"Напиши пропущенное слово по-гречески."};
const lesson={runId:"a".repeat(32),index:51,chapter:7,name:"Грамматика",family:"grammar",at:0,count:1,question};
const initial={revision:1,round:7,chapterLimit:7,roundReady:false,finished:false,
  backlog:{due:0,items:[]},roundStats:{lessons:[],lessonsCompleted:0,attempts:0,errors:0,activeSeconds:0},
  nodes:[{index:51,number:4,name:"Грамматика",state:"current"}],lesson};
function html(editor){
  return '<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+
    '<link rel="stylesheet" href="/styles.css"><link rel="stylesheet" href="/greek_input.css"></head><body><div class="site"><main>'+
    '<label for="lang">Interface <select id="lang">'+locales.map(x=>'<option value="'+x+'">'+x+'</option>').join("")+'</select></label>'+
    (editor?'<article class="lesson-question" id="editors"><label for="first">Greek answer</label><input id="first" class="lesson-textarea" lang="el" dir="ltr" maxlength="80"><label for="second">Second answer</label><textarea id="second" class="lesson-textarea" lang="el" dir="ltr" maxlength="80"></textarea><button id="after">After editors</button></article>':
    '<section id="board-view"><div id="board-map"></div><div id="board-play" hidden></div><p id="board-message" role="status" hidden></p></section>')+
    '</main></div><script src="/ui.js"></script><script src="/greek_input.js"></script>'+
    '<script>window.LexiApp={loggedIn:()=>true,accountKey:()=>"synthetic-keyboard-owner"};window.LexiUI.shell("ready");</script>'+
    (editor?'<script>for(const id of ["first","second"]){const field=document.getElementById(id);field.after(window.LexiGreekInput.attach(field));}window.inputEvents=[];document.addEventListener("input",e=>{if(e.target.matches("#first,#second"))window.inputEvents.push({id:e.target.id,value:e.target.value});});</script>':
    '<script src="/board.js"></script><script>document.getElementById("lang").addEventListener("change",()=>{document.documentElement.lang=document.getElementById("lang").value;document.documentElement.dir=document.documentElement.lang==="ar"?"rtl":"ltr";window.lexiBoard.onLanguageChange();});window.lexiBoard.onOpen();</script>')+
    '</body></html>';
}
const server=http.createServer((request,response)=>{
  const pathname=new URL(request.url,"http://localhost").pathname.slice(1);
  if(assets.has(pathname)){
    response.writeHead(200,{"Content-Type":pathname.endsWith(".js")?"application/javascript; charset=utf-8":"text/css; charset=utf-8"});
    response.end(fs.readFileSync(path.join(root,pathname)));return;
  }
  response.writeHead(200,{"Content-Type":"text/html; charset=utf-8"});response.end(html(pathname==="editor"));
});
const widget=(page,selector)=>page.locator(selector+" + .greek-input");
const letter=(helper,value)=>helper.locator('[data-letter="'+value+'"]');
const action=(helper,name)=>helper.locator('[data-action="'+name+'"]');
async function open(helper){
  const toggle=helper.locator(".greek-input-toggle");
  if(await toggle.getAttribute("aria-expanded")!=="true")await toggle.click();
  await helper.locator(".greek-input-panel").waitFor({state:"visible"});
}
async function setSelection(field,start,end=start){
  await field.focus();await field.evaluate((el,range)=>el.setSelectionRange(...range),[start,end]);
}
async function noOverflow(page,label){
  const value=await page.evaluate(()=>({viewport:innerWidth,width:document.documentElement.scrollWidth}));
  assert.ok(value.width<=value.viewport+1,label+": "+JSON.stringify(value));
}
async function shot(page,name){
  if(!artifactDir)return;fs.mkdirSync(artifactDir,{recursive:true});
  await page.screenshot({path:path.join(artifactDir,name+".png"),fullPage:true});
}
(async()=>{
  await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
  const base="http://127.0.0.1:"+server.address().port;
  const browser=await chromium.launch({headless:true,args:["--no-sandbox"]});
  const contexts=[],errors=[];
  let page,releaseAnswer=()=>{};
  async function fresh(endpoint){
    const context=await browser.newContext({viewport:{width:1280,height:1000},locale:"en",colorScheme:"light"});
    contexts.push(context);const page=await context.newPage();page.setDefaultTimeout(10000);
    page.on("pageerror",error=>errors.push(error.stack||error.message));
    if(endpoint)await page.goto(base+endpoint);return page;
  }
  try{
    page=await fresh("/editor");
    const first=page.locator("#first"),second=page.locator("#second");
    const keys=widget(page,"#first"),other=widget(page,"#second");
    assert.equal(await keys.locator(".greek-input-toggle").getAttribute("aria-expanded"),"false","keyboard is opt-in");
    await open(keys);
    const panelId=await keys.locator(".greek-input-toggle").getAttribute("aria-controls");
    assert.ok(panelId);assert.equal(await keys.locator(".greek-input-panel").getAttribute("id"),panelId);
    assert.equal(await keys.locator(".greek-input-physical").isChecked(),false,"Latin input is not silently converted");
    await first.fill("");await letter(keys,"α").click();
    assert.equal(await first.inputValue(),"α");
    assert.equal(await page.evaluate(()=>window.inputEvents.filter(x=>x.value==="α").length),1,"one input event per inserted letter");
    await first.press("Control+z");assert.equal(await first.inputValue(),"","native Undo reverses a clicked character");
    await first.press("Control+y");assert.equal(await first.inputValue(),"α","native Redo restores a clicked character");

    await first.fill("αβγ");await setSelection(first,1);await letter(keys,"κ").click();
    assert.equal(await first.inputValue(),"ακβγ","insertion respects caret");
    await setSelection(first,1,3);await letter(keys,"έ").click();
    assert.equal(await first.inputValue(),"αέγ","insertion replaces selected text");
    await first.evaluate(el=>el.maxLength=3);
    await setSelection(first,3);await letter(keys,"δ").click();
    assert.equal(await first.inputValue(),"αέγ","maxLength blocks additional characters");
    await setSelection(first,1,2);await letter(keys,"ς").click();
    assert.equal(await first.inputValue(),"αςγ","selection replacement works at maxLength");
    await first.evaluate(el=>el.maxLength=80);
    await first.fill("α\u0301");await action(keys,"backspace").click();
    assert.equal(await first.inputValue(),"","backspace removes decomposed tonos with its vowel");
    await letter(keys,"σ").click();await letter(keys,"ς").click();
    assert.equal(await first.inputValue(),"σς","sigma forms remain an explicit learner choice");
    await action(keys,"space").click();await letter(keys,"ΐ").click();await letter(keys,"ΰ").click();
    assert.equal(await first.inputValue(),"σς ΐΰ","space and diaeresis with tonos are available");
    await action(keys,"uppercase").click();await letter(keys,"κ").click();
    assert.equal(await first.inputValue(),"σς ΐΰΚ");
    await action(keys,"uppercase").click();

    // Keyboard activation must preserve the editor selection without requiring a pointer.
    await first.fill("αγ");await setSelection(first,1);
    await letter(keys,"β").focus();await page.keyboard.press("Enter");
    assert.equal(await first.inputValue(),"αβγ","Tab/Enter style activation inserts at the last caret");
    await open(other);await second.fill("δε");
    await letter(other,"ζ").click();
    assert.equal(await second.inputValue(),"δεζ");assert.equal(await first.inputValue(),"αβγ","each keyboard has one target");
    assert.notEqual(await other.locator(".greek-input-toggle").getAttribute("aria-controls"),panelId,"multiple editors have unique controls");
    // Some existing renderers restore draft values after attaching the widget.
    await second.evaluate(el=>{el.value="δοκιμή";el.setSelectionRange(2,2);});
    await letter(other,"α").click();assert.equal(await second.inputValue(),"δοακιμή","post-attach draft restoration is read live");

    await first.fill("αβ");
    await first.evaluate(el=>{
      el.readOnly=true;
      el.nextElementSibling.querySelector('[data-letter="κ"]').dispatchEvent(new MouseEvent("click",{bubbles:true}));
    });
    assert.equal(await first.inputValue(),"αβ","readOnly guard acts before observer repaint");
    await page.waitForFunction(()=>document.querySelector('#first + .greek-input [data-letter="κ"]').disabled);
    await first.evaluate(el=>{el.readOnly=false;el.disabled=true;});
    await page.waitForFunction(()=>document.querySelector('#first + .greek-input [data-letter="κ"]').disabled);
    await first.evaluate(el=>el.disabled=false);
    await page.waitForFunction(()=>!document.querySelector('#first + .greek-input [data-letter="κ"]').disabled);

    await first.fill("");await first.pressSequentially("abc");assert.equal(await first.inputValue(),"abc","normal typing works with mapping off");
    await keys.locator(".greek-input-physical").check();
    await first.fill("");await first.pressSequentially("Kyriak;h");
    assert.equal(await first.inputValue(),"Κυριακή","explicit Latin mode uses standard Greek keyboard positions and tonos");
    await first.fill("");await first.pressSequentially(":;i");
    assert.equal(await first.inputValue(),"ΐ","physical diaeresis and tonos combine");
    await first.fill("");
    const passThrough=await first.evaluate(el=>{
      const cases=[{key:"a",ctrlKey:true},{key:"a",metaKey:true},{key:"a",altKey:true},{key:"a",isComposing:true},{key:"a",keyCode:229},{key:"β"},{key:"ы"}];
      return cases.map(options=>el.dispatchEvent(new KeyboardEvent("keydown",{bubbles:true,cancelable:true,...options})));
    });
    assert.deepEqual(passThrough,Array(7).fill(true),"shortcuts, composition, native Greek and Cyrillic are not intercepted");
    await first.press("Control+a");await page.keyboard.insertText("Ελλάδα");
    assert.equal(await first.inputValue(),"Ελλάδα","native text insertion/paste is preserved");
    await keys.locator(".greek-input-physical").uncheck();
    console.log("PASS Greek editor: caret/selection/maxLength, decomposed accent deletion, sigma/case/diacritics, native undo/redo, independent fields, readOnly/disabled, explicit Latin mapping and IME/shortcut passthrough.");

    page=await fresh();
    const calls=[];
    let state=copy(initial);
    const answerGate=new Promise(resolve=>{releaseAnswer=resolve;});
    await page.route("**/greek/api/board**",async route=>{
      const request=route.request(),body=request.method()==="POST"?request.postDataJSON():null;
      if(body){
        calls.push(body);
        if(body.action==="answer"){
          await answerGate;
          state={...state,revision:state.revision+1,lastReceipt:{requestId:body.requestId,question:copy(question),lesson:copy(lesson),selected:body.selected,
            feedback:{correct:true,answer:"Κυριακή",explanation:"Synthetic result; no learner grade is written."}}};
        }
      }
      return route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(state)});
    });
    await page.goto(base+"/board");
    await page.locator(".lesson-resume button").click();
    const input=page.locator("#lesson-typed-answer"),helper=widget(page,"#lesson-typed-answer");
    const submit=page.locator('.lesson-answer-form button[type="submit"]');
    assert.equal(await submit.isDisabled(),true);
    await open(helper);
    await action(helper,"uppercase").click();await letter(helper,"κ").click();await action(helper,"uppercase").click();
    for(const char of ["υ","ρ","ι","α","κ","ή"])await letter(helper,char).click();
    assert.equal(await input.inputValue(),"Κυριακή");
    assert.equal(await submit.isEnabled(),true,"clicked input reaches Board's selected value listener");
    assert.equal(calls.filter(x=>x.action==="answer").length,0,"letter/action buttons do not submit");
    await input.evaluate(el=>el.dispatchEvent(new KeyboardEvent("keydown",{key:"Enter",isComposing:true,bubbles:true,cancelable:true})));
    assert.equal(calls.filter(x=>x.action==="answer").length,0,"composing Enter does not submit");
    await shot(page,"greek-keyboard-ru-desktop");

    const disclosureLabels=[];
    for(const locale of locales){
      const languageResponse=page.waitForResponse(response=>new URL(response.url()).pathname==="/greek/api/board");
      await page.locator("#lang").selectOption(locale);await (await languageResponse).finished();
      await page.waitForFunction(locale=>document.querySelector('#lesson-typed-answer')?.value==="Κυριακή"&&
        document.querySelector('.lesson-answer-form button[type="submit"]')?.textContent===window.LexiUI.t("check")&&
        document.documentElement.lang===locale,locale);
      await open(helper);
      assert.equal(await input.inputValue(),"Κυριακή","language change preserves clicked answer: "+locale);
      disclosureLabels.push(await helper.locator(".greek-input-toggle").textContent());
      await page.setViewportSize({width:320,height:820});
      await noOverflow(page,"320px "+locale);
      assert.equal(await input.getAttribute("dir"),"ltr");
      assert.equal(await helper.locator(".greek-input-panel").evaluate(el=>getComputedStyle(el.querySelector(".greek-input-letter")).direction),"ltr","Greek keys stay LTR");
      const sizes=await helper.locator(".greek-input-letter:visible").evaluateAll(buttons=>buttons.map(b=>({w:b.getBoundingClientRect().width,h:b.getBoundingClientRect().height})));
      assert.ok(sizes.every(x=>x.w>=40&&x.h>=40),"touch keys remain usable at 320px: "+locale+" "+JSON.stringify(sizes[0]));
      if(locale==="ar"){
        assert.equal(await page.locator("html").getAttribute("dir"),"rtl");
        await shot(page,"greek-keyboard-ar-320-light");
        await page.evaluate(()=>document.documentElement.dataset.theme="dark");
        await noOverflow(page,"320px Arabic dark");await shot(page,"greek-keyboard-ar-320-dark");
        await page.evaluate(()=>document.documentElement.dataset.theme="light");
      }
    }
    assert.equal(new Set(disclosureLabels).size,locales.length,"all supported locales have localized keyboard labels");
    await submit.click();
    await page.waitForFunction(()=>document.querySelector("#lesson-typed-answer").disabled);
    assert.equal(calls.filter(x=>x.action==="answer").length,1);
    assert.equal(calls.find(x=>x.action==="answer").selected,"Κυριακή","exact clicked answer is submitted to existing scorer contract");
    assert.equal(await letter(helper,"α").isDisabled(),true,"keyboard is locked while answer is in flight");
    await input.evaluate(el=>el.nextElementSibling.querySelector('[data-letter="α"]').dispatchEvent(new MouseEvent("click",{bubbles:true})));
    assert.equal(await input.inputValue(),"Κυριακή","late keyboard events cannot change pending answer");
    releaseAnswer();
    await page.locator("#lesson-feedback").waitFor({state:"visible"});
    assert.equal(await page.locator(".lesson-answer-form").isVisible(),false,"keyboard leaves with answered form");
    assert.equal(calls.filter(x=>x.action==="answer").length,1);
    assert.deepEqual(errors,[],"no uncaught frontend errors");
    console.log("PASS real Board module: click-only Κυριακή, exact selected payload, pending guard, feedback, six-language draft preservation, 320px/RTL and theme layouts; no database or provider call.");
  }catch(error){
    if(page)await shot(page,"greek-keyboard-failure").catch(()=>{});
    console.error(error);console.error("Frontend errors:",errors);process.exitCode=1;
  }finally{
    releaseAnswer();
    for(const context of contexts)await context.close().catch(()=>{});
    await browser.close();await new Promise(resolve=>server.close(resolve));
  }
})().catch(error=>{console.error(error);process.exitCode=1;server.close();});
