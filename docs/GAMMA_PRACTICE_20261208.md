# Γ1/Γ2 practice and meaningful answer choices — 2026-12-08

## Requested outcome

The owner asked for Γ1/Γ2 practice together with vocabulary, adjectives and
verbs, and identified a comprehension shortcut: only the correct answer
mentioned the person in the Greek prompt.

This batch extends the existing Lessons and Weak Points interfaces. It does
not add a learner mode, a paid operation, a database migration or an audio
engine. Historical question IDs, canonical answers and first-response/SRS
accounting remain authoritative.

## Original teaching content

| Printed chapter | Existing exercise kind | Target | Cards |
| --- | --- | --- | ---: |
| 9 | Typed grammar fill | Γ1: six persons for each of six verbs | 36 |
| 9 | Typed grammar fill | Γ2: six persons for each of three verbs | 18 |
| 10 | Typed grammar fill | Recall all nine verbs in new contexts | 9 |
| 10 | Typed grammar fill | Colour/adjective agreement | 6 |
| 10 | Typed grammar fill | Clothing-word retrieval | 3 |
| **Total** | | | **72** |

Γ1 lemmas: **έρχομαι, χρειάζομαι, ντύνομαι, σηκώνομαι, πλένομαι, κάθομαι**.
Γ2 lemmas: **κοιμάμαι, θυμάμαι, φοβάμαι**.

Stable IDs are `cm09_0001–cm09_0054` and `cm10_0001–cm10_0018`.
The original 543 grammar IDs remain in their original order. The catalogue
now has 615 grammar cards. New data live in
`content/grammar/verb_gamma_present_20261208.json`, with a dedicated loader,
because the simple community loader admits only word/phrase/sentence cards.

All tasks require an independently entered Greek answer. Verb and noun
meaning cues do not print the Greek lemma, avoiding first-person answer
leaks. The six adjective tasks specify the Greek dictionary form and its
meaning, so learners know which adjective to inflect and are not penalized
for guessing a different synonym. The server sends no answer
forms or full translation before scoring. After scoring, existing lesson
feedback shows the completed Greek sentence, its meaning and a localized
explanation, including after a correct response.

Chapter 10 contains actual typed adjective and noun targets, not only
clothing words in verb sentences. Examples include agreement with
`μπλούζα`, `φούστες`, `πουκάμισο`, `παπούτσια`, and recall of
`πουκάμισο`, `φούστα`, `παπούτσια`. The grammar stays in the present:
no future, aorist or subjunctive `να` is introduced.

To combine skills, open **Weak Points → Words + Grammar → chapters 9–10**.
The existing mixed-skill selector alternates the selected skills. Γ1/Γ2
also appear in the existing chapter 9 Verbs and Grammar lessons. Errors
continue through the existing review and receipt mechanisms.

## Morphology evidence and accepted forms

These public primary references were consulted for inflection facts and
variants, not copied for exercises or translations:

