"""Full Culture corpus through shared vocabulary/progress engines; synthetic users only."""
import copy
import datetime as dt
import json
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import culture_adapter
import culture_content
import culture_exam
import learning_engine
import server
import vocab_lessons as vocab

ROOT=Path(__file__).parent
NOW=dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
def rid():return str(uuid.uuid4())

class FullCulture(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='lexi-culture-full-')
        self.old_db,self.old_secret=server.DB,server.auth.SECRET_FILE
        server.DB=str(Path(self.tmp.name)/'synthetic.sqlite3')
        server.auth.SECRET_FILE=Path(self.tmp.name)/'pepper'
        server.init_db();self.user='synthetic-culture'
    def tearDown(self):
        server.DB,server.auth.SECRET_FILE=self.old_db,self.old_secret
        self.tmp.cleanup()
    def answer(self,word,**kwargs):
        body=dict(id=word['id'],scope='culture',lang='en',direction='gr-target',selected=word['en'],requestId=rid(),**kwargs)
        with server.conn() as db:return body,server.vocabulary_write(db,self.user,body)
    def start(self,**kwargs):
        with server.conn() as db:return culture_exam.action(db,self.user,dict(action='start',requestId=rid(),lang='en',**kwargs),server.CULTURE_BY_ID,server.CULTURE_CONFIG,now=NOW)
    def test_full_bank_links_original_ids_and_shared_atlas(self):
        bank=culture_content.read_bank(ROOT/'content/culture')
        self.assertEqual([len(x) for x in bank[1:]],[320,320,500,14])
        self.assertEqual(len(vocab.VOCAB),1700)
        self.assertEqual(len({w['gr'] for w in vocab.CULTURE_VOCAB}),500)
        self.assertEqual({q['format'] for q in bank[2]},culture_content.QUESTION_FORMATS)
        self.assertTrue(all(w['questionIds'] for w in [vocab.culture_word_view(w,'en') for w in vocab.CULTURE_VOCAB]))
        self.assertTrue(all(w['resource'].get('base_word_id') in vocab.VOCAB_BY_ID for w in vocab.CULTURE_VOCAB if w['resource'].get('base_word_id')))
        self.assertEqual(sum(bool(w['resource'].get('base_word_id')) for w in vocab.CULTURE_VOCAB),93)
        self.assertTrue(any(server.CULTURE_BY_ID[q['id']]['vocabIds'] for q in json.loads((ROOT/'content/culture/questions/20261114_batch01a.json').read_text())))
        # Vocab back-links are structural references too, not arbitrary unknown IDs.
        invalid=copy.deepcopy(bank);invalid[3][0]['question_ids']=['cyq_missing_9999']
        self.assertTrue(any('unknown question_id' in e for e in culture_content.validate(*invalid)))
        for bad in ('not-a-list',[None]):
            invalid=copy.deepcopy(bank);invalid[0]['publication']['additional_audits']=bad
            self.assertTrue(any('additional_audits' in e for e in culture_content.validate(*invalid)))
    def test_dictionary_search_saved_known_and_owner_isolation(self):
        word=next(w for w in vocab.CULTURE_VOCAB if w['resource'].get('base_word_id'))
        with server.conn() as db:
            base=vocab.VOCAB_BY_ID[word['resource']['base_word_id']]
            vocab.answer(db,self.user,dict(id=base['id'],lang='en',direction='gr-target',selected=base['en']))
            found=vocab.dictionary(db,self.user,'en',ids=word['id'])
            self.assertTrue(found['words'][0]['knownFromGreek'])
            self.assertEqual(found['words'][0]['questionIds'],word['resource']['question_ids'])
            self.assertEqual(vocab.dictionary(db,self.user,'ru',query=word['ru'])['total']>=1,True)
            self.assertTrue(vocab.dictionary(db,self.user,'en',query=word['gr'].upper())['total']>=1)
            self.assertEqual(vocab.dictionary(db,self.user,'en')['total'],500)
            vocab.save_word(db,self.user,dict(scope='culture',id=word['id'],saved=True))
            vocab.save_word(db,self.user,dict(scope='culture',id=word['id'],saved=True))
            self.assertEqual(vocab.dictionary(db,self.user,'en',saved=True)['total'],1)
            self.assertEqual(vocab.dictionary(db,'different-owner','en',saved=True)['total'],0)
            lesson=vocab.lesson(db,self.user,'all','all','en',scope='culture',collection='saved')
            self.assertEqual([w['id'] for w in lesson['words']],[word['id']])
            self.assertEqual(lesson['learned'],0) # Greek knowledge is a badge, not Culture mastery.
            self.assertEqual(db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0],0)
            self.assertTrue(all(w['id'] in vocab.VOCAB_BY_ID for w in vocab.lesson(db,self.user,'all','A1','en')['words']))
            vocab.save_word(db,self.user,dict(scope='culture',id=word['id'],saved=False))
            self.assertEqual(vocab.dictionary(db,self.user,'en',saved=True)['total'],0)
    def test_shared_receipts_mistakes_srs_and_scope(self):
        word=vocab.CULTURE_VOCAB[0]
        with server.conn() as db:
            lesson=vocab.lesson(db,self.user,'all','all','ru',scope='culture')
            self.assertEqual(len(lesson['words']),10)
            self.assertTrue(all(w['id'].startswith('cyv_') and len(w['choices'])==8 for w in lesson['words']))
        body=dict(id=word['id'],scope='culture',lang='en',direction='gr-target',selected='incorrect',srsOptIn=True,requestId=rid())
        with server.conn() as db:first=server.vocabulary_write(db,self.user,body)
        with server.conn() as db:second=server.vocabulary_write(db,self.user,body)
        self.assertEqual(first,{k:v for k,v in second.items() if k!='replayed'});self.assertTrue(second['replayed']);self.assertFalse(first['correct']);self.assertIn('nextReview',first)
        with server.conn() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT attempts FROM vocab_progress').fetchone()[0],1)
            self.assertEqual(learning_engine.status(db,self.user,scope='book')['scheduled'],0)
            review=vocab.lesson(db,self.user,'all','all','en',True,scope='culture')
            self.assertEqual(review['words'][0]['id'],word['id'])
            db.execute("UPDATE srs_schedule SET due_at='2020-01-01T00:00:00+00:00'")
        with server.conn() as db:self.assertEqual(vocab.lesson(db,self.user,'all','all','en',scope='culture',due=True)['words'][0]['id'],word['id'])
        self.assertEqual(server.stats(self.user)['attempts'],0)
        self.assertEqual(server.culture_stats(self.user)['attempts'],0) # question counters exclude vocabulary.
        for altered in ({'scope':'greek'},{'lang':'zh'},{'srsOptIn':'true'},{'id':vocab.VOCAB[0]['id']}):
            with self.assertRaises(ValueError),server.conn() as db:vocab.answer(db,self.user,{**body,**altered})
        before=word['resource'].get('review_due')
        try:
            word['resource']['review_due']='2020-01-01'
            with server.conn() as db:
                self.assertEqual(vocab.dictionary(db,self.user,'en',ids=word['id'])['total'],0)
                self.assertFalse(vocab.lesson(db,self.user,'all','all','en',scope='culture',due=True)['words'])
        finally:word['resource']['review_due']=before
    def test_exam_completion_concurrent_replays_opt_in_and_history_guard(self):
        word=vocab.CULTURE_VOCAB[0]
        body,_=self.answer(word)
        started=self.start(srsOptIn=True)
        with self.assertRaisesRegex(ValueError,'active_culture_exam'),server.conn() as db:server.vocabulary_write(db,self.user,body)
        first=started['questions'][0];card=server.CULTURE_BY_ID[first['id']]
        index=first['choices'].index(card['options'][card['answerIndex']])
        with server.conn() as db:
            answered=culture_exam.action(db,self.user,dict(action='answer',sessionId=started['sessionId'],revision=0,requestId=rid(),questionId=first['id'],selectedIndex=index),server.CULTURE_BY_ID,server.CULTURE_CONFIG,now=NOW)
        def finish(_):
            with server.conn() as db:return culture_exam.action(db,self.user,dict(action='finish',sessionId=started['sessionId'],revision=answered['revision']),server.CULTURE_BY_ID,server.CULTURE_CONFIG,now=NOW)
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(finish,range(2)))
        self.assertEqual([r['score'] for r in results],[1,1]);self.assertTrue(results[0]['progressRecorded'])
        self.assertEqual(len(results[0]['mistakeIds']),24)
        with server.conn() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM attempts WHERE substr(card_key,1,4)='cyq_'").fetchone()[0],25)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM srs_schedule').fetchone()[0],25)
            self.assertEqual(len(culture_exam.get(db,self.user)['history']),1)
        self.assertEqual(server.culture_stats(self.user)['weak'],24)
        self.assertEqual(server.stats(self.user)['attempts'],0)
        with server.conn() as db:start_key=db.execute('SELECT start_key FROM culture_exam_sessions WHERE session_id=?',(started['sessionId'],)).fetchone()[0]
        second=self.start() # Explicit opt-in is per attempt, never silently inherited.
        with self.assertRaisesRegex(ValueError,'active_culture_exam'),server.conn() as db:culture_exam.get(db,self.user,started['sessionId'],now=NOW)
        for body in (dict(action='finish',sessionId=started['sessionId'],revision=0),dict(action='start',requestId=start_key,lang='en')):
            with self.assertRaisesRegex(ValueError,'active_culture_exam'),server.conn() as db:culture_exam.action(db,self.user,body,server.CULTURE_BY_ID,server.CULTURE_CONFIG,now=NOW)
        with server.conn() as db:
            expired=culture_exam.get(db,self.user,second['sessionId'],now=NOW+dt.timedelta(minutes=46))
        self.assertEqual(expired['score'],0);self.assertEqual(len(expired['history']),2)
        with server.conn() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM attempts WHERE substr(card_key,1,4)='cyq_'").fetchone()[0],50)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM srs_schedule').fetchone()[0],25)
            self.assertFalse(culture_exam.get(db,'another-user',second['sessionId'])['exists'])

if __name__=='__main__':unittest.main(verbosity=2)
