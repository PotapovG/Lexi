/* Synthetic browser regressions for handwritten exam compositions.
 * No accounts, private data, provider calls or external network requests.
 * NODE_PATH=<playwright install>/node_modules node tests/test_exam_photo_ui.cjs
 */
"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const http=require("node:http");
const crypto=require("node:crypto");
const {chromium}=require("playwright");
const root=path.resolve(__dirname,".."),clone=value=>JSON.parse(JSON.stringify(value));
const by=(page,key)=>page.locator('[data-exam="'+key+'"]');
const owner="synthetic-photo-owner",runId="d0c26039-f2b6-4572-9fb5-b2e63ce00d93";
const words="Μένω εδώ. ".repeat(55).trim();
const writing=[1,2].map(n=>({id:"writing"+n,prompt:"Γράψε για την ημέρα σου.",minWords:100,maxWords:250,requirements:[{id:"w1",text:"Πού μένεις;",critical:true}]}));
const matrix=id=>({id,audioId:"fixture-"+id,speakers:[{id:"p1",name:"Άννα"}],facts:[{id:id+"f1",text:"Μένει εδώ."}]});
const paper={id:"a1-01",title:"Μια μέρα",version:2,chapters:[1,2,3,4,5,6,7,8,9,10],
  listening:[matrix("listen1"),matrix("listen2"),{id:"listen3",kind:"pictures",audioId:"fixture-pictures",atlas:"daily",items:[],questions:[]}],
  reading:[{id:"reading1",people:[{id:"p1",name:"Άννα",text:"Μένω εδώ."}],facts:[{id:"r1",text:"Μένει εδώ."}]},{id:"reading2",kind:"cloze",text:"Μένω {{g1}}.",gaps:[{id:"g1"}],options:[{id:"o1",text:"εδώ"}]}],
  writing,speaking:{id:"speaking",turns:5,role:"Μίλησε για την ημέρα σου.",opening:"Πού μένεις;"}};
const capabilities={enabled:true,photo:true,audio:false,maxPhotoBytes:8*1024*1024,maxPhotoSide:2000,maxEssayChars:6000};
let run={id:runId,paperId:paper.id,paper:clone(paper),revision:0,status:"active",answers:{},essays:{writing1:"",writing2:words},
  handwriting:{},speaking:{turn:5,totalTurns:5,phase:"complete",history:[],busy:false},jobs:[],capabilities:clone(capabilities)};