1. [Greek Ministry school grammar, verbs](https://ebooks.edu.gr/ebooks/v/html/8547/2334/Grammatiki-Neas-Ellinikis-Glossas_A-B-G-Gymnasiou_html-apli/index_C_06.html):
   passive-form present paradigms; the `θυμάμαι` model and the corresponding
   `φοβάμαι`/`κοιμάμαι` forms; register of `-ούμαι`.
2. [ILSP / University of Athens, Basic Greek Grammar, hosted by Cyprus Pedagogical Institute](https://www.pi.ac.cy/pi/files/epimorfosi/entaxi/Basic_Greek_Grammar.pdf):
   printed pp. 115–116, the `πλένομαι` and `κοιμάμαι` present paradigms.
3. [Deltos public recap grammar](https://deltos.gr/app/uploads/2022/07/deltos-gr-pes-to-ellinika-anakefalaiotiko.pdf):
   printed p. 17 explicitly uses the pedagogic labels Γ1 and Γ2.
4. [Centre for the Greek Language, Triantafyllides dictionary](https://www.greek-language.gr/greekLang/modern_greek/tools/lexica/triantafyllides/search.html?lq=%CF%87%CF%81%CE%B5%CE%B9%CE%AC%CE%B6%CE%BF%CE%BC%CE%B1%CE%B9):
   lexical and inflection evidence for `χρειάζομαι`.

Γ1/Γ2 are inflection labels here, not CEFR proficiency levels. The forms in
`-μαι` do not all express passive meaning. The lesson does not teach a
passive-voice transformation.

The answer lists accept the reviewed longer second-person plural forms,
such as `έρχεστε / ερχόσαστε` and `κοιμάστε / κοιμόσαστε`. The Γ2 formal
alternatives are explained as such. Accepted adjective variants include
`καινούρια / καινούργια` and `φτηνές / φθηνές`. Case and surrounding
whitespace remain normalized; missing stress or a wrong person remains an
error under the existing Greek-form scoring rule.

## Removing answer giveaways

The audit found a separate option builder in `board_course.py` which
overwrote the canonical formatter's choices. Fixing only the formatter
would therefore miss Lessons and Weak Points.

The batch supplies **93 independently authored wrong alternatives for 42
audited phrase/sentence cards in chapters 1–10**: 37 personal-name cards
and five further confirmed question-form/length outliers. Each
question uses three or four substantive choices. They retain the same
people, and relevant place names, while changing meaning: pronouns,
relationships, actions, polarity or locations. For ordering-sensitive
examples, more than one choice also preserves the original name order.

The underlying canonical card, translation and progress key are unchanged.
The new alternatives are an option bank, not new answerable cards. They are
shared across the existing translation and scoped-lesson paths, including
the corresponding listening source when available. Scope and equivalent
answer filtering continue to apply.

Generic option selection also compares the displayed answer's structure and
length, while retaining semantic/synonym safeguards. These checks reduce
superficial cues; they are not a claim that every question now has equal
difficulty or that arbitrary future content is automatically well authored.

## Review and rights

The Greek contexts, explanatory wording and translations were written
independently for this request. They were not copied or minimally
paraphrased from a purchased textbook. The contributors submit their
original work under the repository's applicable content terms; the software
MIT license is not asserted to license the underlying teaching corpus.

All six locales are authored: **ru, en, zh, ar, es, pt**. An independent
agent reviewed morphology, meaning, answer distinctness and the translated
contrasts. No human/native-language certification is claimed. Structural
tests do not establish linguistic or copyright certification.

No purchased PDF, textbook exercise, learner record, generated WAV, model
weight or credential is included.

## Verification and release

Completed offline checks in disposable containers with synthetic data:

- **16 core suites passed**, including the three required contribution gates,
  real board chapter audits, Weak Points, feedback receipts and recovery.
- The complete grammar regression performed **7,380 scores** across 615 cards
  and six locales; the focused Γ suite performed **1,423 scores**, including
  **120 accepted-variant scores** and rejection of wrong persons/tonos.
- **504 contextual-bank combinations** (42 targets × six locales × two
  directions) passed, along with listening source aliases, lexicon grading,
  all 15 existing kinds, scope restrictions and legacy negative-chapter cases.
- The existing dialogue/full-options regression passed with the supported
  variable choice count and its semantic/grading assertions preserved.
- A comparison against deployed `b0660e774721f9b7bb849bf81d9a2d9aa1708f5c`
  found **all 2,701 historical cards' checked answer fields unchanged**, no
  missing cards, and exactly 72 additions.
- The real browser Γ journey passed: typed Greek, a longer accepted plural
  form, positive-answer explanation, completed sentence, translation, and
  feedback restored after reload. The existing Weak Points journey also
  passed, including multiple skills, six locales, Arabic and mobile layout.
  Layout widths checked: **320, 390 and 1280 pixels**. This was browser
  automation, not a physical-phone test.

On the same deterministic audit of 194 previous phrase/sentence targets,
there are now **zero uniquely question-shaped correct options and zero
length outliers over 1.5× every other choice**. The nine Maria targets have
zero sole-Maria correct answers in all ten measured runs, versus four or
five targets per run before the fix. These finite checks are not a promise
of universal equal difficulty or correctness of future unreviewed content.

The batch's pull request runs the full existing push and pull-request CI
before the normal reviewed two-slot release. The main release checks are
repeated on the exact merged commit; historical grades/SRS are not reset.

### Mobile screenshots

The screenshots use an isolated synthetic account, with no learner records.

![Typed Γ practice on mobile](images/gamma-question-mobile.png)

![Completed sentence and explanation after a correct answer](images/gamma-feedback-mobile.png)
