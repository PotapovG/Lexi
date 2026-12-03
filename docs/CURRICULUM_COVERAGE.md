# Curriculum coverage repair — 3 December 2026

## Problem and resulting behaviour

The December audit compared the complete 314-page Ελληνικά Α΄ reference with
both the authored material and the actual lesson selectors. It found two kinds
of gaps: missing teaching content, and existing content that ordinary lessons
could not reach. In particular, chapter 9 did not adequately teach recipient
clitics or explain why **μου αρέσει** uses a different form from **με βλέπει**.
Earlier generic scenarios could also take the place of a later chapter's new
grammar.

This change adds **263 original grammar exercises covering 32 objectives**, a
rule that learners can open before answering, and full-sentence feedback after
grading. It also supplies rules and six-language feedback for 46 existing
morphology exercises. The existing lesson and Weak Points interfaces are used;
there is no new learner mode.

The sequence is explicit: article versus singular object pronoun in chapter 4;
recipient clitics and the αρέσει / κάνει / πάει contrast in chapter 9; the full
direct-object paradigm in chapter 12; clitic position in commands in chapter 17.
An article is identified by its relation to a noun and a pronoun by its role in
the sentence. Word position is taught within the relevant construction, with
the command exception introduced at the appropriate stage.

## Added grammar by printed chapter

Chapter and page references are curriculum anchors. None of these exercises is
presented as a quotation or reproduction of a publisher's exercise.

| Chapter | New exercises | Main targets |
|---|---:|---|
| 1 | 8 | All persons of είμαι in introductions |
| 3 | 6 | Identifying a person with ποιος / ποια / ποιο |
| 4 | 12 | Article versus singular object pronoun; replace the noun phrase |
| 5 | 4 | Review of the preceding early objectives |
| 8 | 25 | Definite/indefinite articles, plural cases, gender of numerals, quantity questions |
| 9 | 63 | Recipient clitics; likes, fit and suitability; -ομαι in six persons; demonstratives; indefinite pronouns; adjective case and number |
| 10 | 8 | Review of shopping, clitics and agreement |
| 11 | 20 | Noun genitive; -άμαι; age and date constructions |
| 12 | 22 | Direct-object clitics, recipient versus object, aorist formation |
| 13 | 19 | Irregular aorist, biography, indirect questions, social reactions |
| 14 | 8 | Future and clitic order |
| 15 | 6 | Transfer between present, past and future |
| 16 | 10 | Same versus different subject after να |
| 17 | 18 | Imperative forms, affirmative/negative clitic order and stress |
| 18 | 16 | πολύς versus πολύ; adverb comparison; real conditions |
| 19 | 12 | Nouns in -ση / -ξη / -ψη; reporting clauses |
| 20 | 6 | Review of the preceding advanced objectives |
| **Total** | **263** | **131 typed responses and 132 multiple-choice responses** |

Chapters 2, 6 and 7 keep their existing grammar content. They also receive the
same chapter-specific reading coverage as the other chapters. Review chapters
reuse established objectives rather than introducing a new grammar topic.

Examples of the new contrasts include **Μου αρέσει** versus an inappropriate
**Με αρέσει** for the same context, **τους** as a recipient versus a direct
object, **θα το…** order, and **δώσε μου / μη μου δώσεις**. These are independently
authored examples; the private reference PDF is not shipped with the app.

## Existing material made reachable

- All **102 existing present-tense conjugation cards** now use `introducedUnit`
  as their printed chapter in a fresh selection view. Their source records,
  including the old internal `chapter=-9`, are not rewritten.
- All **63 existing noun-number exercises** are eligible for grammar lessons in
  both directions, `sg-pl` and `pl-sg`. The actual chapter 8 lesson includes
  noun-number practice when there is capacity after covering its objectives.
- Each newly generated grammar lesson covers every explicit objective of its
  current chapter before adding more examples or general practice. Its existing
  maximum remains twelve responses. Verb lessons also accept verb-focused
  grammar exercises; an article exercise does not become a verb exercise.
- Review chapters 5, 10, 15 and 20 revisit their preceding four teaching
  chapters and their own review cards, intersected with the selected chapters.
  Earlier scenarios no longer displace the new grammar of every later chapter.
- Selection views defer noun-genitive questions and the entire linked family
  scenario to chapter 11, plural-case questions to chapter 8, and basic
  likes/dislikes to chapter 9. Later να constructions stay in chapter 16.