let started=false,photoNumber=0,logicalUploads=0,completeNext=false,failRecognition=false,dropPhotoOnce=false;
const calls=[],receipts=new Map(),photoPosts=[],errors=[];
const securityPolicy=fs.readFileSync(path.join(root,"server.py"),"utf8").match(/self\.send_header\("Content-Security-Policy","([^"]+)"/)[1];
const fixtureSetup='window.mockOwner="'+owner+'";window.LexiApp={loggedIn:()=>true,accountKey:()=>window.mockOwner,currentLang:()=>document.querySelector("#lang").value,api:async(path,options={})=>{const r=await fetch("/api/"+path,options),data=await r.json();if(!r.ok){const e=new Error(data.error);e.status=r.status;e.body=data;throw e;}return data;}};';
const fixtureStart='document.querySelector("#lang").addEventListener("change",()=>{document.documentElement.dir=document.querySelector("#lang").value==="ar"?"rtl":"ltr";window.LexiExam.onLanguageChange();});window.LexiExam.onOpen();';
function html(){
 return '<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+
  '<link rel="stylesheet" href="/styles.css"><link rel="stylesheet" href="/exam_ui.css"><link rel="stylesheet" href="/fixture.css"></head><body><main class="photo-test-main"><select id="lang">'+
  ["ru","en","zh","ar","es","pt"].map(lang=>'<option>'+lang+'</option>').join("")+'</select><section id="exam-view"></section></main>'+
  '<script src="/fixture-setup.js"></script><script src="/exam_ui.js"></script><script src="/fixture-start.js"></script></body></html>';
}
const server=http.createServer((request,response)=>{
 const pathname=new URL(request.url,"http://127.0.0.1").pathname.slice(1);
 if(["exam_ui.js","exam_ui.css","styles.css"].includes(pathname)){
  response.writeHead(200,{"Content-Type":pathname.endsWith(".js")?"application/javascript; charset=utf-8":"text/css; charset=utf-8"});
  response.end(fs.readFileSync(path.join(root,pathname)));return;
 }
 if(pathname==="fixture-setup.js"||pathname==="fixture-start.js"){
  response.writeHead(200,{"Content-Type":"application/javascript; charset=utf-8"});response.end(pathname==="fixture-setup.js"?fixtureSetup:fixtureStart);return;
 }
 if(pathname==="fixture.css"){response.writeHead(200,{"Content-Type":"text/css"});response.end(".photo-test-main{max-width:70rem;margin:auto;padding:1rem}");return;}
 if(pathname){response.writeHead(404);response.end();return;}
 response.writeHead(200,{"Content-Type":"text/html; charset=utf-8","Content-Security-Policy":securityPolicy});response.end(html());
});
function complete(){
 const job=run.jobs.find(job=>job.status==="queued");if(!job)return;
 job.status=failRecognition?"failed":"succeeded";job.error=failRecognition?"photo_unreadable":null;
 run.handwriting[job.taskId]={pendingJobId:null,preview:failRecognition?null:{jobId:job.id,transcript:"Εγω μενω εδο.\nΗ μερα μου.",uncertain:true}};
 run.revision++;completeNext=false;failRecognition=false;
}
async function go(page,index){await by(page,"step-"+index).click();await page.locator('[data-exam-task="'+index+'"]').waitFor();}
async function choose(page,task="writing1",file){
 await page.locator('[data-exam-photo-input="library"]').setInputFiles(file);
 await by(page,"photo-send-"+task).waitFor();
}
async function shot(page,name){
 if(!process.env.LEXI_ARTIFACT_DIR)return;
 fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});
 await page.screenshot({path:path.join(process.env.LEXI_ARTIFACT_DIR,name+".png"),fullPage:true});
}
(async()=>{
 await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));const base="http://127.0.0.1:"+server.address().port;
 const browser=await chromium.launch({headless:true,args:["--no-sandbox"]});
 try{
  const context=await browser.newContext({viewport:{width:390,height:844},serviceWorkers:"block"});
  await context.addInitScript(()=>{
   window.photoURLs=new Set();window.photoPolicyViolations=[];
   document.addEventListener("securitypolicyviolation",event=>window.photoPolicyViolations.push(event.violatedDirective));
   const create=URL.createObjectURL.bind(URL),revoke=URL.revokeObjectURL.bind(URL);
   URL.createObjectURL=value=>{const url=create(value);window.photoURLs.add(url);return url;};
   URL.revokeObjectURL=url=>{window.photoURLs.delete(url);return revoke(url);};
  });
  const page=await context.newPage();page.setDefaultTimeout(10000);page.on("pageerror",error=>errors.push(error.message));
  await page.route("**/*",async route=>{
   const request=route.request(),url=new URL(request.url());
   if(url.origin!==base){await route.abort("blockedbyclient");return;}
   if(!url.pathname.startsWith("/api/exam")){await route.continue();return;}
   const photo=url.pathname==="/api/exam/photo",post=request.method()==="POST";
   const body=post&&!photo?request.postDataJSON():null;
   calls.push({path:url.pathname,method:request.method(),body});
   const reply=(value,status=200)=>route.fulfill({status,contentType:"application/json",body:JSON.stringify(value)});
   if(!post){
    if(completeNext&&url.searchParams.has("runId"))complete();
    return reply(url.searchParams.has("runId")?run:{papers:[{...paper,mediaReady:true}],runs:started?[{id:run.id,paperId:paper.id,status:run.status}]:[],capabilities});
   }
   assert.equal(request.headers()["x-lexi-owner"],owner);
   if(photo){
    const bytes=request.postDataBuffer(),requestId=url.searchParams.get("requestId"),taskId=url.searchParams.get("taskId"),revision=Number(url.searchParams.get("revision"));
    const hash=crypto.createHash("sha256").update(bytes).digest("hex");
    photoPosts.push({requestId,taskId,revision,hash,bytes,mime:request.headers()["content-type"]});
    if(receipts.has(requestId)){assert.equal(receipts.get(requestId),hash);return reply(run);}
    if(revision!==run.revision)return reply({error:"stale_exam_revision"},409);
    receipts.set(requestId,hash);logicalUploads++;const id="ocr-"+(++photoNumber);
    run.jobs.push({id,kind:"ocr",taskId,status:"queued",error:null,retryable:false});
    run.handwriting[taskId]={pendingJobId:id,preview:null};run.revision++;
    if(dropPhotoOnce){dropPhotoOnce=false;return route.abort("connectionreset");}
    return reply(run);
   }
   if(body.action==="start"){started=true;return reply(run);}
   if(body.revision!==run.revision)return reply({error:"stale_exam_revision"},409);
   if(body.action==="save"){run.answers=body.answers;run.essays=body.essays;}
   else if(body.action==="accept_photo"){
    const state=run.handwriting[body.taskId];assert.equal(body.jobId,state.preview.jobId);
    run.essays[body.taskId]=body.append?(run.essays[body.taskId]+"\n\n"+body.text):body.text;
    state.preview=null;
   }else if(body.action==="discard_photo"){
    const state=run.handwriting[body.taskId];if(state?.pendingJobId){const job=run.jobs.find(j=>j.id===state.pendingJobId);job.status="cancelled";}
    run.handwriting[body.taskId]={pendingJobId:null,preview:null};
   }else throw new Error("Unexpected action "+body.action);
   run.revision++;return reply(run);
  });
  await page.goto(base);await by(page,"start-a1-01").click();await go(page,5);
  assert.equal(photoPosts.length,0,"Opening writing never uploads or pays automatically.");
  assert.equal(await page.locator('[data-exam-photo-input="camera"]').getAttribute("capture"),"environment");
  assert.equal(await page.locator('[data-exam-photo-input="library"]').getAttribute("capture"),null);
  const jpeg=Buffer.from(await page.evaluate(()=>{
   const c=document.createElement("canvas");c.width=2800;c.height=1800;const g=c.getContext("2d");g.fillStyle="white";g.fillRect(0,0,c.width,c.height);g.fillStyle="black";g.font="64px sans-serif";g.fillText("Εγω μενω εδο.",100,140);
   return c.toDataURL("image/jpeg",.96).split(",")[1];
  }),"base64");
  const file={name:"synthetic-page.jpg",mimeType:"image/jpeg",buffer:jpeg};
  await page.locator("#exam-essay").fill("Сохранённый черновик");
  await choose(page,"writing1",file);
  assert.equal(photoPosts.length,0,"Selecting a photo only creates a local preview.");
  assert.equal(await page.locator(".exam-photo-preview img").count(),1);
  await page.waitForFunction(()=>{const img=document.querySelector(".exam-photo-preview img");return img?.complete&&img.naturalWidth>0;});
  assert.equal(await page.locator(".exam-photo-preview img").isVisible(),true,"The actual server CSP permits the local image preview.");
  const stored=await page.evaluate(()=>JSON.stringify({...sessionStorage}));
  assert.ok(!stored.includes("data:image")&&!stored.includes("blob:"),"Draft storage never contains a photo.");
  dropPhotoOnce=true;await by(page,"photo-send-writing1").click();await by(page,"retry-request").waitFor();
  await by(page,"retry-request").click();await by(page,"photo-discard-writing1").waitFor();
  assert.equal(logicalUploads,1,"Unknown upload result is replayed with one logical OCR job.");
  assert.equal(photoPosts.length,2);assert.equal(photoPosts[0].requestId,photoPosts[1].requestId);assert.equal(photoPosts[0].hash,photoPosts[1].hash);
  assert.equal(run.essays.writing1,"Сохранённый черновик","The ordinary draft is saved before upload.");
  assert.equal(photoPosts[0].mime,"image/jpeg");assert.equal(photoPosts[0].bytes[0],255);assert.equal(photoPosts[0].bytes[1],216);
  const size=await page.evaluate(async base64=>{
   const raw=Uint8Array.from(atob(base64),c=>c.charCodeAt(0)),bitmap=await createImageBitmap(new Blob([raw],{type:"image/jpeg"}));
   const size=[bitmap.width,bitmap.height];bitmap.close();return size;
  },photoPosts[0].bytes.toString("base64"));
  assert.equal(Math.max(...size),2000,"The browser bounds uploaded dimensions.");
  await go(page,7);assert.equal(await by(page,"submit").isDisabled(),true,"OCR in progress prevents submission.");
  await go(page,5);completeNext=true;await page.locator("#exam-photo-review-writing1").waitFor();
  assert.equal(await page.locator("#exam-photo-review-writing1").inputValue(),"Εγω μενω εδο.\nΗ μερα μου.","OCR mistakes remain unchanged until learner review.");
  await shot(page,"handwriting-review-mobile");
  await page.locator("#exam-photo-review-writing1").fill("Εγω μενω εδώ.\nΗ μερα μου.");
  page.once("dialog",dialog=>dialog.dismiss());await by(page,"photo-use-writing1").click();
  assert.equal(calls.filter(call=>call.body?.action==="accept_photo").length,0,"Replacing existing writing requires a concrete confirmation.");
  page.once("dialog",dialog=>dialog.accept());await by(page,"photo-use-writing1").click();await page.locator("#exam-photo-review-writing1").waitFor({state:"detached"});
  assert.equal(run.essays.writing1,"Εγω μενω εδώ.\nΗ μερα μου.");
  assert.equal(await page.locator("#exam-essay").inputValue(),run.essays.writing1);
  assert.equal(await page.evaluate(()=>window.photoURLs.size),0,"Accepting releases the local photo.");
  await choose(page,"writing1",file);await by(page,"photo-send-writing1").click();completeNext=true;
  await page.locator("#exam-photo-review-writing1").waitFor();await by(page,"photo-append-writing1").click();
  await page.locator("#exam-photo-review-writing1").waitFor({state:"detached"});
  assert.equal(calls.filter(call=>call.body?.action==="accept_photo").at(-1).body.append,true);
  assert.equal(run.essays.writing1,"Εγω μενω εδώ.\nΗ μερα μου.\n\nΕγω μενω εδο.\nΗ μερα μου.","Another page appends without overwriting the first.");
  // Independent review edits survive accepting or discarding the other essay's photo.
  run.handwriting.writing1={pendingJobId:null,preview:{jobId:"review-keep",transcript:"Πρωτο.",uncertain:false}};
  run.handwriting.writing2={pendingJobId:null,preview:{jobId:"review-other",transcript:"Δευτερο.",uncertain:false}};
  run.revision++;await page.evaluate(()=>window.LexiExam.onOpen());
  await page.locator("#exam-photo-review-writing1").fill("Πρωτο διορθωμένο.");
  await go(page,6);page.once("dialog",dialog=>dialog.accept());await by(page,"photo-use-writing2").click();
  await page.locator("#exam-photo-review-writing2").waitFor({state:"detached"});
  await go(page,5);assert.equal(await page.locator("#exam-photo-review-writing1").inputValue(),"Πρωτο διορθωμένο.","Accepting another essay preserves this review's edits.");
  run.handwriting.writing2={pendingJobId:null,preview:{jobId:"review-discard",transcript:"Αλλη σελιδα.",uncertain:false}};
  run.revision++;await page.evaluate(()=>window.LexiExam.onOpen());
  await go(page,6);await by(page,"photo-discard-writing2").click();await page.locator("#exam-photo-review-writing2").waitFor({state:"detached"});
  await go(page,5);assert.equal(await page.locator("#exam-photo-review-writing1").inputValue(),"Πρωτο διορθωμένο.","Discarding another essay preserves this review's edits.");
  await by(page,"photo-discard-writing1").click();await page.locator("#exam-photo-review-writing1").waitFor({state:"detached"});
  // A refused/blurred page does not alter the already saved composition.
  const before=run.essays.writing1;
  await choose(page,"writing1",file);await by(page,"photo-send-writing1").click();failRecognition=true;completeNext=true;
  await page.getByText("Текст на фото не удалось разобрать.",{exact:false}).waitFor();
  assert.equal(run.essays.writing1,before);
  await by(page,"photo-remove-writing1").click();
  // Reject a decompression bomb header before image decoding.
  const bad=Buffer.alloc(32);Buffer.from([137,80,78,71,13,10,26,10]).copy(bad);bad.writeUInt32BE(50000,16);bad.writeUInt32BE(50000,20);
  await page.locator('[data-exam-photo-input="library"]').setInputFiles({name:"oversize.png",mimeType:"image/png",buffer:bad});
  await page.getByText("Фото слишком большое.",{exact:false}).waitFor();assert.equal(logicalUploads,3);
  // All supported locales fit a narrow screen, including right-to-left labels.
  for(const locale of ["ru","en","zh","ar","es","pt"]){
   await page.selectOption("#lang",locale);
   await page.setViewportSize({width:320,height:800});
   const dimensions=await page.evaluate(()=>[innerWidth,document.documentElement.scrollWidth]);
   assert.ok(dimensions[1]<=dimensions[0]+1,locale+" photo controls must not overflow");
   assert.ok((await by(page,"photo-camera-writing1").innerText()).length>0);
  }
  await page.selectOption("#lang","ru");
  // Account changes release previews and ignore a late decode completion.
  await choose(page,"writing1",file);assert.ok(await page.evaluate(()=>window.photoURLs.size)>0);
  await page.evaluate(()=>{window.mockOwner="another-owner";document.dispatchEvent(new CustomEvent("lexi:page-leave",{detail:{reason:"account_changed"}}));});
  assert.equal(await page.evaluate(()=>window.photoURLs.size),0);
  assert.equal(await page.locator("#exam-view").innerText(),"");
  await page.evaluate(()=>{window.mockOwner="synthetic-photo-owner";window.LexiExam.onOpen();});
  await by(page,"resume-"+runId).click();await go(page,5);
  await page.evaluate(()=>{
   const decode=window.createImageBitmap.bind(window);
   window.createImageBitmap=(...args)=>new Promise(resolve=>{window.releasePhoto=()=>decode(...args).then(resolve);});
  });
  await page.locator('[data-exam-photo-input="library"]').setInputFiles(file);
  await page.waitForFunction(()=>typeof window.releasePhoto==="function");
  await page.evaluate(()=>{window.mockOwner="another-owner";document.dispatchEvent(new CustomEvent("lexi:page-leave",{detail:{reason:"account_changed"}}));window.releasePhoto();});
  await page.waitForTimeout(100);
  assert.equal(await page.evaluate(()=>window.photoURLs.size),0,"Late decode cannot recreate a preview after account change.");
  assert.equal(photoPosts.length,4,"No late or background photo was uploaded.");
  assert.deepEqual(errors,[]);
  assert.deepEqual(await page.evaluate(()=>window.photoPolicyViolations),[],"The photo flow respects the real server CSP.");
  console.log("handwritten exam UI: passed (upload/replay, review, append, errors, sizing, locales, account cleanup)");
 }finally{await browser.close();await new Promise(resolve=>server.close(resolve));}
})().catch(error=>{console.error(error);process.exitCode=1;server.close();});
