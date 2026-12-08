/* Real isolated server and one synthetic account; reproduce a saved pre-fix choice. */
"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path");
const {spawnSync}=require("node:child_process");
const {chromium}=require("playwright");
const base=process.env.LEXI_BASE_URL||"http://localhost:18560";
assert.ok(["localhost","127.0.0.1"].includes(new URL(base).hostname));
assert.ok(process.env.GREEK_DB,"the fixture requires an explicitly isolated database");
const seedSource=[
  "import os,sys,copy,pathlib",
  "import server,board_course as board,study_tracks as tracks",
  "dbpath=pathlib.Path(server.DB).resolve()",
  "allowed=[pathlib.Path('/tmp').resolve()]",
  "if os.environ.get('RUNNER_TEMP'):allowed.append(pathlib.Path(os.environ['RUNNER_TEMP']).resolve())",
  "assert any(dbpath.is_relative_to(root) for root in allowed), 'temporary DB required'",
  "assert dbpath.name.endswith('test_parent_equivalents_ui.sqlite3'), 'dedicated parent fixture DB required'",
  "cid,other_id,lang,nickname=sys.argv[1:]",
  "assert nickname.startswith('Parent QA ')",
  "card,other=server.BY_ID[cid],server.BY_ID[other_id]",
  "assert cid in ('w083','w084','w085','w086')",
  "value=copy.deepcopy(board.DEFAULT)",
  "value.update(position=16,chapterLimit=20,selectedChapters=[3],hasStarted=True)",
  "cards=server.PRACTICE_ALL",
  "with server.conn() as db:",
  " assert db.execute('SELECT COUNT(*) FROM accounts').fetchone()[0]==1, 'one synthetic account only'",
  " row=db.execute('SELECT user_id FROM accounts WHERE nickname=?',(nickname,)).fetchone();assert row",
  " uid=row['user_id']",
  " active=board._build_lesson(value,uid,lang,cards,server.vocab.VOCAB,server.format_question,server._grammar_guard.milestone,False,lambda text:None)",
  " q=board._as_question(card,uid,16,0,lang,server.format_question,lambda text:None,3,cards,'ru-gr')",
  " assert other['gr'] not in q['choices'], 'new questions must avoid the ambiguous distractor'",
  " q['choices']=[card['gr'],other['gr']]+[x for x in q['choices'] if x not in (card['gr'],other['gr'])][:6]",
  " q.update(family='book',review=False,cardIndex=0)",
  " active['items']=[q];active['at']=0;value['active']=active",
  " old=db.execute(\"SELECT revision FROM learning_tracks WHERE user_id=? AND name='board' AND lang='shared'\",(uid,)).fetchone()",
  " tracks._save(db,uid,'board','shared',value,old['revision'] if old else 0)"
].join("\n");
function seed(cid,peer,lang,nickname){
  const r=spawnSync("python3",["-c",seedSource,cid,peer,lang,nickname],{cwd:path.resolve(__dirname,".."),encoding:"utf8"});
  assert.equal(r.status,0,r.stderr);
}
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.LEXI_BROWSER_CHANNEL?{channel:process.env.LEXI_BROWSER_CHANNEL}:{})});
  const page=await browser.newPage({viewport:{width:390,height:844}});
  page.setDefaultTimeout(15000);
  const errors=[];page.on("pageerror",error=>errors.push(error.message));
  const nickname="Parent QA "+Date.now().toString(36);
  const play=page.locator("#board-play");
  const post=action=>page.waitForResponse(r=>r.url().endsWith("/api/board")&&r.request().method()==="POST"&&r.request().postDataJSON()?.action===action);
  try{
    await page.goto(base+"/greek/");
    await page.locator("#auth-gate").waitFor({state:"visible"});
    await page.locator("#auth-lang").selectOption("ru");
    await page.locator("#auth-name").fill(nickname);
    await page.locator("#auth-submit").click();await page.locator("#auth-enter").click();
    await page.locator("#board-map .chapter-picker").waitFor();
    const cases=[
      ["w085","w083","ru","ο πατέρας","ο μπαμπάς"],
      ["w086","w084","ru","η μητέρα","η μαμά"],
      ["w083","w085","en","ο μπαμπάς","ο πατέρας"],
      ["w084","w086","zh","η μαμά","η μητέρα"],
      ["w085","w083","es","ο πατέρας","ο μπαμπάς"],
      ["w086","w084","pt","η μητέρα","η μαμά"]
    ];
    for(let i=0;i<cases.length;i++){
      const [cid,peer,lang,selected,canonical]=cases[i];
      await page.locator("#lang").selectOption(lang);
      await page.waitForFunction(value=>document.documentElement.lang===value,lang);
      seed(cid,peer,lang,nickname);
      await page.reload();
      await page.locator("#board-map .lesson-resume .primary").click();
      await play.locator(".lesson-answer-form").waitFor();
      const choice=play.locator(".lesson-option").filter({has:page.locator("span",{hasText:new RegExp("^"+selected+"$")})});
      await choice.locator('input[type="radio"]').check();
      const pending=post("answer");await play.locator('.lesson-answer-form button[type="submit"]').click();
      const response=await pending;assert.equal(response.status(),200);
      const data=await response.json(),result=data.lastReceipt.feedback;
      assert.equal(result.correct,true);assert.equal(result.answer,selected);
      assert.equal(result.preferredAnswer,canonical);assert.equal(result.lexicalEquivalent,true);
      await play.locator(".lesson-feedback .lesson-correct").waitFor({state:"visible"});
      assert.equal(await play.locator(".lesson-correct-answer").first().textContent(),selected);
      const label=await page.evaluate(()=>window.LexiUI.t("yourAnswer"));
      assert.equal(await play.locator(".lesson-feedback-detail strong").first().textContent(),label);
      assert.ok((await play.locator(".lesson-feedback").textContent()).includes(result.explanation));
      if(i===0){
        for(const width of [320,390,1280]){
          await page.setViewportSize({width,height:844});
          assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
        }
        await page.setViewportSize({width:390,height:844});
        if(process.env.LEXI_ARTIFACT_DIR){
          fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});
          await page.screenshot({path:path.join(process.env.LEXI_ARTIFACT_DIR,"parent-equivalence-feedback-mobile.png"),fullPage:true});
        }
        await page.reload();
        await play.locator(".lesson-feedback .lesson-correct").waitFor({state:"visible"});
        assert.equal(await play.locator(".lesson-correct-answer").first().textContent(),selected);
        assert.ok((await play.locator(".lesson-feedback").textContent()).includes(result.explanation));
      }
      const ack=post("ack_feedback");await play.locator(".lesson-next").click();assert.equal((await ack).status(),200);
      await play.locator(".lesson-summary-actions .secondary").click();
      await page.locator("#board-map").waitFor({state:"visible"});
    }
    assert.deepEqual(errors,[]);
    console.log("PASS parent equivalence: real old-choice grading, selected accepted answer, register note, receipt reload, five locales and 320/390/1280 layout");
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exit(1);});
