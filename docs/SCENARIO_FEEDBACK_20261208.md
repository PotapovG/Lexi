# Explanations that teach the linked-scenario answer

## Problem and scope

The learner submitted `ένα` in `Έχω ___ αδελφό`. The grader correctly expected
`έναν`, but all 50 linked-scenario cards shared a template equivalent to
“the fitting answer is X; review this mistake”. It supplied no gender, case,
agreement or contextual evidence.

This batch replaces that template with independently authored explanations
for each stable card in all six supported locales. Feedback explains the
actual sentence, compares forms or meanings and supplies a transferable
example. The existing lesson/Weak Points interface preserves paragraph
breaks. Feedback continues to be returned only after grading, including
correct answers, through the existing `fullTips` / `clozeFormHint` path.

The reported card explains masculine accusative `ένας → έναν`,
`αδελφός → αδελφό`, the nominative/genitive/accusative indefinite-article
paradigm, `μία/μια`, and adjective agreement
`ένας μικρός αδελφός → έχω έναν μικρό αδελφό`.
The neighbouring genitive card distinguishes the article in
`της Μαρίας` from the possessive pronoun in `ο αδελφός της`.

## Coverage

No cards are added. All 50 existing IDs, prompts, canonical answers,
accepted typed forms, chapter placement and historical progress remain.

| Printed chapter | Existing cards receiving explanations |
| --- | ---: |
| 1 | 10 |
| 2 | 5 |
| 3 | 5 |
| 4 | 5 |
| 6 | 10 |
| 7 | 15 |
| Total | 50 |

The existing card type is grammar / grammar_fill, with typed and choice
answers unchanged. There are 300 localized explanations (`ru en zh ar es pt`).
The examples retain each scene's existing A1 scope: present tense,
introductions, family/jobs, languages, transport, schedules and phonetics.
No new learner modes, routes, AI calls, database migrations or dependencies.

One existing wrong choice is corrected: `Ποια` in
`___ ώρα φεύγει το λεωφορείο;` becomes `Ποιος`.
`Ποια ώρα` can be a valid question and should not be presented as an
incorrect distractor. The canonical answer remains `Τι`.
Other explanations distinguish story facts from grammatical impossibility.
Two existing interrogative tasks now state their intended meaning in all
six locales before the answer: ask how the other person is (495), and ask
where the phone is (508). Their Greek prompts and canonical answers remain.

Saved answer receipts retain their original grade and feedback. Newly
graded answers use the new explanations; this release does not rewrite
past learner records.

## Linguistic basis and review

These public primary references support the rules; explanation prose and
examples are original, not copied from the sources:

- Greek Ministry of Education, [Articles and agreement](https://ebooks.edu.gr/ebooks/v/html/8547/2009/Grammatiki_D-EDimotikou_html-apli/index_C5d.html).
- Centre for the Greek Language, [Article declension](https://www.greek-language.gr/digitalResources/modern_greek/tools/lexica/glossology_edu/iframe.html?heading=4&id=110).
- Greek Ministry of Education, [Adjectives](https://ebooks.edu.gr/ebooks/v/html/8547/2334/Grammatiki-Neas-Ellinikis-Glossas_A-B-G-Gymnasiou_html-apli/index_C_03.html).

The six locales received a separate model review for grammar, contrast and
translation fidelity. This is not independent human/native-speaker
certification. Structural tests alone are not linguistic certification.
Feedback is tied to stable card IDs; it never infers a rule from a bare
answer token and never invents why a learner chose a particular answer.

All new instructional prose and examples were independently authored from
grammatical facts and the existing original scene goals. No commercial
textbook exercise, answer sheet, purchased PDF, private learner data or
textbook screenshot was used or included. The contributor affirms the
right to submit this original material under the repository's applicable
content terms; the software MIT licence is not asserted to grant rights
to unrelated teaching materials.

## Verification

The focused Python regression covers all 300 localized explanations,
post-answer-only disclosure, the reported `ένα/έναν` mistake and its
correct counterpart, the neuter and feminine-genitive neighbours,
the corrected time-question distractor, and real Weak Points receipt
replay without a second grade.

The browser regression uses an isolated server and synthetic account to
reproduce the reported mistake in the existing Weak Points UI, check
paragraph rendering at 320/390/1280 pixels, and restore the same receipt
after reload. Both tests are included in the existing CI jobs.

![Reported article error with explanatory feedback](images/scenario-feedback-mobile.png)
