/* Synthetic adaptive recommendation UI: no real learner data or provider calls. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),http=require("node:http");
const {chromium}=require("playwright"),root=path.resolve(__dirname,"..");
const locales=["ru","en","zh","ar","es","pt"];
const titles=["Спряжение Γ1 и Γ2","Γ1 and Γ2 conjugation","Γ1 和 Γ2 动词变位","تصريف Γ1 وΓ2","Conjugación Γ1 y Γ2","Conjugação Γ1 e Γ2"];
const heading=["Рекомендуем потренировать","Recommended for you","推荐练习","تدريبات مقترحة لك","Práctica recomendada","Prática recomendada"];
const chapters=[1,3,9].map(id=>({id,title:"Κεφάλαιο "+id,names:Object.fromEntries(locales.map(l=>[l,String(id)])),topics:Object.fromEntries(locales.map(l=>[l,""])),available:true}));
const item={id:"verb:verb_gamma:typed",focus:"verb:verb_gamma",title:titles[1],skill:"grammar",responseType:"typed",chapters:[9],counts:{answers:8,errors:3,targets:4},availableCount:18};
const recommendations={status:"ready",items:[item]};
const summary={index:0,runId:"completed-lesson",name:"Practice",family:"grammar",chapter:9,selectedChapters:[1,3,9],lang:"en",attempts:1,correct:1,errors:0,skips:0,activeSeconds:10,finishedAt:"2026-12-08T12:00:00Z",total:1};
const baseState=()=>({revision:0,selectedChapters:[1,3,9],chapters,emptyScope:false,round:1,nodes:[],roundReady:false,finished:false,roundStats:{lessons:[],lessonsCompleted:0},backlog:{due:0,items:[],byFamily:{}},lastReceipt:null,lesson:null,recommendations:{status:"collecting",items:[]}});
const question={id:"synthetic-grammar",kind:"grammar",type:"quiz",direction:"grammar_fill",chapter:9,practiceSkill:"grammar",prompt:"Εγώ ___ νωρίς.",promptLang:"el",typedAnswer:true,lang:"en"};
const active=()=>({index:0,runId:"recommended-run",name:"grammar",family:"grammar",chapter:9,at:0,cardAt:0,count:1,cardCount:1,attempts:0,correct:0,errors:0,activeSeconds:0,paused:false,selectedChapters:[1,3,9],selectedSkills:["grammar"],question,adaptiveCount:1});
const html='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="stylesheet" href="/styles.css"><body><main class="site" style="max-width:1080px;margin:auto;padding:14px"><header><span class="brand-mark">λ</span><strong>Lexi</strong><select id="lang">'+locales.map(l=>'<option'+(l==="en"?' selected':'')+'>'+l+'</option>').join("")+'</select></header><nav class="tabs"><button id="nav-board">Lessons</button><button id="nav-weak">Weak Points</button></nav><section id="board-view"><div id="board-map"></div><div id="board-play" hidden></div><p id="board-message" role="status" hidden></p></section><section id="weak-view" hidden><div id="weak-map"></div><div id="weak-play" hidden></div><p id="weak-message" role="status" hidden></p></section></main><script src="/ui.js"></script><script src="/chapter_picker.js"></script><script>window.owner="synthetic-owner";window.loggedIn=true;window.pageName="board";window.navigation=[];window.LexiApp={accountKey:()=>owner,loggedIn:()=>loggedIn,setPage:name=>{const previous=pageName;pageName=name;navigation.push(name);document.getElementById("board-view").hidden=name!=="board";document.getElementById("weak-view").hidden=name!=="weak";if(previous!==name)(previous==="board"?lexiBoard:lexiWeak).onLeave();(name==="board"?lexiBoard:lexiWeak).onOpen();},reconcileAccount:()=>{},requireLogin:()=>{}};</script><script src="/board.js"></script><script>LexiUI.shell("ready");lexiBoard.onOpen();document.getElementById("nav-board").onclick=()=>LexiApp.setPage("board");document.getElementById("nav-weak").onclick=()=>LexiApp.setPage("weak");document.getElementById("lang").addEventListener("change",()=>{document.documentElement.lang=LexiUI.lang();document.documentElement.dir=LexiUI.lang()==="ar"?"rtl":"ltr";(pageName==="board"?lexiBoard:lexiWeak).onLanguageChange();});</script></body></html>';
const server=http.createServer((req,res)=>{
  const name=req.url.split("?")[0];
  if(["/styles.css","/board.js","/ui.js","/chapter_picker.js"].includes(name)){
    res.writeHead(200,{"Content-Type":name.endsWith(".js")?"application/javascript":"text/css"});
    res.end(fs.readFileSync(path.join(root,name.slice(1))));return;
  }
  res.writeHead(200,{"Content-Type":"text/html; charset=utf-8"});res.end(html);
});
(async()=>{
  await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
  const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
  try{
    const page=await browser.newPage({viewport:{width:320,height:900}}),errors=[],requests=[];
    page.setDefaultTimeout(8000);page.on("pageerror",error=>errors.push(error.message));
    let board=baseState(),weak={...baseState(),skill:null,selectedSkills:[],skills:["reading","words","listening","grammar","writing","dialogue"],poolSize:0,remaining:0,cycle:1,exhausted:false};
    let rejectRecommendation=false,holdWeakGet=null,holdPost=null;
    const localized=(state,l)=>{const copy=structuredClone(state);for(const r of copy.recommendations.items)if(r.id===item.id)r.title=titles[locales.indexOf(l)]||titles[1];return copy;};
    await page.route("**/greek/api/**",async route=>{
      const req=route.request(),url=new URL(req.url()),namespace=url.pathname.split("/").at(-1),payload=req.method()==="POST"?req.postDataJSON():null;
      assert.ok(["board","weak"].includes(namespace),"No new mode or AI endpoint");
      const send=(value,status=200)=>route.fulfill({status,contentType:"application/json",body:JSON.stringify(value)});
      if(!payload){
        const copy=localized(namespace==="board"?board:weak,url.searchParams.get("lang")||"en");
        if(namespace==="weak"&&holdWeakGet){const gate=holdWeakGet;holdWeakGet=null;gate.enter();await gate.wait;}
        return send(copy);
      }
      requests.push({namespace,payload});
      assert.equal(req.headers()["x-lexi-owner"],"synthetic-owner");
      if(payload.action==="recommendation_start"){
        assert.equal(namespace,"weak");
        if(rejectRecommendation){rejectRecommendation=false;return send({error:"recommendation_unavailable"},409);}
        assert.equal(payload.recommendationId,item.id);
        assert.deepEqual(payload.chapters,[1,3,9],"Use the source selector scope, not an inferred later chapter");
        weak={...weak,revision:weak.revision+1,skill:"grammar",selectedSkills:["grammar"],poolSize:18,remaining:17,lesson:active(),lastReceipt:null};
        if(holdPost){const gate=holdPost;holdPost=null;gate.enter();await gate.wait;}
      }else if(payload.action==="answer"){
        weak.revision++;weak.lesson=null;weak.lastCompletedLesson={...summary,runId:"recommended-run",progressScope:"weak_points"};
        weak.lastReceipt={requestId:payload.requestId,lesson:active(),question,selected:payload.selected,feedback:{correct:true,answer:"σηκώνομαι",lessonComplete:weak.lastCompletedLesson}};
      }else if(payload.action==="ack_feedback"){
        weak.revision++;weak.lastReceipt=null;
      }else if(payload.action==="pause"){
        const target=namespace==="board"?board:weak;target.revision++;if(target.lesson)target.lesson.paused=true;
      }else if(payload.action==="lesson_start"){
        const target=namespace==="board"?board:weak;target.revision++;if(target.lesson)target.lesson.paused=false;
      }else throw Error("Unexpected action: "+payload.action);
      return send(localized(namespace==="board"?board:weak,payload.lang||"en"));
    });
    const ready=selector=>page.waitForFunction(s=>{const buttons=[...document.querySelectorAll(s+" [data-recommendation-start]")];return buttons.length>0&&buttons.every(b=>!b.disabled);},selector);
    const refresh=async namespace=>{await page.evaluate(n=>(n==="board"?lexiBoard:lexiWeak).refresh(),namespace);};
    await page.goto("http://127.0.0.1:"+server.address().port);
    await page.locator("#board-map .lesson-recommendations").waitFor();
    assert.match(await page.locator("#board-map .lesson-recommendations").innerText(),/After you answer/);
    assert.equal(requests.length,0,"Rendering recommendations must not mutate progress or call AI");
    board.recommendations=structuredClone(recommendations);weak.recommendations=structuredClone(recommendations);
    await refresh("board");await ready("#board-map");
    assert.equal(await page.locator("#board-map .lesson-recommendation-evidence").innerText(),"Mistakes in recent answers: 3 of 8 · distinct tasks: 4");
    assert.equal(await page.locator("#board-map .lesson-recommendation-start").getAttribute("aria-describedby"),"recommendations-list-evidence-0");
    for(const l of locales){
      await page.selectOption("#lang",l);await ready("#board-map");
      await page.waitForFunction(value=>document.querySelector("#board-map .lesson-recommendations>h2")?.textContent===value,heading[locales.indexOf(l)]);
      for(const width of [320,1280]){
        await page.setViewportSize({width,height:900});
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),l+" "+width+" horizontal overflow");
        assert.ok(await page.locator("#board-map .lesson-recommendation").evaluate(el=>el.scrollWidth<=el.clientWidth+1),"card containment");
      }
      assert.equal(await page.locator("#board-map .lesson-recommendations").getAttribute("dir"),l==="ar"?"rtl":"ltr");
      assert.doesNotMatch(await page.locator("#board-map .lesson-recommendations").innerText(),/undefined|NaN|\{errors\}/);
      if(process.env.LEXI_ARTIFACT_DIR&&["ru","ar"].includes(l)){
        fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});await page.setViewportSize({width:320,height:1100});
        await page.locator("#board-map .lesson-recommendations").screenshot({path:path.join(process.env.LEXI_ARTIFACT_DIR,"recommendations-"+l+".png")});
      }
    }
    await page.selectOption("#lang","en");await ready("#board-map");
    board.recommendations.items[0].reason='<img src=x onerror="window.injected=true">';
    await refresh("board");await ready("#board-map");
    assert.equal(await page.locator(".lesson-recommendations img").count(),0);
    assert.equal(await page.evaluate(()=>window.injected),undefined);
    delete board.recommendations.items[0].reason;
    board.lastCompletedLesson=summary;await refresh("board");
    await page.locator("#board-map .lesson-latest-result").click();
    assert.equal(await page.locator("#board-play .lesson-recommendation").count(),1,"Recommendations are present after an ordinary lesson");
    await page.locator("#board-play .lesson-summary-actions .secondary").click();
    await page.locator("#nav-weak").click();await ready("#weak-map");
    assert.equal(await page.locator('#weak-map input[name="weak-skill"]:checked').count(),0);
    await page.locator("#weak-map .lesson-recommendation-start").click();
    await page.locator("#weak-play .lesson-answer-form").waitFor();
    assert.equal(requests.filter(x=>x.payload.action==="recommendation_start").length,1,"Recommendation works before manual skill selection");
    assert.match(await page.locator("#weak-play .lesson-adaptive-note").innerText(),/1/);
    await page.locator("#weak-lesson-typed-answer").fill("σηκώνομαι");
    await page.locator("#weak-play .lesson-answer-form button[type=submit]").click();
    await page.locator("#weak-play .lesson-next").click();
    await page.locator("#weak-play .lesson-summary .lesson-recommendation").waitFor();
    assert.equal(await page.locator("#weak-play .lesson-summary h1").innerText(),"Practice result");
    await page.locator("#weak-play .lesson-summary-actions .secondary").last().click();
    await page.locator("#nav-board").click();await ready("#board-map");
    // A cross-view recommendation starts the saved Weak Points run immediately.
    await page.locator("#board-map .lesson-recommendation-start").click();
    await page.locator("#weak-play .lesson-answer-form").waitFor();
    assert.equal(await page.evaluate(()=>pageName),"weak");
    assert.equal(requests.filter(x=>x.payload.action==="recommendation_start").length,2);
    // Stale suggestions are refreshed; they do not become generic network failures.
    await page.locator("#weak-play .lesson-play-top button").click();await ready("#weak-map");
    await page.locator("#nav-board").click();await ready("#board-map");
    rejectRecommendation=true;
    await page.locator("#board-map .lesson-recommendation-start").click();
    await page.getByText("Recommendations have changed. Choose a topic from the updated list.",{exact:true}).waitFor();
    await ready("#board-map");
    // Logout during the revision read cannot mutate the next account.
    let release,entered;
    const wait=new Promise(resolve=>{release=resolve;}),seen=new Promise(resolve=>{entered=resolve;});
    holdWeakGet={wait,enter:entered};
    const before=requests.filter(x=>x.payload.action==="recommendation_start").length;
    await page.locator("#board-map .lesson-recommendation-start").click();await seen;
    assert.equal(await page.locator("#board-map .lesson-recommendation-start").isDisabled(),true);
    await page.evaluate(()=>{owner="next-owner";document.dispatchEvent(new Event("lexi:logout"));});
    release();
    await page.waitForTimeout(100);
    assert.equal(requests.filter(x=>x.payload.action==="recommendation_start").length,before,"No POST after account switch");
    assert.equal(await page.evaluate(()=>pageName),"board","No late navigation into previous learner's run");
    await page.evaluate(()=>{owner="synthetic-owner";document.dispatchEvent(new Event("lexi:logout"));});
    await refresh("board");await ready("#board-map");
    board.recommendations={status:"clear",items:[]};await refresh("board");
    assert.match(await page.locator("#board-map .lesson-recommendations").innerText(),/no repeated mistakes/);
    assert.equal(await page.locator("#board-map .lesson-recommendation-start").count(),0);
    assert.deepEqual(errors,[]);
    console.log("PASS adaptive UI: six locales at 320/1280px, evidence, scope, safe rendering, cold/clear states, summaries, direct practice, stale refresh and account-switch protection");
  }finally{await browser.close();await new Promise(resolve=>server.close(resolve));}
})().catch(error=>{console.error(error);process.exitCode=1;});
