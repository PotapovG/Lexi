"""Exercise authored curriculum through the shipped renderer and scorer.

No external model, publisher file or learner data. The existing isolated SQLite
fixture confines all scored attempts and SRS records to temporary test accounts.
"""
import hashlib
import json
from pathlib import Path
import sys
import unicodedata
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_learning_reliability import IsolatedDatabase
import cloze_meanings
import curriculum_cards as curriculum
import grammar2_cards
import grammar_explanations
import server
import textbook_evidence


class CurriculumContent(IsolatedDatabase):
    def grade(self, card, selected, lang='ru', db=None):
        return server.mark(self.uid, dict(id=card['id'], direction='grammar_fill',
                                         lang=lang, selected=selected), injected_db=db)

    def test_public_questions_expose_rules_without_answer_payloads(self):
        for card in curriculum.CARDS:
            self.assertIs(server.book_or_audio_card(card['id']), card)
            for lang in curriculum.LANGS:
                with self.subTest(id=card['id'], lang=lang):
                    q=server.format_question(card, 'grammar_fill', lang)
                    self.assertEqual(q['grammarGuide'], card['grammarGuide'][lang])
                    self.assertEqual(q['grammarGuideTitle'], card['grammarGuideTitle'][lang])
                    self.assertEqual(q['grammarObjective'], card['grammarObjective'])
                    for private in ('correct','acceptedForms','fullSentence','fullTips',
                                    'fullTranslations','translations','acceptedAnswers'):
                        self.assertNotIn(private,q)
                    if card['typedAnswer']:
                        self.assertEqual(q['choices'],[])
                        self.assertLessEqual(max(map(len,card['acceptedForms'])),80)
                    else:
                        self.assertEqual(set(q['choices']),set(card['options']))

    def test_every_new_answer_has_scored_feedback_in_all_six_languages(self):
        # A genuine scorer integration check catches disconnected registries,
        # missing translations, and rules accidentally replacing feedback.
        with server.conn() as db:
            for card in curriculum.CARDS:
                for lang in curriculum.LANGS:
                    with self.subTest(id=card['id'], lang=lang):
                        result=self.grade(card,card['correct'],lang,db)
                        self.assertTrue(result['correct'])
                        self.assertEqual(result['answer'],card['correct'])
                        self.assertEqual(result['clozeGreek'],card.get('fullSentence') or
                                         card['prompt'].replace('___',card['correct']))
                        self.assertEqual(result['clozeTranslation'],card['fullTranslations'][lang])
                        self.assertEqual(result['clozeTranslationLang'],lang)
                        self.assertEqual(result['grammarTip'],card['fullTips'][lang])
                wrong=next(x for x in card['options'] if x not in card['acceptedForms'])
                result=self.grade(card,wrong,db=db)
                self.assertFalse(result['correct'],card['id'])
                self.assertEqual(result['explanation'],card['fullTips']['ru'])

    def test_curated_typed_variants_and_orthography_are_respected(self):
        with server.conn() as db:
            for card in curriculum.CARDS:
                if not card['typedAnswer']:continue
                for form in card['acceptedForms']:
                    # NFD keyboard input and capitalisation are harmless, but
                    # the scorer must keep Greek stress meaningful.
                    submitted=' '+unicodedata.normalize('NFD',form.upper())+' '
                    self.assertTrue(self.grade(card,submitted,db=db)['correct'],(card['id'],form))
                canonical=self.grade(card,' '+card['correct'].upper()+' ',db=db)
                if card.get('fullSentence'):
                    self.assertEqual(canonical['clozeGreek'],card['fullSentence'])
            stressed=next(c for c in curriculum.CARDS if c['typedAnswer'] and
                          c['grammarObjective']=='imperative_clitics' and
                          any(unicodedata.combining(ch) for ch in unicodedata.normalize('NFD',c['correct'])))
            unaccented=''.join(ch for ch in unicodedata.normalize('NFD',stressed['correct'])
                               if not unicodedata.combining(ch))
            self.assertFalse(self.grade(stressed,unaccented,db=db)['correct'])

    def test_old_grammar_ids_and_answers_remain_byte_for_byte_stable(self):
        # Pinned against main 8712c7c4 before the curriculum repair. Corrections
        # to lesson eligibility must never rewrite historical answer identities.
        payload=json.dumps([(c['id'],c['correct']) for c in grammar2_cards.CARDS],
                           ensure_ascii=False,separators=(',',':')).encode()
        self.assertEqual(hashlib.sha256(payload).hexdigest(),
                         '4585f1fe79582bb75983466d992a273c795454034d4a5cb12271def4aab74208')

    def test_the_46_legacy_morphology_cards_have_localized_teaching_and_feedback(self):
        cards=[c for c in grammar2_cards.CARDS if grammar_explanations.guide(c,'ru')]
        self.assertEqual(len(cards),46)
        with server.conn() as db:
            for card in cards:
                for lang in curriculum.LANGS:
                    q=server.format_question(card,'grammar_fill',lang)
                    self.assertTrue(q['grammarGuide'])
                    self.assertTrue(q['grammarGuideTitle'])
                    result=self.grade(card,card['correct'],lang,db)
                    self.assertTrue(result['correct'])
                    self.assertTrue(result['grammarTip'])
                    self.assertEqual(result['clozeTranslationLang'],lang)
                    if lang not in ('ru','en'):
                        self.assertNotEqual(result['clozeTranslation'],cloze_meanings.translation(card,'en')[0])
        for number,subject in ((51,'εμείς'),(54,'εγώ')):
            card=grammar2_cards.BY_ID[f'g2261021_{number:03}']
            for lang in curriculum.LANGS:
                self.assertIn(subject,grammar_explanations.guide(card,lang))

    def test_chapter_nine_teaches_role_and_agreement_not_just_word_position(self):
        nine=[c for c in curriculum.CARDS if c['chapter']==9]
        self.assertEqual({c['grammarObjective'] for c in nine},
                         {'clitic_recipient','likes_fit_suit','present_omai',
                          'shopping_demonstratives','shopping_indefinite_pronouns','adjective_case_number'})
        likes=[c for c in nine if c['grammarObjective']=='likes_fit_suit']
        self.assertTrue(any('αρέσει' in c['prompt'] and 'Μου'==c['correct'] and 'Με' in c['options'] for c in likes))
        for objective in {c['grammarObjective'] for c in nine}:
            modes={c['typedAnswer'] for c in nine if c['grammarObjective']==objective}
            self.assertEqual(modes,{False,True},objective)
        self.assertTrue(textbook_evidence.verify())


if __name__=='__main__':
    unittest.main()
