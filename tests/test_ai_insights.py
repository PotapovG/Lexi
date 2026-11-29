"""Synthetic longitudinal evidence, ledger, retention and real-practice contracts."""
import copy
import datetime as dt
import json
from pathlib import Path
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_learning_reliability import IsolatedDatabase
from test_ai_service import Clock
import server
import ai_insights as insights
import ai_insights_rules as rules
import ai_service
from ai_provider import ProviderError


def answer(context):
    patterns=context['patterns'][:3]
    return dict(overview='Compare the recorded examples with their accepted answers.',
        priorities=[dict(patternId=p['id'],explanation='Compare the chosen answer with the supplied explanation. Use the words in context. Then try another task.',evidenceIds=[p['examples'][0]['id']]) for p in patterns],
        plan=[dict(patternId=p['id'],activity=a,minutes=5,afterDays=d) for p in patterns for a,d in [('practice',0),('transfer',1)]])

class Provider:
    def __init__(self):self.calls=[];self.error=None;self.callback=None
    def text(self,instructions,context,schema,**kwargs):
        self.calls.append(copy.deepcopy(context))
        if self.callback:self.callback()
        if self.error:raise self.error
        return answer(context),{'input_tokens':100,'output_tokens':100}

class InsightsTests(IsolatedDatabase):
    def setUp(self):
        super().setUp();self.clock=Clock();self.provider=Provider()
        self.config=ai_service.Config(stage='enabled',key='synthetic-never-sent',features=frozenset({'summary'}))
        self.service=ai_service.Service(server.conn,server,self.folder.name,self.config,self.provider,self.clock)
        self.cards=[c for c in server.PRACTICE_ALL if c['kind']=='word' and c.get('chapter')==1][:8]
        self.assertGreaterEqual(len(self.cards),6)
        self.runs=[];self.weak=[];self.n=0
    def tearDown(self):self.service.close();super().tearDown()
    def seed(self,count=1,*,cards=None,weak=False,age=0,correct=False,mutate=None,known=True):
        for _ in range(count):
            self.n+=1;self.clock.value+=2;rid='synthetic-insights-%04d'%self.n
            stamp=dt.datetime.fromtimestamp(self.clock()-age-1,dt.timezone.utc).isoformat(timespec='seconds')
            evidence=[]
            for i,c in enumerate(cards or self.cards[:4]):
                evidence.append(dict(ordinal=i,cardId=c['id'],printedChapter=c.get('chapter',1),
                    firstSubmission=True,assisted=None,question=dict(kind=c['kind'],type='quiz',prompt=c.get('gr',''),direction='gr-ru'),
                    selected='synthetic incorrect answer' if not correct else c.get('en',''),result=dict(correct=correct,answer=c.get('en','accepted answer'))))
            snap=dict(runId=rid,chapter=max(c.get('chapter',1) for c in cards or self.cards[:4]),evidenceComplete=True,evidence=evidence)
            if mutate:mutate(snap)
            if known:(self.weak if weak else self.runs).append({'runId':rid})
            with server.conn() as db:
                db.execute("INSERT INTO lesson_evidence_runs VALUES(?,?,0,1,'synthetic','synthetic',?,0,?,?,?)",(self.uid,rid,len(evidence),stamp,stamp,json.dumps(snap)))
                for name,key,values in [('board','lessons',self.runs),('weak','results',self.weak)]:
                    db.execute("INSERT OR REPLACE INTO learning_tracks VALUES(?,?,'shared',0,?)",(self.uid,name,json.dumps({'schema':2,key:values})))
        return rid
    def current(self,lang='en'):
        with server.conn() as db:return insights.build(db,self.uid,server,lang,self.clock())
    def options(self):return self.service.insights_options(self.uid,'en')
    def generate(self,op=None,retry=None):return self.service.insights(self.uid,'en',op or str(uuid4()),self.current()['fingerprint'],retry)
    def row(self,jid):
        with server.conn() as db:return dict(db.execute('SELECT * FROM ai_jobs WHERE id=?',(jid,)).fetchone())
    def test_first_report_requires_ten_real_recent_ordinary_lessons(self):
        self.seed(9);self.seed(4,weak=True);self.seed(1,age=31*86400);self.seed(1,known=False)
        self.assertFalse(self.current()['ready']);self.assertEqual(self.current()['context']['period']['lessons'],9)
        self.seed();c=self.current();self.assertTrue(c['ready']);self.assertEqual(c['context']['period']['practiceRuns'],4)
        with server.conn() as db:self.assertFalse(insights.build(db,'other',server,'en',self.clock())['ready'])
        self.assertEqual(self.provider.calls,[])
    def test_skipped_unknown_assisted_and_incomplete_do_not_count(self):
        def unusable(s):
            s['evidence'][0]['skipped']=True;s['evidence'][1]['unverified']=True
            s['evidence'][2]['assisted']=True;s['evidence'][3]['firstSubmission']=False
        self.seed(10,mutate=unusable);self.seed(mutate=lambda s:s.update(evidenceComplete=False))
        self.seed(cards=[dict(id='cyq_fake',kind='word',chapter=1)])
        c=self.current();self.assertEqual(c['events'],[]);self.assertEqual(c['context']['period']['excludedRuns'],12)
    def test_distinct_task_gate_deduplicates_same_run_and_recognition(self):
        def duplicate(s):s['evidence']+=copy.deepcopy(s['evidence'])
        self.seed(10,cards=self.cards[:2],mutate=duplicate)
        c=self.current();self.assertEqual(len(c['events']),20);self.assertEqual(c['reason'],'patterns')
        self.seed(cards=self.cards[2:3]);self.assertTrue(self.current()['ready'])
        self.seed(2,mutate=lambda s:[x['question'].update(typedAnswer=True) for x in s['evidence']])
        self.assertEqual({p['responseType'] for p in self.current()['context']['patterns']},{'typed','choice'})
    def test_actual_lexicon_life_dialogue_and_scope(self):
        word=dict(server.vocab.VOCAB[0],kind='lexicon',chapter=1)
        scene=dict(server._life.SCENES[0],kind='life')
        dialogue=next(c for c in server.PRACTICE_ALL if c['kind']=='dialogue' and c['chapter']==1)
        self.seed(cards=[word,scene,dialogue],mutate=lambda s:s['evidence'][2]['question'].update(dialogueLines=['Καλημέρα.','Γεια σου.']))
        c=self.current();self.assertEqual(len(c['events']),3);self.assertIn('\n',c['events'][2]['source']['prompt'])
        self.assertEqual(c['events'][0]['target'],'lex:'+word['gr'].casefold())
        self.seed(cards=[self.cards[0]],mutate=lambda s:s.update(summary={'selectedChapters':[3]}))
        self.assertEqual(len(self.current()['events']),3)
    def test_pattern_repair_needs_errors_across_lessons(self):
        self.seed(10,correct=True);self.seed()
        self.assertEqual(self.current()['context']['patterns'][0]['mode'],'consolidate')
        self.seed();self.assertEqual(self.current()['context']['patterns'][0]['mode'],'repair')
    def test_changed_locale_never_uses_grammar_instruction_as_translation(self):
        card=next(c for c in server.PRACTICE_ALL if c.get('group')=='possessive')
        def bilingual(s):
            s['evidence'][0]['result'].update(clozeGreek=card['prompt'].replace('___',card['correct']),
                clozeTranslation='Проверенный исходный перевод.',clozeTranslationLang='ru')
        self.seed(cards=[card],mutate=bilingual)
        self.assertEqual(self.current('ru')['events'][0]['source']['translation'],'Проверенный исходный перевод.')
        self.assertEqual(self.current('en')['events'][0]['source']['translation'],'')
    def test_contract_binds_examples_plan_counts_and_rejects_fabrication(self):
        self.seed(10);context=self.current()['context'];good=answer(context)
        result=insights.validate(good,context)
        self.assertEqual(result['priorities'][0]['counts']['answers'],40)
        self.assertEqual(result['plan'][0]['skill'],'words')
        for mutation in [lambda v:v.update(overview='You scored 99%'),lambda v:v.update(overview='<script>x</script>'),
                         lambda v:v['priorities'][0].update(evidenceIds=['other']),
                         lambda v:v['priorities'][0].update(explanation='Εξωπραγματικός'),
                         lambda v:v['plan'][0].update(afterDays=3),lambda v:v['plan'][0].update(minutes=True)]:
            bad=copy.deepcopy(good);mutation(bad)
            with self.assertRaises(ValueError):insights.validate(bad,context)
    def test_cached_concurrent_generation_refresh_and_operation_identity(self):
        self.seed(10);op=str(uuid4())
        with ThreadPoolExecutor(max_workers=3) as pool:jobs=list(pool.map(lambda _:self.generate(),range(3)))
        self.assertEqual(len({j['id'] for j in jobs}),1)
        job=self.generate(op);self.service.process_one()
        self.assertEqual(self.generate(op)['id'],job['id']);self.assertEqual(len(self.provider.calls),1)
        self.assertEqual(self.options()['report']['status'],'succeeded')
        self.assertFalse(self.options()['canGenerate']);self.seed(2)
        with self.assertRaisesRegex(ai_service.AIError,'insights_refresh_locked'):self.generate()
        self.seed();self.assertTrue(self.options()['canGenerate'])
        other=self.generate();self.assertNotEqual(other['id'],job['id'])
        with server.conn() as db:self.assertEqual(db.execute('SELECT count(*) FROM ai_jobs').fetchone()[0],2)
    def test_failure_retry_unknown_reservation_shared_budget(self):
        self.seed(10);self.provider.error=ProviderError('transport_unknown',uncertain=True)
        first=self.generate();self.service.process_one();self.assertEqual(self.row(first['id'])['status'],'unknown')
        self.assertIsNone(self.row(first['id'])['actual']);self.assertTrue(self.options()['canRetry'])
        op=str(uuid4());second=self.generate(op,first['id']);self.assertEqual(self.generate(op,first['id'])['id'],second['id'])
        self.provider.error=None;self.service.process_one();self.assertEqual(self.row(second['id'])['status'],'succeeded')
        self.seed()
        with self.assertRaisesRegex(ai_service.AIError,'insights_changed'):self.generate(retry=first['id'])
        self.config.daily_jobs=2;self.seed(3)
        with self.assertRaisesRegex(ai_service.AIError,'ai_daily_limit'):self.generate()
    def test_expiry_erasure_revocation_and_cost_receipt(self):
        self.seed(10,age=29*86400);job=self.generate();self.service.process_one()
        self.clock.value+=86400;self.service.collect()
        r=self.row(job['id']);self.assertEqual(r['status'],'deleted');self.assertIsNone(r['payload']);self.assertIsNotNone(r['actual'])
        self.seed(10);second=self.generate();self.config.stage='disabled';self.service.process_one()
        self.assertEqual(self.row(second['id'])['status'],'cancelled');self.assertEqual(len(self.provider.calls),1)
        self.config.stage='enabled';third=self.generate(retry=second['id'])
        self.provider.callback=lambda:self.service.erase(self.uid)
        self.service.process_one();self.assertEqual(self.row(third['id'])['status'],'deleted')
        self.assertIsNone(self.options()['report']);self.assertFalse(self.current()['ready'])
        with server.conn() as db:self.assertEqual(len(json.loads(db.execute("SELECT data FROM learning_tracks WHERE name='board'").fetchone()[0])['lessons']),20)
    def test_unseen_semantic_targets_only_for_followup(self):
        self.seed(10);current=self.current();pid=current['context']['patterns'][0]['id']
        report=dict(sources=current['sources'],priorityIds=[pid],seenTargets={pid:[e['target'] for e in current['events']]})
        self.seed(2,cards=self.cards[:2]+self.cards[4:8],correct=True)
        f=insights.followup(report,self.current())[0]
        self.assertEqual(f['repeatedAnswers'],4);self.assertEqual(f['newContexts']['answers'],8);self.assertTrue(f['sufficient'])
    def test_six_locale_rule_sources_and_bounded_context(self):
        self.seed(10)
        for lang in rules.LANGUAGES:
            c=self.current(lang)['context'];self.assertEqual(c['interfaceLanguage'],lang)
            self.assertLessEqual(len(json.dumps(c,ensure_ascii=False).encode()),36000)
            if lang!='en':self.assertNotEqual(c['patterns'][0]['rule'],self.current('en')['context']['patterns'][0]['rule'])

if __name__=='__main__':unittest.main()
