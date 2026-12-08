# Chapter scope, names and lesson variety — 2026-12-08

## User-visible problem

A selected range of chapters 2–10 still scheduled all eight lesson slots of
chapter 2 before visiting another chapter. This looked like eight chapters of
family vocabulary. The picker also showed bare chapter numbers, so it did not
explain the material behind the selection. Separately, some early grammar
questions required noun/proper-name genitive that had not yet been introduced.

## Curriculum distinction

The owner's reference is Ελληνικά Α΄. The relevant printed-page sequence is:

| Topic | Chapter | Printed pages |
| --- | --- | --- |
| Possessive clitics μου, σου, του, της | 2 | 34–35 |
| Nominative/accusative singular | 4 | 54 |
| Personal clitics in genitive with verbs | 9 | 110 |
| Genitive of nouns and names | 11 | 134 |

These are separate prerequisites. A phrase such as ο αδελφός της may appear
early; της Μαρίας requires the later noun/name declension. The readiness check
therefore inspects the completed canonical Greek sentence, never incorrect
multiple-choice distractors. It recognizes explicit noun-genitive tags, audited
noun forms, and named people following a genitive article. It does not classify
every occurrence of του/της as the later topic.

The genitive detector is a conservative catalog guard, not a complete Greek
parser. Content authors must tag additional constructions explicitly and extend
the audited forms/tests when adding content.

## Routing and identity

The catalog still contains **2,773 practice cards and 615 grammar cards**.

- Eighteen grammar cards with noun/name genitive move to chapter 11.
- Four other steps of the same connected scene move with its affected step,
  keeping all five steps together: `g2261021_509`–`g2261021_513`.
- Two plural-article questions, `g2261021_005` and `g2261021_006`, move to
  chapter 8.
- In total, 24 cards receive corrected routing: 22 to chapter 11, two to chapter 8.

The copies in the assembled catalog carry their original chapter/page as
provenance. Routed page anchors are explicitly approximate, not claims that an
original exercise came from a particular printed page. Source modules retain
their historical values. Question IDs, canonical Greek, choices, accepted
answers and existing grades remain unchanged.

The four supplementary Γ cards that also contain noun genitive now become
available in chapter 11. The remaining 68 supplementary Γ cards remain in
chapters 9–10 according to the owner's earlier request. Chapter summaries label
this supplemental practice; they do not claim the textbook introduces Γ2 in
chapter 9.

## Schedule and saved state

An explicit multi-chapter selection now alternates selected chapters between
lessons. For a fresh selection of 2–10, the first eight lessons visit
2, 3, 4, 5, 6, 7, 8, 9; the next lesson visits 10. The next pass uses each
chapter's next unfinished slot. The stable index remains
`(chapter - 1) * 8 + slot`.

Single-chapter selections and the implicit legacy course keep their sequential
behavior. Completed slots, results, errors and scores are not rewritten.
An answered active lesson takes precedence over the new order. Switching scope
can park and later resume the same answered lesson. Chapter reports use actual
resolved slots, rather than assuming a contiguous chapter-major cursor.

Unanswered guided lessons generated before version 5 are rebuilt, including
parked lessons. Weak Points similarly invalidates only unanswered pre-version-3
runs in saved contexts. Already answered runs remain intact so an update cannot
change a score halfway through a lesson. Such a saved run can therefore finish
its original question set before the repaired generation rules apply.

## Chapter presentation

`chapter_metadata.py` provides all 20 Greek table-of-contents titles,
120 localized names and 120 short original study summaries in
Russian, English, Chinese, Arabic, Spanish and Portuguese. Printed page ranges
are metadata for the chapter, not an exercise-level provenance assertion.
The chapter API preserves the existing `id`, `title` and `en` fields and adds
`names`, `topics` and `pages`.

The picker shows the number, localized theme, Greek title and study topics.
The course shows the current chapter and goal. A multi-chapter route previews
the actual upcoming chapter/lesson sequence. The picker retains native labelled
checkboxes, keyboard access, bounded scrolling and an RTL layout.

No new learner mode, database schema or account workflow is introduced.

## Verification

An isolated generation check inspected the actual first eight lessons for 2–10:
112 questions with 112 distinct IDs, 14 per lesson, each from its scheduled
chapter. Topics included contacts, family/work, languages, mixed review,
transport, routine, shopping/prices and unit-9 adjective agreement. The mixed
review contained three family/work questions among fourteen, not an entire
family-only lesson. Chapter 10 followed next.

Focused regression coverage is part of the existing CI workflow:

- `tests/test_lesson_rotation.py`: a real synthetic eight-lesson journey,
  sparse selections, stable indices, migration, saved progress and chapter reports.
- `tests/test_curriculum_prerequisites.py`: canonical-answer readiness,
  early clitics, completed genitives, complete scenarios, immutable content and
  unanswered-only Weak Points migration.
- `tests/test_chapter_details_ui.cjs`: all 20 names and topics in six locales,
  320/1280px layouts, keyboard operation, actual upcoming chapters, a named
  lesson goal and parked-run recovery.
- Existing chapter-scope, chapter-picker, Weak Points, Γ integration, community,
  originality, isolated HTTP and connected-scene suites remain required.

The isolated harness also ran the original picker suite at 320/390/1280px.
Tests use synthetic disposable accounts and databases; production learner state
is never used as a fixture. Browser screenshots are harness evidence, not a
claim of physical-device or independent native-speaker review.
