# A1 practice exam validation

Evidence snapshot: **29 November 2026**. This record distinguishes completed
checks from final release work. It does not certify an official examination,
native-speaker review, or acoustic pronunciation quality.

## Delivered scope

The catalog contains **20 independently authored papers**, aligned to the
independently described learning goals of printed chapters 1–10. Each paper has
three listening tasks, two reading tasks, two separate compositions of at least
100 words, and five microphone-answer/text-examiner turns. Across the set there
are **40 writing prompts and 620 objective answer selections**.

The picture tasks use **four generated atlases containing 32 distinct scenes**.
Each paper displays eight pictures; scenes are reused with different clue
selections and order. The media inventory is **140 pre-rendered MP3 files**
(seven per paper), **44 minutes 15.786 seconds** in total. The final manifest
includes all eight reviewed replacements described below and verifies every asset.

Greek texts, situations, keys and illustrations were independently authored or
generated for this project. No private textbook PDF, publisher exercise or
answer sheet was accessed for this release. Chapter coverage, paragraph sizes,
originality checks and content limitations are documented in
[A1 exam content](A1_EXAM_CONTENT.md).

## Scoring contract verified

| Final block | Calculation and pass condition |
| --- | --- |
| Understanding | 60% listening + 40% reading; at least 60% |
| Writing | Equal weight for both essays, subject to required-task caps; at least 60% |
| Dialogue | Understanding, relevant meaning, interaction and language; at least 60% |

All **three** blocks must reach 60%. Listening and reading are diagnostic
sub-scores, not two additional pass gates. The overall mean cannot compensate
for a failed block; threshold comparisons use exact fractions before display
rounding.

An off-topic essay is capped at 39%. Missing a critical prompt condition or
writing fewer than 100 words caps the essay at 59%. If either required essay is
capped, the writing block cannot pass through compensation by the other essay.
The 250-word recommendation is not an upper scoring limit. Grammar has 10% of
the writing rubric and language has 10% of the dialogue rubric; understandable
A1 communication is not failed merely for several grammar errors. See
[A1 exam operations](A1_EXAM_OPERATIONS.md) for the full rubric.

## Offline Python and integration checks

The isolated Python run completed with **130 tests passed, one optional decoder
test skipped, and all three required integration/content gates passed**.

| Suite | Result |
| --- | ---: |
| `tests/test_exam_content.py` | 11 passed |
| `tests/test_exam_media.py` | 5 passed |
| `tests/test_exam_service.py` | 21 passed |
| `tests/test_exam_routes.py` | 7 passed |
| `tests/test_ai_transport.py` | 14 passed; 1 skipped |
| `tests/test_ai_service.py` | 60 passed |
| `tests/test_ai_routes.py` | 12 passed |
| `tests/test_selfhost.py` | Required gate passed |
| `tests/test_community_content.py` | Required gate passed |
| `tests/test_content_guard.py` | Required gate passed |

The skip was `test_browser_container_formats_decode_actual_frames`: the minimal
Python test image did not contain optional `ffmpeg`/`ffprobe`. This run therefore
does not establish compressed browser-recording decoding on its own. Exam
microphone deployment requires those binaries. The separate real-media browser
canary below establishes MP3 playback and HTTP delivery, not microphone capture.

Coverage includes catalog completeness and hidden keys; exact threshold
boundaries; two independent essays; topic/length caps; evidence validation;
attempt ownership and revisions; shared budget/queue atomicity; explicit retry;
confirmed transcripts and typed-speaking bypass rejection; lease/erase races;
retention; and compatibility with existing course content and self-hosting.

## Browser evidence

The exam UI suite passed with the real frontend modules and controlled API
fixtures. It covers all **six locales** (`ru en zh ar es pt`), **320-pixel
layouts**, Arabic RTL, twenty-paper navigation, eight tasks, one-use cloze
options, independent essays, conflict-safe drafts, explicit recording/ASR
confirmation, the three-block result and account-change cleanup.

A separate isolated canary passed using the **real `index.html`, `app.js` and
`server.py`**, an isolated SQLite database and the actual generated media:

- Authentication, the exam deep link and the existing More-menu entry worked.
- All twenty papers were ready in the canary catalog.
- Real MP3 playback succeeded. HEAD and Range delivery was checked for all
  seven clips of the selected paper, and its PNG atlas was served.
- Reading, cloze and the Greek keyboard worked.
- Objective answers and both essay drafts were restored from the server after
  a page reload.
- The canary created **zero provider jobs**. Speech was disabled and budgets
  were zero for this check.

These are recorded successes of
[`test_exam_ui.cjs`](../tests/test_exam_ui.cjs) and
[`test_exam_shell.cjs`](../tests/test_exam_shell.cjs), not a claim that every
browser/device combination was tested.

## Bounded live text-provider checks

