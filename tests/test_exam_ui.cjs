/* Exam user-flow acceptance with real UI modules and synthetic API/audio fixtures.
 * No accounts, database, providers, credentials or production requests.
 * NODE_PATH=/tmp/lexi-browser/node_modules node tests/test_exam_ui.cjs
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
const clone=x=>JSON.parse(JSON.stringify(x));
const assets=new Set(["styles.css","exam_ui.css","exam_ui.js","greek_input.js","greek_input.css","ui.js"]);
const names=["Άννα","Νίκος","Ελένη"];
const people=names.map((name,i)=>({id:"p"+i,name}));
const listening=[0,1].map(index=>({id:"listening"+(index+1),audioId:"fixture-"+index,speakers:people,
  facts:people.map((person,i)=>({id:"l"+index+"f"+i,text:"Μένει στην πόλη "+(i+1)+"."}))}));
listening.push({id:"pictures",atlas:"daily",items:Array.from({length:8},(_,i)=>({id:"scene"+i,tile:i})),
  questions:Array.from({length:5},(_,i)=>({id:"pic"+i,audioId:"picture-"+i}))});
const reading=[{id:"profiles",people:Array.from({length:6},(_,i)=>({id:"reader"+i,name:"Όνομα "+(i+1),text:"Κάθε μέρα πηγαίνω στο πάρκο. Μένω κοντά στο σχολείο και διαβάζω ένα βιβλίο."})),
  facts:Array.from({length:6},(_,i)=>({id:"r"+i,text:"Διαβάζει βιβλία. "+(i+1)}))},
  {id:"cloze",instruction:"Κάθε λέξη χρησιμοποιείται μόνο μία φορά. Τρεις λέξεις περισσεύουν.",text:"Το πρωί {{g1}} καφέ. Το απόγευμα μένω στο {{g2}}.",options:[{id:"word1",text:"πίνω"},{id:"word2",text:"πίνεις"},{id:"word3",text:"σπίτι"},{id:"word4",text:"σπίτια"},{id:"word5",text:"πίνουμε"}],gaps:[{id:"g1"},{id:"g2"}]}];
const writing=[1,2].map(i=>({id:"writing"+i,prompt:i===1?"Γράψτε για τους φίλους σας στο μάθημα ελληνικών.":"Γράψτε για μια συνηθισμένη ημέρα σας.",minWords:100,maxWords:250,
  requirements:Array.from({length:4},(_,j)=>({id:"w"+j,text:"Περιγράψτε το θέμα "+(j+1)+".",critical:j===0}))}));
const paper={id:"a1-01",title:"Μια μέρα στην πόλη",version:1,chapters:[1,2,3,4,5,6,7,8,9,10],listening,reading,writing,
  speaking:{id:"speaking",turns:5,opening:"Γεια σου! Πώς σε λένε;",role:"Μιλάς με έναν καινούριο φίλο."}};
const capabilities={enabled:true,audio:true,passThreshold:60,blocks:["understanding","writing","speaking"]};
const owner="synthetic-exam-owner";
let syntheticRunCounter=0;
function freshRun(){
  return {id:(++syntheticRunCounter).toString(16).padStart(32,"b"),paperId:paper.id,paper:clone(paper),revision:1,status:"active",answers:{},essays:{writing1:"",writing2:""},
    speaking:{turn:0,history:[],prompt:paper.speaking.opening,preview:null},jobs:[],capabilities:clone(capabilities)};
}
function mockResult(run){
  const criteria={task:35,intelligibility:22,organization:13,vocabulary:8,grammar:7};
  return {passed:true,blocks:{understanding:70,writing:85,speaking:80},skills:{listening:90,reading:40,writing:85,speaking:80},average:78.3,
    transcriptEdited:true,assessmentBasis:"confirmed_transcript",
    writing:{score:85,essays:writing.map(spec=>({id:spec.id,score:85,criteria,summary:"Тема раскрыта.",requirements:[{met:true,comment:"Есть нужный контекст.",evidence:"Είμαι"}],corrections:[{quote:"είναι",replacement:"είμαι",explanation:"Здесь нужно первое лицо."}],nextSteps:["Добавь связку."]}))},
    speaking:{score:80,summary:"Понимание подтверждено.",criteria:{understanding:34,meaning:25,interaction:15,language:6},turns:[{ordinal:1,comment:"Ответ соответствует вопросу.",evidence:"Γιώργος"}],corrections:[],nextSteps:[]},
    details:[{taskId:"listening1",itemId:"l0f0",answer:run.answers.l0f0||"",expected:"p0",correct:run.answers.l0f0==="p0",evidence:"Είμαι η Άννα."}]};
}
const wav=(()=>{
  const samples=8000,b=Buffer.alloc(44+samples*2);b.write("RIFF",0);b.writeUInt32LE(b.length-8,4);b.write("WAVEfmt ",8);b.writeUInt32LE(16,16);b.writeUInt16LE(1,20);b.writeUInt16LE(1,22);b.writeUInt32LE(8000,24);b.writeUInt32LE(16000,28);b.writeUInt16LE(2,32);b.writeUInt16LE(16,34);b.write("data",36);b.writeUInt32LE(samples*2,40);
  for(let i=0;i<samples;i++)b.writeInt16LE(Math.round(Math.sin(i*2*Math.PI*220/8000)*1000),44+i*2);return b;
})();
function html(){
 return '<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+
  '<link rel="stylesheet" href="/styles.css"><link rel="stylesheet" href="/greek_input.css"><link rel="stylesheet" href="/exam_ui.css"></head>'+
  '<body><div class="site"><main><label for="lang">Interface</label><select id="lang">'+locales.map(x=>'<option value="'+x+'">'+x+'</option>').join("")+'</select><section id="exam-view"></section></main></div>'+
  '<script src="/ui.js"></script><script src="/greek_input.js"></script>'+
  '<script>window.mockOwner="'+owner+'";window.mockLoggedIn=true;window.LexiApp={loggedIn:()=>window.mockLoggedIn,accountKey:()=>window.mockOwner,currentLang:()=>document.getElementById("lang").value,requireLogin:()=>{},reconcileAccount:()=>{},api:async(path,options={})=>{const response=await fetch("/greek/api/"+path,options);const data=await response.json();if(!response.ok){const error=new Error(data.error||"error");error.status=response.status;error.body=data;throw error;}return data;}};window.LexiUI.shell("ready");</script>'+
  '<script src="/exam_ui.js"></script><script>document.getElementById("lang").addEventListener("change",()=>{const language=document.getElementById("lang").value;document.documentElement.lang=language;document.documentElement.dir=language==="ar"?"rtl":"ltr";window.LexiExam.onLanguageChange();});window.LexiExam.onOpen();</script></body></html>';
}
const server=http.createServer((request,response)=>{
 const pathname=new URL(request.url,"http://localhost").pathname.slice(1);
 if(assets.has(pathname)){response.writeHead(200,{"Content-Type":pathname.endsWith(".js")?"application/javascript; charset=utf-8":"text/css; charset=utf-8"});response.end(fs.readFileSync(path.join(root,pathname)));return;}
 if(pathname.startsWith("greek/exam-media/")){response.writeHead(200,{"Content-Type":"audio/wav","Content-Length":wav.length});response.end(wav);return;}
 if(pathname.startsWith("greek/exam-assets/")){response.writeHead(200,{"Content-Type":"image/svg+xml"});response.end('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="400"><rect width="800" height="400" fill="#72a09b"/></svg>');return;}
 response.writeHead(200,{"Content-Type":"text/html; charset=utf-8"});response.end(html());
});
async function noOverflow(page,label){
 const size=await page.evaluate(()=>({view:innerWidth,width:document.documentElement.scrollWidth}));assert.ok(size.width<=size.view+1,label+": "+JSON.stringify(size));
}
async function shot(page,name){if(artifactDir){fs.mkdirSync(artifactDir,{recursive:true});await page.screenshot({path:path.join(artifactDir,name+".png"),fullPage:true});}}
const by=(page,key)=>page.locator('[data-exam="'+key+'"]');
async function go(page,index){await by(page,"step-"+index).click();await page.locator('[data-exam-task="'+index+'"]').waitFor();}
(async()=>{
 await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
 const base="http://127.0.0.1:"+server.address().port;
 const browser=await chromium.launch({headless:true,args:["--no-sandbox"]});
 const context=await browser.newContext({viewport:{width:1280,height:1000},locale:"en",colorScheme:"light"});
 await context.addInitScript(()=>{
   window.micMode="granted";window.stoppedTracks=0;
   Object.defineProperty(navigator,"mediaDevices",{configurable:true,value:{getUserMedia:async()=>{
     if(window.micMode==="denied")throw new DOMException("Permission denied","NotAllowedError");
     if(window.micMode==="deferred")await new Promise(resolve=>window.releaseMic=resolve);
     return {getTracks:()=>[{stop:()=>window.stoppedTracks++}]};
   }}});
   class Recorder extends EventTarget{
     static isTypeSupported(){return true}
     constructor(stream,options){super();this.mimeType=options.mimeType;this.state="inactive"}
     start(){this.state="recording"}
     stop(){if(this.state!=="recording")return;this.state="inactive";this.dispatchEvent(new BlobEvent("dataavailable",{data:new Blob([new Uint8Array(512)],{type:this.mimeType})}));this.dispatchEvent(new Event("stop"))}
   }
   window.MediaRecorder=Recorder;
 });
 const page=await context.newPage();page.setDefaultTimeout(10000);
 const errors=[],calls=[];page.on("pageerror",error=>errors.push(error.stack||error.message));
 let run=freshRun(),conflictNextSave=false,dropNextSave=false,apiState="normal",jobCounter=0,releaseRequest;
 const catalog=()=>({papers:Array.from({length:20},(_,i)=>({id:"a1-"+String(i+1).padStart(2,"0"),title:i===0?paper.title:"Δοκιμή "+(i+1),chapters:paper.chapters,mediaReady:i!==19})),runs:[],capabilities});
 await page.route("**/greek/api/exam**",async route=>{
  const request=route.request(),url=new URL(request.url()),method=request.method(),body=method==="POST"&&!url.pathname.endsWith("/audio")?request.postDataJSON():null;
  calls.push({method,path:url.pathname,body,headers:request.headers()});
  if(apiState==="late"){await new Promise(resolve=>releaseRequest=resolve);}
  if(url.pathname.endsWith("/audio")){
    run.revision++;const id="asr-"+(++jobCounter);run.jobs=[{id,status:"queued",kind:"asr"}];run.speaking.pendingJobId=id;run.speaking.preview=null;
  }else if(method==="GET"&&url.searchParams.has("runId")){
    if(run.speaking.pendingJobId){const id=run.speaking.pendingJobId;run.speaking.preview={jobId:id,transcript:"Με λένε Γιόργος."};run.speaking.pendingJobId=null;run.jobs=[{id,status:"succeeded",kind:"asr"}];run.revision++;}
  }else if(method==="GET"){await route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(catalog())});return;
  }else if(body?.action==="start"){assert.ok(!("runId"in body),"a fresh attempt must not send old runId");run=freshRun();}
  else if(body?.action==="save"){
    if(conflictNextSave){conflictNextSave=false;run.revision++;await route.fulfill({status:409,contentType:"application/json",body:'{"error":"revision_conflict"}'});return;}
    if(dropNextSave){dropNextSave=false;await route.abort("failed");return;}
    run.answers=clone(body.answers);run.essays=clone(body.essays);run.revision++;
  }else if(body?.action==="confirm_turn"){
    assert.equal(body.jobId,run.speaking.preview.jobId);assert.equal(typeof body.transcript,"string");
    run.speaking.history.push({prompt:run.speaking.prompt,transcript:body.transcript,originalTranscript:run.speaking.preview.transcript,edited:body.transcript!==run.speaking.preview.transcript,reply:"Ωραία!"});
    run.speaking.turn++;run.speaking.preview=null;run.speaking.prompt="Πού μένεις;";run.jobs=[];run.revision++;
  }else if(body?.action==="submit"){run.result=mockResult(run);run.status="completed";run.revision++;}
  else if(body?.action==="erase_run"){run.status="deleted";run.revision++;}
  await route.fulfill({status:200,contentType:"application/json",body:JSON.stringify(clone(run))});
 });
 try{
  await page.goto(base+"/?exam=a1-01");
  await page.locator(".exam-paper-card").first().waitFor();
  assert.equal(await page.locator(".exam-paper-card").count(),20);
  assert.equal(await by(page,"start-a1-20").isDisabled(),true,"missing verified media disables only that paper");
  assert.match(await page.locator(".exam-paper-card").last().innerText(),/готовятся/);
  assert.match(await page.locator(".exam-overview").innerText(),/8 заданий.*3 итоговых блока/s);
  await noOverflow(page,"desktop catalog");await shot(page,"exam-catalog-ru-desktop");
  await by(page,"start-a1-01").click();await page.locator('[data-exam-task="0"]').waitFor();
  assert.equal(await page.locator(".exam-step-nav button").count(),8);
  assert.equal(await page.locator("audio").count(),1);assert.equal(await page.locator(".exam-matrix input").count(),9);
  assert.ok(!await page.locator("#exam-view").innerText().then(x=>x.includes("Είμαι η Άννα.")),"listening transcript is not displayed before grading");
  await page.locator("audio").evaluate(audio=>audio.play());await page.waitForFunction(()=>document.querySelector("audio").currentTime>0);
  await page.locator('[data-answer="l0f0"][value="p0"]').check();await go(page,1);
  assert.equal(run.answers.l0f0,"p0");assert.equal(calls.filter(x=>x.body?.action==="save").at(-1).headers["x-lexi-owner"],owner);
  await go(page,0);assert.equal(await page.locator('[data-answer="l0f0"][value="p0"]').isChecked(),true);
  await go(page,2);assert.equal(await page.locator(".exam-picture").count(),8);assert.equal(await page.locator(".exam-picture-question").count(),5);
  await page.waitForFunction(()=>document.querySelector(".exam-picture-grid").getAttribute("aria-busy")==="false");
  assert.equal(await page.locator(".exam-image-error").isVisible(),false);
  await page.locator('[data-answer="pic0"][value="scene3"]').check();await go(page,4);
  assert.equal(await page.locator(".exam-instruction[lang=el]").innerText(),reading[1].instruction,"authored cloze instruction is visible");
  const gap1=page.locator('[data-answer="g1"]'),gap2=page.locator('[data-answer="g2"]');
  await gap1.selectOption("word1");
  assert.equal(await gap1.locator('option[value="word1"]').isEnabled(),true,"own selected word stays available");
  assert.equal(await gap2.locator('option[value="word1"]').isDisabled(),true,"used word cannot fill another gap");
  await gap1.selectOption("word2");
  assert.equal(await gap2.locator('option[value="word1"]').isEnabled(),true,"changing an answer releases its old word");
  assert.equal(await gap2.locator('option[value="word2"]').isDisabled(),true);
  await gap2.selectOption("word1");
  assert.equal(await gap1.locator('option[value="word1"]').isDisabled(),true);
  await gap2.selectOption("");
  assert.equal(await gap1.locator('option[value="word1"]').isEnabled(),true,"clearing an answer releases its word");
  await gap1.selectOption("word1");await gap2.selectOption("word3");await go(page,5);
  const longEssay=Array(260).fill("Είμαι").join(" ");
  await page.locator("#exam-essay").fill(longEssay);
  await go(page,6);assert.equal(run.essays.writing1,longEssay);
  const secondEssay=Array(110).fill("Μένω").join(" ");
  await page.locator("#exam-essay").fill(secondEssay);await go(page,5);
  assert.equal(await page.locator("#exam-essay").inputValue(),longEssay,"two independent essay drafts survive navigation");
  const localeTitles=[];
  for(const locale of locales){
    await page.locator("#lang").selectOption(locale);await page.setViewportSize({width:320,height:820});
    assert.equal(await page.locator("#exam-essay").inputValue(),longEssay,"locale preserves essay "+locale);
    assert.equal(await page.locator("#exam-essay").getAttribute("dir"),"ltr");
    localeTitles.push(await page.locator(".exam-task-heading h2").innerText());
    await noOverflow(page,"320px writing "+locale);
    if(locale==="ar"){await shot(page,"exam-writing-ar-320");}
  }
  assert.equal(new Set(localeTitles).size,6,"six actual UI translations");
  await page.locator("#lang").selectOption("ru");
  const changed="Δοκιμή "+longEssay;
  conflictNextSave=true;await page.locator("#exam-essay").fill(changed);await by(page,"next").click();
  await page.locator('[role="alert"]').waitFor();
  assert.equal(await page.locator("#exam-essay").inputValue(),changed,"409 must keep local draft");
  await by(page,"retry-save").click();await page.waitForFunction(()=>!document.querySelector('[data-exam-errors] [role="alert"]'));
  assert.equal(run.essays.writing1,changed,"explicit retry saves preserved draft");
  await go(page,0);await noOverflow(page,"320px listening matrix");
  await go(page,3);await noOverflow(page,"320px reading profiles and six-column matrix");
  await go(page,4);await noOverflow(page,"320px cloze");
  assert.equal(await gap1.inputValue(),"word1","cloze draft resumes");
  assert.equal(await gap2.inputValue(),"word3");
  assert.equal(await gap1.locator('option[value="word3"]').isDisabled(),true,"one-use rule survives navigation");
  assert.equal(await gap2.locator('option[value="word1"]').isDisabled(),true);
  await go(page,7);
  await page.evaluate(()=>window.micMode="denied");await by(page,"record").click();await page.locator('[role="alert"]').waitFor();
  assert.match(await page.locator('[role="alert"]').innerText(),/микрофону/);
  assert.equal(calls.filter(x=>x.path.endsWith("/audio")).length,0,"denied mic sends no audio");
  await page.evaluate(()=>window.micMode="granted");
  for(let turn=0;turn<5;turn++){
    await by(page,"record").click();await by(page,"stop-recording").click();await by(page,"send-audio").waitFor();
    assert.equal(calls.filter(x=>x.path.endsWith("/audio")).length,turn,"audio stays local until Send");
    await by(page,"send-audio").click();await page.locator("#exam-transcript").waitFor();
    const corrected="Με λένε Γιώργος. "+turn;
    await page.locator("#exam-transcript").fill(corrected);
    if(turn===0){
      await page.locator("#lang").selectOption("en");assert.equal(await page.locator("#exam-transcript").inputValue(),corrected,"transcript correction survives locale render");
      await page.locator("#lang").selectOption("ru");
    }
    await by(page,"confirm-turn").click();
    await page.waitForFunction(n=>document.querySelectorAll(".exam-history-entry").length===n,turn+1);
    assert.equal(run.speaking.history.at(-1).transcript,corrected);
    assert.equal(await page.locator(".exam-latest-exchange .exam-history-reply").isVisible(),true,"AI reply must be visible before next answer");
    assert.equal(await page.locator(".exam-latest-exchange .exam-history-reply").innerText(),"Ωραία!");
    assert.equal(await page.locator(".exam-latest-answer").innerText(),corrected);
  }
  assert.equal(run.speaking.turn,5);
  assert.equal(await by(page,"submit").isEnabled(),true,"missing objective answers may be submitted with warning; >250 words are advisory");
  await noOverflow(page,"320px completed dialogue");await shot(page,"exam-dialogue-ru-320");
  page.once("dialog",dialog=>{assert.match(dialog.message(),/0 баллов/);dialog.accept();});
  await by(page,"submit").click();await page.locator(".exam-result-hero").waitFor();
  assert.equal(await page.locator(".exam-score").count(),3,"only three aggregate pass blocks");
  assert.match(await page.locator(".exam-result-hero").innerText(),/Экзамен сдан/);
  assert.match(await page.locator(".exam-result-hero").innerText(),/чтение: 40%/,"reading diagnostic below60 does not independently fail");
  assert.equal(await page.locator(".exam-essay-review").count(),2);
  assert.equal(await page.locator(".exam-feedback").filter({has:page.locator("h2",{hasText:"Сочинение"})}).count(),2);
  assert.match(await page.locator("#exam-view").innerText(),/подтверждённом тексте/);
  await noOverflow(page,"320px result");await page.setViewportSize({width:1280,height:1000});await shot(page,"exam-result-ru-desktop");
  const finishedRunId=run.id;
  await by(page,"new-attempt").click();await page.locator('[data-exam-task="0"]').waitFor();
  assert.notEqual(run.id,finishedRunId,"fresh attempt has a distinct server id");
  assert.equal(run.status,"active");assert.equal(Object.keys(run.answers).length,0);
  await go(page,7);await page.evaluate(()=>window.micMode="deferred");await by(page,"record").click();
  await page.waitForFunction(()=>typeof window.releaseMic==="function");
  await page.evaluate(()=>{window.mockOwner="other-owner";document.dispatchEvent(new CustomEvent("lexi:page-leave",{detail:{reason:"account_changed",page:"exam"}}));window.releaseMic();});
  await page.waitForFunction(()=>window.stoppedTracks>=6);
  assert.equal(await page.locator("#exam-view").innerText(),"","owner change clears the former attempt");
  assert.equal(await page.evaluate(()=>sessionStorage.getItem("lexi-exam-draft-v2")),null,"logout/account change removes local draft");
  assert.deepEqual(errors,[],"no uncaught UI errors");
  console.log("PASS exam UI: 20 papers, 8 tasks, real audio controls, image matching, one-use cloze words, independent essays, 6 locales/320px/RTL, conflict-safe draft, explicit mic+ASR confirmation, 3-block report and owner-change cleanup.");
 }catch(error){
  await shot(page,"exam-ui-failure").catch(()=>{});console.error(error);console.error("Frontend errors:",errors);process.exitCode=1;
 }finally{
  if(releaseRequest)releaseRequest();await context.close();await browser.close();await new Promise(resolve=>server.close(resolve));
 }
})().catch(error=>{console.error(error);process.exitCode=1;server.close();});