## Reading, writing and colour vocabulary

**Reading:** twenty original short passages, one per printed chapter, with four
questions each (**80 questions**). Weak Points can offer reading when only one
chapter is selected. Questions, titles and evidence feedback are localized in
Russian, English, Chinese, Arabic, Spanish and Portuguese; passages and answer
choices are Greek. Questions cover explicit facts, references, sequence,
contradiction and supported inference. Chapter 9 distinguishes liking a jacket,
its size fitting and it suiting the wearer.

Correct answers and evidence stay server-side until grading. Answer choices are
shuffled once and preserved in the saved run. The **120 existing questions**
derived from the app's exam passages remain available when all chapters 1–10
are selected, with their original IDs and scoring path. Reading practice does
not create an exam attempt.

**Writing:** ten new controlled Greek Life scenes, two each for chapters 12,
13, 17, 18 and 19. They add 34 explicitly accepted responses, bringing the scene
total from 11 to **21**. An unfamiliar alternative remains `unverified` under
the existing checker; these are controlled sentence-writing exercises, not a
claim of unrestricted essay assessment.

**Colours:** nine words and one contextual phrase in chapter 9. The phrase
**το ροζ πουκάμισο** avoids duplicating the independent atlas entry for **ροζ**.
The separate 1,700-word atlas and its identities are unchanged.

## Explanations and assessment contract

All 32 objective rules and all new sentence translations/tips have six locale
values. The rule is available before an answer through a standard expandable
section. A completed sentence, its translation and the card-specific explanation
are returned after scoring. Rules describe a construction; answer payloads and
accepted-form lists are not sent as part of an unanswered typed question.

The 46 older agreement, comparison, past, future and να cards now have general
rules and form-specific feedback in all six languages. Their missing Chinese,
Arabic, Spanish and Portuguese sentence translations are provided. The two
older impersonal πρέπει examples explicitly identify the intended subject in
the rule, so learners are not taught that πρέπει determines the verb's person.

Typed grammar uses the existing NFC/case-insensitive comparison while preserving
Greek accents and spelling. Authored alternatives are explicit. Additional
imperative stress and πώς/πως therefore remain assessable. A new complete-target
field keeps the feedback sentence separate from preceding exercise context.

## Compatibility and persistence

Existing card IDs, canonical answers, grades, SRS keys and exam identities are
preserved. New cards have independent IDs. New guided lessons are composition
version 5; already saved version 4 active and completed lessons are retained.
The change does not rewind course progress or replace a learner's current
question. Learners can reach the new material through Weak Points in their
chosen chapters even after completing those course chapters.

The source fingerprint includes compiled grammar additions, chapter readings,
writing scenes, content JSON files and Python modules. The existing Dockerfile
already copies those modules and the content directory; no deployment recipe
or production configuration change is needed for packaging.

## Review and verification

The data was independently authored from the identified curriculum objectives.
No publisher scans, passages, exercises or private reference files are included.
The textbook is used to establish sequence and scope, with the evidence ledger
in `textbook_evidence.py`.

Author review and a separate agent review checked the Greek questions,
contrasting forms, accepted alternatives and passage evidence. Cross-review
removed plausible distractors, clarified recipients and subjects, corrected
Russian referent gender, and aligned inferences with what the passages actually
say. All locales have authored values; independent native-speaker review is
**pending** and is not implied by the automated checks.

The regression suites exercise the actual renderer, scorer and lesson generator
with temporary SQLite accounts. They cover all new grammar answers in all six
languages, accepted variants and accent errors; 46 legacy explanations; a
pinned digest of all 543 old grammar IDs/answers; real 102/63 card eligibility;
objective selection across seeds and exact scopes; review budgets; reading
answer secrecy and old reading compatibility; writing; and frozen version 4
sessions. Browser checks cover the expandable rules and existing practice flow.

Run the dedicated checks with:

```bash
python3 tests/test_curriculum_content.py
python3 tests/test_curriculum_routing.py
python3 tests/test_community_content.py
python3 tests/test_content_guard.py
python3 tests/test_selfhost.py
```

The generated [learning path](LEARNING_PATH.md) records all 160 guided slots.
With audio disabled, fourteen slots remain intentionally shorter than their
target. One reading passage per chapter and a finite set of controlled writing
scenes are a first coverage layer, not a claim that every communicative task in
the book has a full practice bank. Listening continues to require real ready
audio; this repair does not fabricate recordings or pronunciation assessment.