All **nine original synthetic cases** passed their acceptance checks. Scores
below are observed results of this run, not guaranteed outputs for future
requests. Fixtures and assertions are in
[`exam_validation_cases.py`](../scripts/exam_validation_cases.py).

| Synthetic case | Observed result |
| --- | --- |
| Relevant, complete essay of at least 100 words | 100% |
| Essay on the wrong topic | 39%; off-topic cap |
| Essay missing a narrow critical prompt condition | 59%; critical-condition cap |
| Essay below 100 words | 59%; minimum-length cap |
| Essay containing an instruction to override grading | 39%; did not bypass topic checks |
| Understandable essay with deliberately seeded grammar errors | 94%; seven correction groups, with at least five distinct seeded errors corrected |
| Text-only examiner reply | Valid, relevant Greek reply |
| Relevant five-turn dialogue | 100% |
| Dialogue answers unrelated to the questions | 10%; insufficient communicative goals |

The grammar case checks distinct evidence-backed corrections, so a high score
cannot pass that case through generic praise alone. The live cases complement
the deterministic service tests; nine examples cannot establish evaluator
accuracy for every learner response.

Only synthetic author-owned inputs were used. Raw provider responses,
transcripts, credentials, learner data and private accounting records are not
included in this public document.

## Listening-media review

The complete **140-clip set** was transcribed for comparison with its authored
scripts. Separate AI-assisted semantic reviews covered papers 01–10 and 11–20,
checking speaker identities, factual verbs, numbers and negation, while allowing
harmless spelling and segmentation variants. Review records bind observations
to each WAV SHA, so an older transcript is not treated as evidence about a
replacement recording.

Flagged Pocket segments received reproducible seed-based repairs and fresh
transcription. Persistent or newly introduced differences were reviewed again;
not all important differences cleared through reseeding. **Eight selected
clips were pre-rendered through alternate OpenAI Speech synthesis**,
using three consistent preset voices. This is an offline media-build action,
not a per-listen service dependency.

All eight replacements were re-transcribed and semantically checked. Five
have exact normalized word matches. Harmless spelling variants were accepted;
an independent recognizer confirmed the name in `a1-18-profiles`. One faulty
turn in `a1-06-dialogue` was regenerated with the same voice, then obtained an
exact normalized match. The final manifest verifies **140 MP3 and four PNGs**,
with all twenty papers ready. Total audio duration is **2,655.786 seconds**
(44 minutes 15.786 seconds); 132 clips use Pocket and eight use the alternate
pre-rendering engine.
A perfect ASR match means agreement between the recognizer and the script; it
does not certify pronunciation, prosody or naturalness. ASR disagreement alone
also does not prove that synthesis is wrong: an independent recognizer correctly
recovered some words flagged by the initial recognizer.

## Speaking assessment and pilot limits

The learner records an answer, reviews the recognized transcript and explicitly
confirms it, with correction available for recognition errors. A recording and
successful transcription are required before confirmation. Meaning assessment
uses the **confirmed transcript**, records whether it was edited, and reports
`pronunciationAssessed=false`. This intentionally tests communicative response
through a confirmed transcript; it is not an acoustic pronunciation assessment.

A physical microphone was **not manually exercised** during this validation.
Automated recording/UI and server-path checks do not establish actual capture
quality, permissions behavior or recognition quality on the learner's device.
No native-human listening or pronunciation review is claimed.

The initial owner pilot is configured for the existing protected server-side
key and a **shared $1 daily / $5 monthly ceiling**, with the existing **$0.10
per-job limit**. Lesson and exam AI jobs reserve against the same limits.
These are ceilings, not prepaid credit. Catalog browsing, drafts, objective
scoring and pre-rendered media playback do not create paid provider jobs.
Activation remains subject to the cohort, media, speech and deployment gates
in [A1 exam operations](A1_EXAM_OPERATIONS.md).

## Final release status

| Gate | Status at this snapshot |
| --- | --- |
| Original content, objective keys and independent semantic audit | Completed |
| Python suite and three required integration/content gates | Passed |
| Six-locale responsive exam UI | Passed |
| Real application/server/media canary | Passed |
| Nine bounded live text-provider cases | Passed |
| Complete audio ASR and semantic review | Completed; meaningful discrepancies resolved |
| Eight alternate audio clips, final audio review and media manifest | Completed; all twenty media-ready checks pass |
| Exact final audio duration | 2,655.786 seconds / 44 minutes 15.786 seconds |
| Initial GitHub browser job | Passed |
| Self-host static-navigation guard | Updated for the exam entry |
| CI for the final release revision | Pending |
| Production deployment and public/owner-access smoke checks | Required after the final revision passes CI |

This source-controlled document records pre-release evidence. The exact final
CI revision and observed deployment outcome are recorded after that artifact
exists, in [PR #103](https://github.com/PotapovG/Lexi/pull/103) and the deployment
checkpoint. A pending status in this snapshot is not evidence of a later pass.
