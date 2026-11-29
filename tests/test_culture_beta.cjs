/* Isolated real server, synthetic learner, real 20-question beta. No paid APIs. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const {chromium}=require("playwright");
const base=process.env.LEXI_BASE_URL||"http://localhost:18560";
assert.ok(["localhost","127.0.0.1"].includes(new URL(base).hostname));
const bank=fs.readdirSync(path.join(__dirname,"../content/culture/questions")).flatMap(name=>
  JSON.parse(fs.readFileSync(path.join(__dirname,"../content/culture/questions",name),"utf8")));
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
 const page=await browser.newPage({viewport:{width:390,height:844}}),errors=[];page.setDefaultTimeout(15000);
 page.on("pageerror",e=>errors.push(e.message));
 const read=endpoint=>page.evaluate(url=>fetch('/greek/api/'+url).then(r=>r.json()),endpoint);
 async function openCulture(){await page.locator('[data-direction="culture"]').click();await page.waitForFunction(()=>document.querySelector('#culture-available').textContent==='20');}
 async function shot(name){if(process.env.LEXI_ARTIFACT_DIR){fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});await page.screenshot({path:path.join(process.env.LEXI_ARTIFACT_DIR,name+'.png')});}}
 try{
  await page.goto(base+'/greek/');await page.locator('#auth-gate').waitFor({state:'visible'});
  await page.locator('#auth-lang').selectOption('ru');await page.locator('#auth-name').fill('Culture QA '+Date.now().toString(36));
  await page.locator('#auth-submit').click();await page.locator('#auth-success').waitFor({state:'visible'});await page.locator('#auth-enter').click();
  await page.waitForFunction(()=>window.LexiApp?.loggedIn()&&!document.querySelector('.site').inert);
  assert.deepEqual(await page.locator('.tabs > button').evaluateAll(xs=>xs.map(x=>x.dataset.page)),['board','tracks','weak','exam']);
  await openCulture();assert.equal(await page.locator('#greek-tabs').isVisible(),false);
  assert.match(await page.locator('#culture-beta').innerText(),/Бета/);
  assert.equal(await page.locator('#culture-exam').isDisabled(),true);
  assert.equal(await page.locator('#culture-topics input:enabled').count(),14);
  for(const locale of ['ru','en','ar']){
   await page.locator('#lang').selectOption(locale);
   for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900});
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    assert.equal(await page.locator('#culture-view').getAttribute('lang'),locale==='ru'?'ru':'en');
    assert.equal(await page.locator('#culture-view').getAttribute('dir'),'ltr');
    assert.ok(await page.locator('.culture-stats .tile').evaluateAll(xs=>xs.every(x=>x.scrollWidth<=x.clientWidth+1)),'stat labels fit their tiles');
    if(width===320)await shot('culture-'+locale+'-320');
   }
  }
  await page.locator('#lang').selectOption('ru');await page.setViewportSize({width:390,height:844});
  const before=await read('stats');
  const quizPromise=page.waitForResponse(r=>r.url().includes('/api/quiz?')&&r.request().method()==='GET');
  await page.locator('#culture-start').click();const quiz=await (await quizPromise).json();
  assert.equal(quiz.questions.length,20);assert.equal(new Set(quiz.questions.map(q=>q.factId)).size,20);
  for(const q of quiz.questions)for(const field of ['answer','answerIndex','correct_index','translations','explanation','source'])assert.ok(!(field in q),field);
  const seen=new Set();let wrongId;
  for(let i=0;i<20;i++){
   await page.locator('#answers button').first().waitFor({state:'visible'});
   const prompt=await page.locator('#question-prompt').innerText(),q=bank.find(q=>q.question_el===prompt);
   assert.ok(q,prompt);assert.ok(!seen.has(q.id));seen.add(q.id);
   const selected=q.options_el[i===0?(q.correct_index+1)%4:q.correct_index];if(i===0)wrongId=q.id;
   if(q.format==='NEGATIVE'||q.format==='CHRONOLOGY')await shot('culture-'+q.format.toLowerCase());
   const response=page.waitForResponse(r=>r.url().endsWith('/api/answer')&&r.request().method()==='POST');
   await page.locator('#answers button').filter({hasText:selected}).click();
   const feedback=await (await response).json();assert.equal(feedback.correct,i!==0);assert.equal(feedback.optionTranslations.length,4);
   await page.locator('.culture-answer-detail').waitFor();assert.ok(await page.locator('.culture-answer-detail a').getAttribute('href'));
   assert.equal(await page.locator('#greek-tabs').isVisible(),false);
   await page.locator('#next').click();
  }
  await page.locator('#finished').waitFor({state:'visible'});
  const after=await read('stats');assert.equal(after.attempts,before.attempts);
  await openCulture();const stats=await read('stats?scope=culture');assert.equal(stats.attempts,20);assert.equal(stats.correct,19);assert.equal(stats.weak,1);
  const reviewPromise=page.waitForResponse(r=>r.url().includes('/api/quiz?'));
  await page.locator('#culture-review').click();const review=await (await reviewPromise).json();assert.equal(review.questions.length,1);assert.equal(review.questions[0].id,wrongId);
  await page.locator('#finish-now').click();await page.locator('#finished').waitFor({state:'visible'});
  await page.locator('[data-direction="greek"]').click();assert.equal(await page.locator('#greek-tabs').isVisible(),true);
  await page.locator('.tabs > [data-page="exam"]').click();await page.locator('#exam-view').waitFor({state:'visible'});
  assert.equal(await page.locator('[data-exam="culture-exam"]').count(),0);
  await page.goto(base+'/greek/#culture');await page.locator('#culture-view').waitFor({state:'visible'});
  assert.equal(await page.locator('[data-direction="culture"]').getAttribute('aria-current'),'page');
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({questions:20,formats:4,locales:3,layouts:9,greekProgressUnchanged:true,mistakeReview:true,mockDisabled:true,errors:0}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
