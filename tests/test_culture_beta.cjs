/* Isolated real server, synthetic learner, full 320-question / 500-word beta. No paid APIs. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const {chromium}=require("playwright");
const base=process.env.LEXI_BASE_URL||"http://localhost:18560";
assert.ok(["localhost","127.0.0.1"].includes(new URL(base).hostname));
const bank=fs.readdirSync(path.join(__dirname,"../content/culture/questions")).flatMap(name=>
  JSON.parse(fs.readFileSync(path.join(__dirname,"../content/culture/questions",name),"utf8")));
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
 const context=await browser.newContext({viewport:{width:390,height:844}});const page=await context.newPage(),errors=[];page.setDefaultTimeout(15000);
 page.on("pageerror",e=>errors.push(e.message));
 const read=endpoint=>page.evaluate(url=>fetch('/greek/api/'+url).then(r=>r.json()),endpoint);
 async function openCulture(){await page.locator('[data-direction="culture"]').click();await page.waitForFunction(()=>document.querySelector('#culture-available').textContent==='320');}
 async function shot(name){if(process.env.LEXI_ARTIFACT_DIR){fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});await page.screenshot({path:path.join(process.env.LEXI_ARTIFACT_DIR,name+'.png')});}}
 try{
  await page.goto(base+'/greek/');await page.locator('#auth-gate').waitFor({state:'visible'});
  await page.locator('#auth-lang').selectOption('ru');await page.locator('#auth-name').fill('Culture QA '+Date.now().toString(36));
  await page.locator('#auth-submit').click();await page.locator('#auth-success').waitFor({state:'visible'});await page.locator('#auth-enter').click();
  await page.waitForFunction(()=>window.LexiApp?.loggedIn()&&!document.querySelector('.site').inert);
  assert.deepEqual(await page.locator('.tabs > button').evaluateAll(xs=>xs.map(x=>x.dataset.page)),['board','tracks','weak','exam']);
  await openCulture();assert.equal(await page.locator('#greek-tabs').isVisible(),false);
  assert.match(await page.locator('#culture-beta').innerText(),/Бета/);
  assert.equal(await page.locator('#culture-exam').isDisabled(),false);
  assert.equal(await page.locator('#culture-topics input:enabled').count(),14);
  for(const locale of ['ru','en','zh','ar','es','pt']){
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
  assert.equal(quiz.questions.length,25);assert.equal(new Set(quiz.questions.map(q=>q.factId)).size,25);
  for(const q of quiz.questions)for(const field of ['answer','answerIndex','correct_index','translations','explanation','source'])assert.ok(!(field in q),field);
  const seen=new Set();let wrongId;
  for(let i=0;i<25;i++){
   await page.locator('#answers button').first().waitFor({state:'visible'});
   const prompt=await page.locator('#question-prompt').innerText(),q=bank.find(q=>q.question_el===prompt);
   assert.ok(q,prompt);assert.ok(!seen.has(q.id));seen.add(q.id);
   const selected=q.options_el[i===0?(q.correct_index+1)%4:q.correct_index];if(i===0)wrongId=q.id;
   if(i===1){
    const hintPromise=page.waitForResponse(r=>r.url().includes('/api/culture/hint?'));
    await page.locator('#culture-wording-button').click();const hint=await (await hintPromise).json();
    assert.equal(hint.assisted,true);assert.equal(hint.optionTranslations.length,4);assert.ok(!('correctIndex' in hint));
    await page.waitForFunction(()=>document.querySelector('#culture-wording-text').innerText.includes(' — '));
   }
   if(q.format==='NEGATIVE'||q.format==='CHRONOLOGY')await shot('culture-'+q.format.toLowerCase());
   const response=page.waitForResponse(r=>r.url().endsWith('/api/answer')&&r.request().method()==='POST');
   await page.locator('#answers button').filter({has:page.getByText(selected,{exact:true})}).click();
   const feedback=await (await response).json();assert.equal(feedback.correct,i!==0);assert.equal(feedback.optionTranslations.length,4);
   await page.locator('.culture-answer-detail').waitFor();assert.ok(await page.locator('.culture-answer-detail a').getAttribute('href'));
   assert.equal(await page.locator('#greek-tabs').isVisible(),false);
   await page.locator('#next').click();
  }
  await page.locator('#finish-now').click();await page.locator('#finished').waitFor({state:'visible'});
  const after=await read('stats');assert.equal(after.attempts,before.attempts);
  await openCulture();const stats=await read('stats?scope=culture');assert.equal(stats.attempts,25);assert.equal(stats.correct,24);assert.equal(stats.assisted,1);assert.equal(stats.masteredFacts,23);assert.equal(stats.weak,1);
  const reviewPromise=page.waitForResponse(r=>r.url().includes('/api/quiz?'));
  await page.locator('[data-culture-pane="mistakes"]').click();await page.locator('#culture-review').click();const review=await (await reviewPromise).json();assert.equal(review.questions.length,1);assert.equal(review.questions[0].id,wrongId);
  await page.locator('#finish-now').click();await page.locator('#finished').waitFor({state:'visible'});
  await page.locator('[data-direction="greek"]').click();assert.equal(await page.locator('#greek-tabs').isVisible(),true);
  await page.locator('.tabs > [data-page="exam"]').click();await page.locator('#exam-view').waitFor({state:'visible'});
  assert.equal(await page.locator('[data-exam="culture-exam"]').count(),0);
  await page.goto(base+'/greek/#culture');await page.locator('#culture-view').waitFor({state:'visible'});
  // The hash can reveal the view before profile bootstrap removes site.inert.
  // A click during that interval is intentionally ignored by the application.
  await page.waitForFunction(()=>!document.querySelector('.site').inert&&window.LexiApp.loggedIn());
  // Deep-link bootstrap opens Study; finish its load before deliberately reopening it.
  await page.waitForFunction(()=>document.querySelectorAll('#culture-theory details').length===14);
  assert.equal(await page.locator('[data-direction="culture"]').getAttribute('aria-current'),'page');
  await page.locator('[data-culture-pane="study"]').click();
  await page.waitForFunction(()=>document.querySelectorAll('#culture-theory details').length===14);
  await page.locator('#culture-theory summary').first().click();assert.ok(await page.locator('#culture-theory p[lang="el"]').first().isVisible());
  await page.locator('[data-culture-pane="vocabulary"]').click();
  await page.waitForFunction(()=>document.querySelectorAll('#culture-dictionary article').length===50);
  // Dictionary rows and vocabulary metadata are independent requests.
  await page.waitForFunction(()=>document.querySelector('#culture-vocab-total')?.textContent==='500');
  assert.equal(await page.locator('#culture-vocab-total').innerText(),'500');
  assert.equal((await read('vocab/meta')).count,1700);
  const dictionary=await read('vocab/words?scope=culture&lang=ru');assert.equal(dictionary.total,500);
  const saveButton=page.locator('#culture-dictionary article').first().locator('button').first();
  await saveButton.click();await page.waitForFunction(()=>document.querySelector('#culture-dictionary article button').getAttribute('aria-pressed')==='true');
  await page.locator('#culture-saved-only').check();await page.waitForFunction(()=>document.querySelectorAll('#culture-dictionary article').length===1);
  await page.locator('#culture-saved-only').uncheck();
  await page.locator('#culture-search').fill(dictionary.words[0].gr);await page.locator('#culture-search-button').click();
  await page.waitForFunction(()=>document.querySelector('#culture-dictionary-status').textContent.includes('Найдено'));
  assert.ok((await read('vocab/words?scope=culture&lang=en&q='+encodeURIComponent(dictionary.words[0].gr))).total>=1);
  await page.locator('#culture-vocab-new').click();await page.locator('#culture-vocab-preview-list .topic-study-row').first().waitFor({state:'visible'});
  assert.equal(await page.locator('#culture-vocab-preview-list .topic-study-row').count(),10);
  assert.equal(await page.locator('#culture-vocab-preview-list .culture-vocab-example').count(),20);
  await page.locator('#culture-vocab-begin').click();
  await page.locator('#culture-vocab-choices input').first().check();await page.locator('#culture-vocab-submit').click();
  await page.locator('#culture-vocab-next').waitFor({state:'visible'});
  const vstats=await read('vocab/meta?scope=culture');assert.equal(vstats.learned,1);
  assert.equal((await read('stats')).attempts,before.attempts);
  await page.reload();await page.locator('#culture-view').waitFor({state:'visible'});
  await page.locator('[data-culture-pane="vocabulary"]').click();await page.locator('#culture-vocab-next').waitFor({state:'visible'});
  assert.equal((await read('vocab/meta?scope=culture')).learned,1);
  await page.locator('#culture-vocab-back').click();
  await page.locator('[data-culture-pane="exam"]').click();await page.locator('#culture-exam').click();
  await page.locator('#culture-exam-grid button').first().waitFor({state:'visible'});
  assert.equal(await page.locator('#culture-exam-grid button').count(),25);
  let attempt=await read('culture/exam');assert.equal(attempt.status,'active');
  assert.equal(new Set(attempt.questions.map(q=>q.id)).size,25);assert.equal(attempt.durationMinutes,45);
  for(const q of attempt.questions)for(const key of ['translation','optionTranslations','correctIndex','source','explanation'])assert.ok(!(key in q),key);
  for(const endpoint of ['culture/materials?lang=en','culture/hint?lang=en&id='+attempt.questions[0].id,'vocab/meta?scope=culture','vocab/lesson?scope=culture&lang=en','vocab/words?scope=culture&lang=en']){
    assert.equal(await page.evaluate(async x=>(await fetch('/greek/api/'+x)).status,endpoint),409,endpoint);
  }
  assert.equal(await page.locator('#culture-wording-wrap').isVisible(),false);
  await page.locator('#culture-exam-flag').click();await page.waitForFunction(()=>document.querySelector('#culture-exam-flag').getAttribute('aria-pressed')==='true');
  await page.reload();await page.locator('#culture-exam-grid button').first().waitFor({state:'visible'});
  assert.equal((await read('culture/exam')).sessionId,attempt.sessionId);
  // A second real tab resumes the same sealed attempt and changes its revision.
  const second=await page.context().newPage();await second.goto(base+'/greek/');await second.locator('#culture-exam-grid button').first().waitFor({state:'visible'});
  await second.locator('#culture-exam-flag').click();await second.waitForFunction(()=>document.querySelector('#culture-exam-flag').getAttribute('aria-pressed')==='false');
  await second.close();await page.reload();await page.locator('#culture-exam-grid button').first().waitFor({state:'visible'});
  for(let i=0;i<25;i++){
    await page.locator('#culture-exam-grid button').nth(i).click();
    const q=attempt.questions[i],original=bank.find(x=>x.id===q.id);
    const answer=original.options_el[i<15?original.correct_index:(original.correct_index+1)%4];
    await Promise.all([
      page.waitForResponse(r=>r.url().endsWith('/api/culture/exam')&&r.request().method()==='POST'),
      page.locator('#answers button').filter({has:page.getByText(answer,{exact:true})}).click()
    ]);
    await page.waitForFunction(n=>document.querySelectorAll('#culture-exam-grid .is-answered').length===n,i+1);
  }
  for(const width of [320,390]){await page.setViewportSize({width,height:844});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));}
  await shot('culture-full-exam-mobile');
  const prior=await read('stats?scope=culture');
  await page.locator('#finish-now').click();await page.locator('#culture-exam-review details').first().waitFor({state:'visible'});
  assert.equal(await page.locator('#culture-exam-review details').count(),25);
  const done=await read('culture/exam');assert.equal(done.score,15);assert.equal(done.passed,true);assert.equal(done.progressRecorded,true);assert.equal(done.history.length,1);
  assert.equal((await read('stats?scope=culture')).attempts,prior.attempts+25);
  assert.equal((await read('stats')).attempts,before.attempts);assert.equal(await page.locator('#review').isVisible(),true);
  await page.locator('#again').click();await page.locator('[data-culture-pane="exam"]').click();
  await page.locator('#culture-exam-history button').first().waitFor({state:'visible'});await page.locator('#culture-exam-history button').first().click();
  await page.locator('#culture-exam-review details').first().waitFor({state:'visible'});
  assert.equal((await read('stats?scope=culture')).attempts,prior.attempts+25);
  page.on('dialog',dialog=>dialog.accept());
  await page.locator('#account-menu summary').click();await page.locator('#account-logout').click();await page.locator('#auth-gate').waitFor({state:'visible'});
  assert.equal(await page.locator('#culture-mastered').innerText(),'0');assert.equal(await page.locator('#culture-weak-count').innerText(),'0');
  assert.equal(await page.locator('#culture-exam-history button').count(),0);
  assert.equal(await page.evaluate(()=>sessionStorage.getItem('lexi-culture-vocab-session-v1')),null);
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({questions:320,vocabulary:500,lessons:14,formats:4,locales:6,layouts:18,greekProgressUnchanged:true,mistakeReview:true,mockScore:15,mockHistory:true,examStudyGuards:true,errors:0}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
