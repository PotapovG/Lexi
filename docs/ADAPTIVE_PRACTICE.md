# Practice recommended from recent mistakes

## Learner behavior

Lessons and Weak Points now show up to three available practice recommendations within the learner's selected chapters. Each card names the exercise topic, distinguishes choosing an answer from producing one, and shows the observed errors, response count and number of distinct tasks. Recommendations also appear after completing a lesson or practice run. New learners see an honest collecting-evidence state.

The practice button starts or resumes a finite run in the existing Weak Points section. The server recomputes the recommendation for the current account and scope before accepting it. It keeps existing saved lessons and unread feedback parked under their original context. This adds no learner mode, provider request or AI eligibility requirement.

New guided lessons can reserve at most two responses, and no more than one fifth of the lesson, for a failed item and another available example of the same topic. The scheduled subject, chapter selection and prerequisites remain hard limits. Linked five-step scenarios are not split for these adaptive insertions. Already generated or answered lessons stay frozen. Weak Points uses topic priority as well as item debt, while retaining its finite coverage cycles and manual skill selection.

## Evidence and recovery

The read model uses at most the last 30 days and the last 20 independent outcomes per topic and response form. Two errors on two different semantic targets are the minimum to recommend a topic. It uses a bounded error debt: an incorrect outcome adds two, a correct outcome removes one, and debt is capped at seven. Correct work on different examples can therefore lower a recommendation and remove it from the active list. No historic grades, local backlog records or SRS schedules are rewritten.

Repeated attempts on the same semantic target within ten minutes do not count as independent evidence. This prevents a just-revealed flashcard answer or a repeated dialogue target from immediately claiming recovery. Vocabulary aliases share semantic targets. Recognition and production have separate denominators.

Sources:

| Source | Evidence used |
| --- | --- |
| Catalogue quiz questions, including Lessons and Weak Points | Existing account-scoped `attempts` ledger |
| Lesson/Weak Points Life, lexicon and reading questions | First-submission `lesson_evidence_answers`, including incomplete runs |
| New Flashcard answers | Small auxiliary outcome records in the existing revision transaction |
| New vocabulary and legacy Life answers | Small auxiliary outcome records in the existing receipt transaction |

Quiz lesson evidence is not added to quiz attempts, avoiding double counting. Assisted, skipped and unverified evidence is excluded where the authoritative source supplies those flags. Actual exam and Culture results are outside this model; existing reading questions used by Weak Points remain practice and retain their full chapters 1–10 requirement. Missing listening assets prevent unavailable listening recommendations.

Historical Flashcards stored total misses rather than per-item errors; those missing details are not reconstructed. Historical vocabulary aggregates and cumulative Life errors are not treated as fresh chronological outcomes. New auxiliary records retain only bounded catalogue metadata, outcome, source key and time, never submitted learner text, media or secrets. They are pruned on writes to 30 days and a maximum of 3,000 records per account. Read queries are bounded even for existing large histories.

## Scope and compatibility

- Reuses the existing classifier, catalogue, chapter readiness checks, scoring, receipts and Weak Points plans.
- Adds only the `adaptive_aux_outcomes` table and its index. Existing tables and grading contracts remain compatible with the previous release.
- No learning-card IDs, canonical answers, chapter assignments or teaching texts are changed. Per-chapter and per-card-type content additions: zero.
- No new grammar, audio engine, service dependency or paid call.
- UI strings and topic labels are supplied in `ru en zh ar es pt`. Automated coverage is not independent native-language certification.
- Original navigation labels and implementation; no commercial textbook content or learner records are included.

## Validation

`tests/test_adaptive_practice.py` covers the deterministic evidence model. `tests/test_adaptive_integration.py` exercises real-catalogue mistakes, targeted start, recovery, isolation, replay and saved-session compatibility with synthetic SQLite state. `tests/test_adaptive_practice_ui.cjs` covers all six locales, phone and desktop layouts, both completion views, account-switch guards, stale recommendations and safe text rendering. A server-backed browser journey in `tests/test_adaptive_journey.cjs` exercises four real mistakes, a recommendation in Lessons and one-click entry into the targeted run. These tests are part of the existing CI workflow alongside its content, self-hosting and learning regressions.

![Recommendations in the existing Lessons view on a narrow phone](images/adaptive-recommendations-mobile.png)
