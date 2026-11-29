/* Isolated synthetic Statistics UI: no provider, production or learner records. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),http=require('node:http');
const {chromium}=require('playwright'),root=path.resolve(__dirname,'..');
const report={kind:'insights',interfaceLanguage:'en',overview:'Compare the recorded choices and their meanings.',period:{lessons:10,practiceRuns:2,fromDate:'2026-11-20',toDate:'2026-11-29'},priorities:[{id:'meaning:choice',title:'Words in context',mode:'repair',explanation:'The accepted answer differs in meaning. Compare the examples before trying a new task.',rule:'Check the meaning of the expression in context.',counts:{errors:9,answers:30,targets:8,lessons:10},examples:[{date:'2026-11-29',prompt:'<img src=x onerror="window.injected=true">',selected:'synthetic choice',answer:'accepted example',greek:'Καλημέρα.',translation:'Good morning.',explanation:'Compare the meaning.'}]}],plan:[{patternId:'meaning:choice',skill:'words',chapters:[1,3],title:'Words in context',instruction:'Compare the accepted meanings.',minutes:5,afterDays:0},{patternId:'meaning:choice',skill:'words',chapters:[1,3],title:'Words in context',instruction:'Try a different task.',minutes:5,afterDays:1}]};
const initial=()=>({enabled:true,ready:false,reason:'lessons',period:{lessons:0,practiceRuns:0},requiredLessons:10,refreshLessons:3,newLessons:0,fingerprint:'f'.repeat(64),canGenerate:false,canRetry:false,job:null,report:null,followup:[],accountKey:'synthetic-owner'});
const html=`<!doctype html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="stylesheet" href="/styles.css"><body><main style="max-width:1100px;margin:auto;padding:12px"><select id="lang">${['en','ru','zh','ar','es','pt'].map(x=>'<option>'+x+'</option>').join('')}</select><section id="stats-view"><section id="ai-insights" class="insights-card" hidden></section></section></main><script>
window.owner='synthetic-owner';window.signedIn=true;window.plans=[];window.pages=[];window.reconciles=0;
window.LexiApp={loggedIn:()=>signedIn,accountKey:()=>owner,currentLang:()=>document.querySelector('#lang').value,setPage:p=>pages.push(p),reconcileAccount:()=>{reconciles++;},api:async(p,o)=>{const r=await fetch('/api/'+p,o);const v=await r.json();if(!r.ok){const e=Error(v.error);e.status=r.status;throw e;}if(p==='ai/erase')document.dispatchEvent(new Event('lexi:ai-erased'));return v;}};
window.lexiWeak={applyPlan:async p=>plans.push(p)};</script><script src="/ai_insights_ui.js"></script></body></html>`;
const server=http.createServer((req,res)=>{if(['/styles.css','/ai_insights_ui.js'].includes(req.url)){res.writeHead(200,{'Content-Type':req.url.endsWith('.js')?'application/javascript':'text/css'});res.end(fs.readFileSync(path.join(root,req.url)));return;}res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html);});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
 try{
  const page=await browser.newPage({viewport:{width:360,height:800}}),errors=[];page.setDefaultTimeout(6000);page.on('pageerror',e=>errors.push(e.message));
  let state=initial(),posts=[],ops=new Map(),drop=null,delay=null,fail=false;
  const body=()=>page.locator('#ai-insights');
  const click=key=>page.locator('[data-insight-action="'+key+'"]').click();
  await page.route('**/api/**',async route=>{
   const req=route.request(),url=new URL(req.url()),endpoint=url.pathname.slice(5),payload=req.method()==='POST'?req.postDataJSON():null;
   const send=(v,status=200)=>route.fulfill({status,contentType:'application/json',body:JSON.stringify(v)});
   if(req.method()==='GET'&&endpoint==='ai/insights'){
    const copy=structuredClone(state);if(delay){const p=delay;delay=null;await p;}
    return fail?send({error:'offline'},503):send(copy);
   }
   if(req.method()==='GET'&&endpoint.startsWith('ai/operations/'))return ops.has(endpoint.split('/')[2])?send(ops.get(endpoint.split('/')[2])):send({error:'operation_not_found'},404);
   posts.push({endpoint,payload});
   if(endpoint==='ai/insights'){
    assert.equal(req.headers()['x-lexi-owner'],'synthetic-owner');
    if(drop==='before'){drop=null;return route.abort();}
    const job={id:'synthetic-report',status:'succeeded',result:structuredClone(report),reported:false};
    ops.set(payload.operationId,job);state.job=job;state.report=job;state.canGenerate=false;state.canRetry=false;
    state.followup=[{patternId:'meaning:choice',newContexts:{correct:3,answers:4},repeatedAnswers:7,sufficient:false}];
    if(drop==='after'){drop=null;return route.abort();}return send(job);
   }
   if(endpoint.endsWith('/cancel')){state.job.status='cancelled';state.canRetry=true;return send(state.job);}
   if(endpoint.endsWith('/report')){state.report.reported=true;return send({reported:true});}
   if(endpoint==='ai/erase'){assert.equal(payload.confirm,true);state=initial();return send({deleted:true,ordinaryProgressPreserved:true});}
   throw Error('Unexpected request '+endpoint);
  });
  await page.goto('http://127.0.0.1:'+server.address().port);await page.getByText(/0 \/ 10/).waitFor();assert.equal(posts.length,0);
  state.period.lessons=9;await click('refresh');await page.getByText(/9 \/ 10/).waitFor();assert.equal(await page.locator('[data-insight-action="generate"]').count(),0);
  state.period.lessons=10;state.reason='patterns';await click('refresh');await page.getByText(/not yet enough distinct/).waitFor();assert.equal(posts.length,0);
  state.ready=true;state.canGenerate=true;state.reason='ready';await click('refresh');await page.locator('[data-insight-consent]').waitFor();
  assert.equal(await page.locator('[data-insight-action="generate"]').isDisabled(),true);
  await page.locator('[data-insight-consent]').check();await click('generate');await page.locator('.insights-report').waitFor();assert.equal(posts.length,1);
  await page.locator('.insights-example').first().locator('..').locator('summary').click();
  assert.equal(await page.locator('#ai-insights img').count(),0);assert.equal(await page.evaluate(()=>window.injected),undefined);
  assert.match(await body().innerText(),/new examples to compare/);
  await click('practice-0');assert.deepEqual(await page.evaluate(()=>plans),[{skills:['words'],chapters:[1,3],focus:'meaning'}]);assert.deepEqual(await page.evaluate(()=>pages),['weak']);
  await click('refresh');assert.equal(posts.length,1);assert.match(await body().innerText(),/3 more lessons/);
  for(const lang of ['ru','en','zh','ar','es','pt']){
   await page.selectOption('#lang',lang);await page.locator('.insights-report').waitFor();
   for(const width of [320,1280]){await page.setViewportSize({width,height:900});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),lang+' '+width);}
   assert.doesNotMatch(await body().innerText(),/undefined|NaN/);
   assert.equal(await body().getAttribute('dir'),lang==='ar'?'rtl':'ltr');
   if(process.env.LEXI_ARTIFACT_DIR&&['en','ru','ar'].includes(lang)){
    fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});await page.screenshot({path:path.join(process.env.LEXI_ARTIFACT_DIR,'insights-'+lang+'.png'),fullPage:true});
   }
  }
  await page.selectOption('#lang','en');await page.locator('.insights-report').waitFor();
  state.newLessons=3;state.canGenerate=true;await click('refresh');await page.locator('[data-insight-consent]').check();
  drop='after';await click('generate');await page.locator('[data-insight-action="recover"]').waitFor();const count=posts.length;
  await page.reload();await page.locator('[data-insight-action="recover"]').waitFor();await click('recover');await page.waitForFunction(()=>!document.querySelector('[data-insight-action="recover"]'));assert.equal(posts.length,count);
  state.canGenerate=true;await click('refresh');await page.locator('[data-insight-consent]').check();drop='before';await click('generate');await click('recover');await page.locator('[data-insight-action="resend"]').waitFor();
  const operation=posts.at(-1).payload.operationId;await click('resend');await page.waitForFunction(()=>!document.querySelector('[data-insight-action="recover"]'));assert.equal(posts.at(-1).payload.operationId,operation);
  await click('report');await page.getByText('Report saved',{exact:true}).waitFor();
  state.job={id:'failed-report',status:'unknown'};state.canRetry=true;await click('refresh');await page.getByText(/unknown usage stays reserved/).waitFor();await page.locator('[data-insight-consent]').check();await click('generate');await page.waitForFunction(()=>!document.querySelector('[data-insight-consent]'));assert.equal(posts.at(-1).payload.retryOf,'failed-report');
  fail=true;await click('refresh');await page.waitForFunction(()=>!document.querySelector('.insights-report'));fail=false;await click('refresh');await page.locator('.insights-report').waitFor();
  await page.evaluate(()=>sessionStorage.setItem('lexi-insights-operation:synthetic-owner:ru',JSON.stringify({owner:'synthetic-owner',lang:'ru',body:{operationId:'old-pending'}})));
  await page.getByText('Retention and deletion',{exact:true}).click();await click('erase');assert.notEqual(posts.at(-1).endpoint,'ai/erase');await click('confirm');await page.waitForFunction(()=>!document.querySelector('.insights-report'));await page.getByText(/evidence: 0 \/ 10/).waitFor();
  assert.equal(await page.evaluate(()=>sessionStorage.getItem('lexi-insights-operation:synthetic-owner:ru')),null);
  let release;delay=new Promise(r=>release=r);await click('refresh');await page.evaluate(()=>{signedIn=false;document.dispatchEvent(new Event('lexi:logout'));});release();await page.waitForTimeout(100);assert.equal(await body().isVisible(),false);
  await page.evaluate(()=>{signedIn=true;document.dispatchEvent(new CustomEvent('lexi:page-enter',{detail:{page:'stats'}}));});await body().waitFor({state:'visible'});
  state.accountKey='other-account';await click('refresh');await page.waitForFunction(()=>reconciles===1);assert.equal(await body().isVisible(),false);
  assert.deepEqual(errors,[]);console.log('PASS Statistics thresholds, explicit generation, cached report, plan route, six locales/mobile/RTL, retry/lost response, owner/logout and erasure');
 }finally{await browser.close();await new Promise(r=>server.close(r));}
})().catch(e=>{console.error(e);server.close();process.exitCode=1;});
