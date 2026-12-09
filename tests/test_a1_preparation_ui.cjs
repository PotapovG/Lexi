/* Synthetic browser checks: actual preparation/Exams/Weak UI, no provider or live data. */
"use strict";
const assert=require("node:assert/strict"),http=require("node:http"),fs=require("node:fs"),path=require("node:path");
const {chromium}=require("playwright"),root=path.resolve(__dirname,"..");
const locales=["ru","en","zh","ar","es","pt"];
const names=["Подготовка к А1","A1 preparation","A1 备考","التحضير لمستوى A1","Preparación A1","Preparação A1"];
const label={ru:"О себе",en:"About yourself",zh:"个人信息",ar:"معلومات شخصية",es:"Sobre ti",pt:"Sobre ti"};
const progress={availableCards:4,practicedCards:2,answers:4,correctAnswers:3,errorCards:1,typedAnswers:3,choiceAnswers:1};
const base=()=>({revision:0,selectedChapters:[2,4],chapters:[2,4,7].map(id=>({id,title:"Κεφάλαιο "+id,names:Object.fromEntries(locales.map(l=>[l,String(id)])),topics:Object.fromEntries(locales.map(l=>[l,""])),available:true})),emptyScope:false,skill:"words",selectedSkills:["words"],skills:["reading","words","listening","grammar","writing","dialogue"],poolSize:20,remaining:20,cycle:1,exhausted:false,round:1,nodes:[],roundReady:false,finished:false,roundStats:{lessons:[],lessonsCompleted:0},backlog:{due:0,items:[],byFamily:{}},lastReceipt:null,lesson:null,recommendations:{status:"collecting",items:[]}});
const question={id:"synthetic-prep",kind:"grammar",type:"quiz",direction:"grammar_fill",chapter:7,practiceSkill:"grammar",prompt:"Εμείς ___ νωρίς.",promptLang:"el",typedAnswer:true,lang:"en"};
const active=()=>({index:0,runId:"prep-run",name:"grammar",family:"grammar",chapter:7,at:0,cardAt:0,count:4,cardCount:4,attempts:0,correct:0,errors:0,activeSeconds:0,paused:false,selectedChapters:[7],selectedSkills:["grammar"],question});
const fixture=l=>({
  id:"teacher-a1-20261209",title:names[locales.indexOf(l)],sourceNote:"9 December 2026",
  missingMaterials:[label[l]],progressWindowDays:30,summary:{availableCards:20},
  topics:Array.from({length:5},(_,i)=>({id:"topic-"+i,practiceId:"topic-"+i,title:label[l]+" "+(i+1),chapters:[i?7:1],pages:[76],cardCount:4,progress:{...progress,...(i===1?{answers:0,practicedCards:2}:i===2?{answers:0,practicedCards:0}:{})},objectives:[{id:"objective-"+i,practiceId:"objective-"+i,title:label[l],description:label[l]+" — αυτός / αυτόν",examples:["Αυτός ο υπολογιστής είναι ακριβός.","Προτιμώ αυτόν τον υπολογιστή."],cardCount:4,progress}]})),
  dialogues:Array.from({length:6},(_,i)=>({id:"dialogue-"+i,practiceId:"dialogue-"+i,title:label[l]+" "+(i+1),cardCount:4,progress,variants:[{id:"variant-"+i,title:label[l],role:label[l],checklist:[label[l]+" 1",label[l]+" 2"],turns:[{speaker:"A",text:"Τι ώρα φεύγει το λεωφορείο;"},{speaker:"B",text:"Φεύγει στις έξι και μισή."}]}]}))
});
const html=`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="stylesheet" href="/greek/styles.css"><link rel="stylesheet" href="/greek/exam_ui.css"><link rel="stylesheet" href="/greek/a1_prep_ui.css"><body><main class="site" style="max-width:1080px;margin:auto;padding:14px"><header><select id="lang">${locales.map(l=>'<option'+(l==="en"?' selected':'')+'>'+l+'</option>').join("")}</select></header><nav><button id="nav-exam">Exams</button><button id="nav-weak">Weak</button></nav><section id="exam-view"></section><section id="board-view" hidden><div id="board-map"></div><div id="board-play" hidden></div><p id="board-message" hidden></p></section><section id="weak-view" hidden><div id="weak-map"></div><div id="weak-play" hidden></div><p id="weak-message" hidden></p></section></main><script src="/greek/ui.js"></script><script src="/greek/chapter_picker.js"></script><script>window.owner="synthetic-owner";window.loggedIn=true;window.pageName="exam";window.LexiApp={accountKey:()=>owner,loggedIn:()=>loggedIn,currentLang:()=>document.getElementById("lang").value,requireLogin:()=>{},reconcileAccount:()=>{},api:async(p,o)=>{const r=await fetch("/greek/api/"+p,o);const j=await r.json();if(!r.ok)throw Object.assign(Error(j.error),{status:r.status,body:j});return j;},setPage:p=>{const before=pageName;pageName=p;if(before!==p){document.dispatchEvent(new CustomEvent("lexi:page-leave",{detail:{page:before}}));if(before==="weak")lexiWeak.onLeave();}document.getElementById("exam-view").hidden=p!=="exam";document.getElementById("weak-view").hidden=p!=="weak";(p==="exam"?LexiExam:lexiWeak).onOpen();}};</script><script src="/greek/board.js"></script><script src="/greek/a1_prep_ui.js"></script><script src="/greek/exam_ui.js"></script><script>LexiUI.shell("ready");LexiExam.onOpen();document.getElementById("nav-exam").onclick=()=>LexiApp.setPage("exam");document.getElementById("nav-weak").onclick=()=>LexiApp.setPage("weak");document.getElementById("lang").onchange=()=>{document.documentElement.lang=LexiUI.lang();document.documentElement.dir=LexiUI.lang()==="ar"?"rtl":"ltr";(pageName==="exam"?LexiExam:lexiWeak).onLanguageChange();};</script></body></html>`;
const files=["styles.css","exam_ui.css","a1_prep_ui.css","ui.js","chapter_picker.js","board.js","a1_prep_ui.js","exam_ui.js"];
const server=http.createServer((req,res)=>{
  const name=req.url.split("?")[0].replace(/^\/greek\//,"");
  if(files.includes(name)){res.writeHead(200,{"Content-Type":name.endsWith(".js")?"application/javascript":"text/css"});res.end(fs.readFileSync(path.join(root,name)));return;}
  res.writeHead(200,{"Content-Type":"text/html; charset=utf-8"});res.end(html);
});
(async()=>{
  await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
  const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
  try{
    const page=await browser.newPage({viewport:{width:320,height:900}}),errors=[],writes=[];
    page.setDefaultTimeout(10000);page.on("pageerror",error=>errors.push(error.message));
    let weak=base(),examError=false,prepError=false,holdWeakGet=null,holdPrepGet=null,stalePractice=false;
    await page.route("**/greek/api/**",async route=>{
      const request=route.request(),url=new URL(request.url()),endpoint=url.pathname.split("/").at(-1),payload=request.method()==="POST"?request.postDataJSON():null;
      assert.ok(["a1-preparation","exam","weak"].includes(endpoint),"No AI or external endpoint");
      const send=(data,status=200)=>route.fulfill({status,contentType:"application/json",body:JSON.stringify(data)});
      if(endpoint==="exam"){assert.equal(payload,null,"Prep opening does not start or submit mocks");return send(examError?{error:"exam_disabled"}:{capabilities:{enabled:false},papers:[],runs:[]},examError?503:200);}
      if(endpoint==="a1-preparation"){
        assert.equal(payload,null,"Preparation loading is read-only");
        const data=fixture(url.searchParams.get("lang")||"en");
        if(holdPrepGet){const gate=holdPrepGet;holdPrepGet=null;gate.enter();await gate.wait;}
        return send(prepError?{error:"temporarily_unavailable"}:data,prepError?503:200);
      }
      if(!payload){
        if(holdWeakGet){const gate=holdWeakGet;holdWeakGet=null;gate.enter();await gate.wait;}
        return send(weak);
      }
      assert.equal(request.headers()["x-lexi-owner"],"synthetic-owner");writes.push(payload);
      if(payload.action==="preparation_start"){
        if(stalePractice){stalePractice=false;return send({error:"preparation_unavailable"},409);}
        assert.ok(/^topic-|^objective-|^dialogue-|^all$/.test(payload.objectiveId));
        weak={...base(),revision:weak.revision+1,skill:"grammar",selectedSkills:["grammar"],selectedChapters:[7],poolSize:4,remaining:4,preparation:{objectiveId:payload.objectiveId,title:"Teacher topic",sectionTitle:"Daily activities"},lesson:active()};
      }else if(payload.action==="preparation_end"){
        weak={...base(),revision:weak.revision+1};
      }else if(payload.action==="pause"){weak.revision++;if(weak.lesson)weak.lesson.paused=true;}
      else if(payload.action==="lesson_start"){weak.revision++;if(weak.lesson)weak.lesson.paused=false;}
      else throw Error("Unexpected action "+payload.action);
      return send(weak);
    });
    const ready=()=>page.locator("[data-prep-topic]").first().waitFor();
    await page.goto("http://127.0.0.1:"+server.address().port+"/greek/#exam");
    await page.locator('[data-prep="open"]').waitFor();await page.locator('[data-prep="open"]').click();await ready();
    assert.equal(writes.length,0,"Reading program and progress does not write or call AI");
    assert.equal(await page.locator("[data-prep-topic]").count(),5);
    assert.equal(await page.locator("[data-prep-dialogue]").count(),6);
    assert.equal(await page.locator("[data-prep-self-check]").count(),12);
    assert.match(await page.locator('[data-prep-topic="topic-1"] [data-prep-evidence]').first().innerText(),/No recent answers/);
    assert.match(await page.locator('[data-prep-topic="topic-2"] [data-prep-evidence]').first().innerText(),/Not practised yet/);
    for(const l of locales){
      await page.selectOption("#lang",l);
      await page.waitForFunction(expected=>document.querySelector("[data-prep-topic] h3")?.textContent===expected,label[l]+" 1");
      assert.equal(await page.locator("[data-prep-root] h1").innerText(),names[locales.indexOf(l)]);
      assert.equal(await page.locator("#exam-view").getAttribute("dir"),l==="ar"?"rtl":"ltr");
      await page.locator("[data-prep-objective]").first().locator("summary").first().click();
      await page.locator(".a1-prep-model").first().locator("summary").click();
      for(const width of [320,1280]){
        await page.setViewportSize({width,height:900});
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),l+" "+width+" horizontal overflow");
        assert.ok(await page.locator("[data-prep-topic]").first().evaluate(el=>el.scrollWidth<=el.clientWidth+1),"Contained topic");
      }
      for(const el of await page.locator(".a1-prep-examples p,.a1-prep-turn p").all()){
        assert.equal(await el.getAttribute("lang"),"el");assert.equal(await el.getAttribute("dir"),"ltr");
      }
      assert.doesNotMatch(await page.locator("[data-prep-root]").innerText(),/undefined|NaN|\{days\}|\{correct\}/);
    }
    await page.selectOption("#lang","en");await page.waitForFunction(()=>document.querySelector('[data-prep-root] h1')?.textContent==="A1 preparation");
    await page.locator("[data-prep-self-check]").first().check();assert.equal(writes.length,0,"Self-checks never grade exercises");
    await page.locator('[data-prep-start="topic-0"]').click();
    await page.locator("#weak-play .lesson-answer-form").waitFor();
    assert.equal(await page.evaluate(()=>pageName),"weak");assert.equal(writes.at(-1).action,"preparation_start");
    assert.equal(await page.locator("#weak-play [data-prep-practice]").count(),1);
    await page.locator('#weak-play [data-prep="return"]').click();await ready();
    assert.equal(writes.at(-1).action,"preparation_end");assert.deepEqual(weak.selectedChapters,[2,4]);
    assert.equal(await page.locator("[data-prep-self-check]").first().isChecked(),false,"Self-check is session-only");
    stalePractice=true;await page.locator('[data-prep-start="topic-0"]').click();
    await page.getByText("The plan has changed. Choose an exercise again.",{exact:true}).waitFor();
    await page.locator('[data-prep="mock"]').click();await page.locator('[data-prep="open"]').waitFor();
    assert.equal(new URL(page.url()).searchParams.has("prep"),false);
    // Disabled/failed mock catalogue still has a functioning preparation entry.
    examError=true;await page.locator("#nav-weak").click();await page.locator("#nav-exam").click();
    await page.locator('[data-prep="open"]').click();await ready();
    // Direct link works without requiring the gated exam catalogue.
    await page.goto("http://127.0.0.1:"+server.address().port+"/greek/?prep=1#exam");await ready();
    prepError=true;await page.locator('[data-prep="refresh"]').click();await page.locator("[data-prep-error]").waitFor({state:"visible"});
    prepError=false;await page.locator('[data-prep="retry"]').click();await ready();
    await page.waitForFunction(()=>document.querySelector("[data-prep-error]")?.hidden);
    // The existing Weak bridge refuses a stale account before any write.
    let release,entered;
    const wait=new Promise(resolve=>{release=resolve;}),seen=new Promise(resolve=>{entered=resolve;});
    holdWeakGet={wait,enter:entered};const before=writes.length;
    await page.locator('[data-prep-start="topic-0"]').click();await seen;
    await page.evaluate(()=>{owner="next-owner";document.dispatchEvent(new Event("lexi:logout"));});
    release();await page.waitForTimeout(100);
    assert.equal(writes.length,before,"No preparation POST after account change");
    assert.equal(await page.evaluate(()=>pageName),"exam","No late navigation for another learner");
    assert.deepEqual(errors,[]);
    console.log("PASS A1 prep UI: 6 locales, 320/1280px, Greek direction, cumulative/recent evidence, six scenario families, no-cost entry despite mock gate, deep link, self-check isolation, real Weak bridge/return, errors and account ownership");
  }finally{await browser.close();await new Promise(resolve=>server.close(resolve));}
})().catch(error=>{console.error(error);process.exitCode=1;});
