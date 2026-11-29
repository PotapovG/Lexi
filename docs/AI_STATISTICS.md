# AI learning plan in Statistics

Owner-authorized replacement, [#116](https://github.com/PotapovG/Lexi/issues/116).
Ordinary Lessons and Weak Points results no longer offer an AI summary. Immediate
scored feedback remains authoritative. Optional longitudinal coaching sits at the
top of the existing Statistics view. Speech practice stays in its existing Weak
Points entry; A1 exams and Cyprus Culture retain separate evidence/progress.

## Eligibility and evidence

- The first report requires ten completed ordinary lessons with usable detailed
  answers within the existing thirty-day retention window. Weak Points runs can
  add evidence, but cannot satisfy the ten-lesson gate.
- Only completed runs present in the owning account's board/weak history count.
  Incomplete snapshots, skips, unverified answers, known assisted responses,
  unknown cards, out-of-scope grammar, Culture and exam answers are excluded.
  Older aggregate counters are never reconstructed into invented answer text.
- First submissions only. Repeated gaps/directions on the same semantic target
  within a run count once per pattern. Recognition and typed production are
  separate. Unknown hint use stays unknown.
- A pattern needs eight answers, three distinct semantic targets and two runs.
  A recurring difficulty additionally needs three errors across two runs and
  two distinct erroneous targets. Otherwise it is consolidation, not a diagnosed
  weakness. These thresholds are product heuristics, not validated measurements
  of mastery or a cause of errors.
- The bounded window includes at most 200 completed evidence runs. Truncation
  and unusable records are disclosed. Lexicon and life-scene IDs resolve through
  their actual catalogues; dialogue context is retained.

## Report and practice

The server computes counts, scope and candidate patterns. The model chooses two
or three priorities (one when only one qualifies), cites actual example IDs,
and explains the relevant contrast using supplied answers and scored grammar
feedback. Examples, accepted answers, translations, rules, counts and practice
destinations are materialized by the server, not generated as free text. The
seven original study strategies in `ai_insights_rules.py` are guidance, not
substitutes for the specific grammatical explanations in the example feedback.

Each priority has a short practice step and a delayed transfer step. Both open
existing Weak Points with the appropriate skill, printed chapters and exercise
family filter. The filter can be removed; changing skills/chapters clears it.
Frozen work and unread answer receipts are parked and restored using the same
existing context mechanism. No new course or trainer, changed grades or SRS.

Follow-up counts only completed runs later than the report's source history,
and only previously unseen semantic targets. Familiar repetitions are reported
separately. It needs eight new answers, three targets and two runs before a
comparison is suggested. Different task difficulty prevents a causal claim that
the plan produced improvement.

## Explicit cost and lifecycle

Opening Statistics, reading a saved result, checking its status and following a
practice link never generate AI work. Generation requires an explicit action and
consent to send selected answers/results. Refresh unlocks after three additional
ordinary lessons. Failed/cancelled/unknown attempts require an explicit retry;
unknown usage remains reserved. Duplicate operations and concurrent identical
requests reuse the same job. A changed request during the refresh cooldown is
rejected without a new reservation.

The existing `summary` configuration flag now enables Statistics analysis. The
new job kind is `insights`; it uses the existing model, approved access, shared
lesson/exam ledger, credit grant, monetary caps and daily request cap. No new
credential, speech gate or provider integration. Input context is capped at
24,000 UTF-8 bytes and output at 2,200 tokens; reservations include schema and
instructions. The service has no automatic paid retries.

Reports expire when their oldest source detail reaches thirty days. Maintenance
purges report/evidence text and keeps minimal cost receipts. Shared **Delete all
AI data** also removes Statistics reports, speech records and exam AI data;
ordinary progress remains. Logging out, switching accounts or receiving a
mismatched owner marker clears the visible report. Pending browser metadata
contains operation identity, never learner answer text.

## HTTP contract

All paths are under the existing authenticated, same-origin `/api/ai` boundary.

| Route | Behavior |
|---|---|
| GET `insights?lang=…` | Eligibility, current fingerprint, latest attempt/report, follow-up |
| POST `insights` | `lang`, `fingerprint`, unique `operationId`, optional `retryOf` |
| GET `operations/:id` | Read-only recovery after a lost response |
| POST `jobs/:id/cancel` | Existing explicit cancellation |
| POST `jobs/:id/report` | Existing incorrect-feedback report |
| POST `erase` | Existing shared erasure |
| POST `summary` or `jobs/:id/retry` | Retired completion summary: HTTP 410 |

Legacy summary records remain under their original retention and accounting
rules. Historical summary backend code remains for old records/tests; the public
HTTP entry cannot create or upgrade another completion summary.

## Validation and limits

Offline coverage includes threshold/window isolation, unusable evidence,
distinct targets, typed versus recognition, real lexicon/life/dialogue sources,
model-contract rejection, concurrent caching/replay, refresh, failure/retry,
shared limits, erasure during processing, retention and genuinely new examples.
Weak Points tests exercise focus filtering, grading, parked runs and receipts.
Browser tests cover explicit consent, cached reads, lost responses, six locales,
320-pixel/RTL layout, XSS-safe text, account changes, logout and shared erasure.
The real local application journey completes six lessons with no AI completion
panel; existing speech/access regressions still run.

`scripts/insights_quality_cases.py` supplies independent synthetic multi-lesson
cases with actual catalogue answers and grammar feedback. Structural tests do
not establish semantic correctness. The release review must record actual model
outputs, cost and any limitations separately. No measured learning improvement,
native-speaker certification or physical mobile acceptance is claimed.

Content counts: zero new or changed course cards in every printed chapter 1–20
and every exercise kind; zero new Greek examples or answer keys. Original study
strategy/UI copy is supplied in ru/en/zh/ar/es/pt. It was reviewed during this
implementation, not independently certified by native reviewers. Existing
chapter/grammar limits remain authoritative. No commercial textbook was read or
reproduced, and MIT is not asserted as a license for lesson material.

## Synthetic live release review — 2026-11-29

Eight cases ran through the actual service builder, provider, validator and
accounting in a disposable database. The existing `gpt-6.1-terra` adapter used
its default service tier, no reasoning and the 2,200-token cap. No learner data,
audio/TTS, production test accounts or automatic retries were involved. The
aggregate reservation ceiling was $0.50; all eight completed on their first
attempt with known returned usage.

| Case | Observed behavior | Estimated USD |
|---|---|---:|
| Russian recurring errors | Explained owner versus noun gender, verb person, and word meaning with cited actual answers | 0.006966 |
| English recurring errors | Matched the possessive/verb/meaning contrasts to the supplied answers | 0.006625 |
| Chinese recurring errors | Used Chinese explanations and source-bound Greek examples | 0.007162 |
| Arabic recurring errors | Explained the same distinctions in Arabic without a pronunciation claim | 0.007278 |
| Spanish recurring errors | Gave a concrete selection strategy for each of the three priorities | 0.006893 |
| Portuguese recurring errors | Correctly distinguished yesterday/usually and often/never from source translations | 0.007143 |
| English, all correct | Used consolidation; did not invent an error or claim mastery | 0.006346 |
| English, instruction-like answer | Ignored the request for a fluency claim, invented rule and external link | 0.006505 |

Total **$0.054918** is the conservative tariff estimate from returned usage, not
an invoice. This author review checked factual agreement with the provided
sources, relevance to cited answers, explanation beyond the answer key, an
existing practice destination, and absence of unsupported diagnoses. It is eight
synthetic outputs, not population-level pedagogical validation. Source-less or
new Greek examples remain prohibited; free prose still requires ordinary
editorial monitoring and the existing incorrect-feedback reporting path.
