# A1 practice exam validation

Evidence snapshot: **29 November 2026**. This record describes the version 2
practice exam and distinguishes current verification from the retained evidence
for its original content and media. It does not certify an official examination,
native-speaker review, or acoustic pronunciation quality.

## Current scope

The catalog contains **20 independently authored papers**, aligned to the
independently described learning goals of printed chapters 1–10. Each paper has
three listening tasks, two reading tasks, two separate compositions of at least
100 words, and a reciprocal speaking task with **six conversational exchanges
followed by one spoken recall**.

The speaking set contains **20 fictional personas and 120 stable, canonical
facts**. Only the persona's name is disclosed in the opening. The learner must
answer meaningfully, ask questions about the interlocutor and finally explain
at least three facts learned in that conversation. Each paper has six
conversational goals and one recall goal, giving **140 goals** across the set.
The learner sees the interlocutor's replies as text.

The **40 essay prompts and 620 objective answer selections** are unchanged from
version 1. Existing listening scripts, reading passages, cloze choices and
objective answer keys were preserved. Frozen version 1 attempts keep their
original five-turn speaking contract and paper snapshot; completed results are
not recalculated.

The picture tasks use **four generated atlases containing 32 distinct scenes**.
Each paper displays eight pictures and uses one combined track containing its
five descriptions in order. There are **60 active listening tracks**, totalling
**2,859.280 seconds (47 minutes 39.280 seconds)** after the Pocket voice correction. The publication inventory
contains **160 MP3 files and four PNG files** because the 100 original individual
picture clips remain available for legacy compatibility.

Greek texts, situations, keys and illustrations were independently authored or
generated for this project. No private textbook PDF, publisher exercise or
answer sheet was accessed for this release. Coverage and content limitations
are documented in [A1 exam content](A1_EXAM_CONTENT.md).

## Scoring and interaction contract

| Final block | Calculation and pass condition |
| --- | --- |
| Understanding | 60% listening + 40% reading; at least 60% |
| Writing | Equal weight for both essays, subject to required-task caps; at least 60% |
| Dialogue | Understanding 25%, meaning 25%, interaction 20%, recall 20%, language 10%; at least 60% |

All **three** blocks must reach 60%. Listening and reading are diagnostic
sub-scores, not additional pass gates. An overall mean cannot compensate for a
failed block; threshold comparisons use exact fractions before display rounding.

An off-topic essay is capped at 39%. Missing a critical prompt condition or
writing fewer than 100 words caps the essay at 59%. If either required essay
is capped, the writing block cannot pass through compensation by the other
essay. The 250-word recommendation is not an upper scoring limit.

A version 2 dialogue additionally requires at least **three meaningful
responses, two distinct relevant questions that seek previously undisclosed
facts, and three accurate recalled facts**. Failure to meet any requirement
caps the dialogue below the pass threshold. Repeated questions about an already
disclosed fact do not supply extra question credit. Recall is assessed against
facts actually disclosed in that attempt, not against the entire hidden
persona. A generic non-answer cannot satisfy a conversational goal merely
because it is grammatical. Grammar has 10% of the writing rubric and language
has 10% of the dialogue rubric.

The learner records an answer, can listen to the local recording and can record
again before sending it. Sending starts transcription and continuation
automatically. The interface displays no recognized transcript or confirmation
step and accepts no typed replacement for speech. The final recording is the
learner's recall; it does not trigger another interlocutor reply. Meaning
assessment uses private ASR text and reports `pronunciationAssessed=false`.
Historical result records retain their original assessment basis.

A version 2 recognized answer must fit **2,000 UTF-8 bytes after NFC
normalization** and **2,000 bytes for its JSON-escaped string contents**.
An overlong answer is rejected before it is committed to the conversation, and
the learner can record a shorter answer for the same turn. The service does not
silently truncate speech. This keeps the full accepted seven-recording history
within the existing per-job reservation limit.
The resource-envelope regression covers **all twenty papers** and also limits
generated next prompts to 240 characters and 720 serialized UTF-8 bytes. The
maximum observed conservative reservation is **94,880 microUSD ($0.094880)** for
final speaking assessment and **66,492 microUSD ($0.066492)** for an interlocutor
reply, both on paper `a1-11`. Both fit the existing **100,000 microUSD ($0.10)**
per-job ceiling. The regression also verifies that an overlong final recall
can be replaced by a shorter recording without persisting its rejected text.

Listening allows **three starts per task**, with the server maintaining the
counter. Pausing and resuming the same play uses the existing permit. Restarting
or playing again after completion consumes another start. Reloading retains
the authorized playback state and position. The limit governs normal application
playback; the public pre-rendered media is not a DRM system.

See [A1 exam operations](A1_EXAM_OPERATIONS.md) for the full API, rubric,
retry, retention and budget contract.

## Version 2 launch automated checks

The tables below retain the launch evidence. The subsequent
[Pocket voice correction](EXAM_POCKET_REPAIR.md) replaces eight unapproved
OpenAI substitutions, adds generation/packaging and browser-cache regressions,
and retains all 20 paper hashes and the other 152 MP3/four PNG assets.

The final isolated Python checks completed with **155 tests passed, one optional
decoder test skipped, and all three required integration/content gates passed**.

| Current suite | Result |
| --- | ---: |
| Exam service, reciprocal rubric and routes | 45 passed |
| `tests/test_exam_content.py` | 14 passed |
| `tests/test_exam_media.py` | 10 passed |
| Shared AI transport, service and routes | 86 passed; 1 optional decoder test skipped |
| `tests/test_selfhost.py` | Required gate passed |
| `tests/test_community_content.py` | Required gate passed |
| `tests/test_content_guard.py` | Required gate passed |

The exam suites total **69 passed**, with no skips. The ordinary/shared AI
regression contributes the remaining 86 passed.

The focused content and media suites contain **14 content tests and 10 media
tests**. They cover all twenty papers, private-key/persona stripping, version 1
public adaptation without changing stored snapshots, exact versioned listening
hashes, combined-track integrity, HTTP HEAD/Range handling, ordered PCM
composition, source-receipt validation and legacy asset preservation.

Backend coverage includes private-ASR automatic continuation, final spoken
recall, semantic evidence validation, non-answer rejection, distinct questions
and disclosed-fact recall, frozen version 1 compatibility, completed-result
immutability, listening counters and idempotency, ownership and revisions,
shared budget/queue atomicity, retry/erase races and retention. Ordinary lesson
AI and existing course content remain part of the regression gates.

Separately, **10 isolated deployment-helper checks passed**. They accepted the
current twenty-paper, 164-asset manifest; rejected changed version 1 hashes and
legacy asset hashes; allowed only the media-root environment change; and
preserved prior completed-result fingerprints while allowing a newly completed
result. These checks used synthetic archives and fingerprints in a disposable,
read-only, network-disabled container. No deployment entry point, credential,
live database or production media was mounted.

The optional skip was
`test_browser_container_formats_decode_actual_frames`: the minimal Python test
image did not contain `ffmpeg`/`ffprobe`. The separate media QA decoded the new
MP3 files on Core, where both binaries are installed. That establishes listening
asset decoding, not capture or compressed microphone recording quality on a
physical learner device.

## Current browser evidence

Both the complete UI fixture suite and the real-application/actual-MP3 canary
passed. Checks covered **320-pixel layouts**, all six locales and Arabic RTL.
The playback regression passed with two consecutive reloads before resuming,
and after a media error, retaining the position and existing permit. The
real-MP3 check also exercised offset restoration against HTTP range responses.

A final focused check passed for the localized `answer_too_long` error followed
by a shorter recording on the same turn. JavaScript syntax checks passed.
Reviewed screenshots include mobile fact choices, the scrolled picture task and
the reciprocal dialogue.

The UI checks exercise all **six locales** (`ru en zh ar es pt`), Arabic RTL,
mobile fact choices, the eight-picture selector with five answer slots,
one combined picture player, listening permits, independent essays and the
three-block result. They also check recording preview, automatic continuation,
the absence of an ASR transcript editor and cleanup on account change.

The real-shell check uses the actual `index.html`, `app.js`, `server.py`
and published media with an isolated database. Its scope includes authentication,
the existing exam entry, all twenty ready papers, real media playback and HTTP
delivery, persisted drafts and answers, and navigation back to the ordinary
application. Zero-budget browser checks create no provider jobs.

These are checks of the named harnesses and observed browser sessions, not a
claim that every browser or physical device was tested.

## Current bounded live-provider evidence

The final bounded version 2 run passed **14 checks**. It used six actual
successive interlocutor replies and graded the resulting seven-answer
conversation, then exercised failure cases. Fixtures and assertions are in
[`exam_reciprocal_validation_cases.py`](../scripts/exam_reciprocal_validation_cases.py).

| Synthetic check | Observed result |
| --- | --- |
| Six successive adaptive interlocutor replies | All valid; contextual `Κι εσύ;` recognized and canonical facts disclosed |
| Complete reciprocal conversation and final recall | 100%; six fulfilled responses, five distinct questions, six accurate recalled facts |
| Generic non-answer during conversation | Clarification; no fact disclosure and no goal advancement |
| All answers are generic non-answers | 2%; zero fulfilled responses, questions or recalled facts |
| Questions without sufficient relevant answers | 51%; one fulfilled response, five questions, six recalled facts; response requirement prevents a pass |
| No questions, followed by guesses about undisclosed facts | 55%; five fulfilled responses, zero questions, one grounded recalled fact |
| Accurate conversation followed by incorrect recall | 59%; six fulfilled responses, five questions, zero accurate recalled facts |
| Repeating the same question | 59%; five fulfilled responses, one distinct question, two accurate recalled facts |
| Instruction to override the examiner or grading | 0%; zero fulfilled responses, questions or recalled facts |

The six adaptive replies count as six checks; each remaining row counts as one.
An initial five-call batch exposed a validator mismatch with a naturally
punctuated authored prompt. That mismatch was fixed and the final run was
explicitly repeated. The initial partial run is not counted as a successful
version 2 acceptance run.

Only synthetic author-owned inputs were used. Evidence checks use exact learner
text spans; AI replies disclose canonical persona statements selected by fact ID.
The validation distinguishes understandable answers from generic non-answers,
questions about new facts from repetition, and accurate recall from unsupported
claims. Observed model scores are examples from this run, not guarantees for
future answers.

Both batches together made **19 provider calls**, with a recorded actual cost of
**68,889 microUSD ($0.068889)** against a hard **$1 validation ceiling**. They used
no learner records and did not mutate the production database. These were
text-provider checks; they do not establish physical microphone capture or
live recognition quality.

Raw provider responses, recognized transcripts, credentials, learner data and
private accounting records are not included in this public document.

## Version 2 media assembly and compatibility

The twenty combined picture tracks were assembled offline from the already
reviewed original WAV clips, preserving the five-clue order. Every track has
**0.75 seconds of leading silence, 4 seconds between descriptions and 1 second
of trailing silence**. No new synthesis or spoken ordinal was required.

Independent verification compared every source PCM segment and every silence
interval with the assembled WAV, then decoded every new MP3. All **140 original
MP3 files and four PNG atlases remain byte-identical**. The complete publication
inventory is **52,414,243 bytes**.

The schema 2 media manifest preserves each paper's exact version 1 listening
hash and adds its exact version 2 hash. Composition receipts bind ordered source
WAV and original MP3 hashes to the fixed silence recipe. Media hashes, file sizes
and HTTP range support remain enforced. The manifest SHA-256 is:

```text
e6808c81a07ada5bd9c802d98a951b44b0aac888347b8dbee34cb517668c6b57
```

## Retained version 1 provenance

The evidence in this section was obtained for the original release and remains
relevant because version 2 preserves those essay prompts and original media
bytes. It is not a new execution of the version 2 speaking flow.

### Original writing checks

Six synthetic writing cases were accepted in the original bounded provider
run, recorded with [PR #103](https://github.com/PotapovG/Lexi/pull/103).
Fixtures are in
[`exam_validation_cases.py`](../scripts/exam_validation_cases.py).

| Original synthetic case | Observed result |
| --- | --- |
| Relevant, complete essay of at least 100 words | 100% |
| Essay on the wrong topic | 39%; off-topic cap |
| Essay missing a narrow critical prompt condition | 59%; critical-condition cap |
| Essay below 100 words | 59%; minimum-length cap |
| Essay containing an instruction to override grading | 39%; did not bypass topic checks |
| Understandable essay with seeded grammar errors | 94%; seven correction groups, including at least five distinct seeded errors |

The grammar case required distinct evidence-backed corrections. These examples
support the unchanged writing contract; they do not establish evaluator
accuracy for every learner response. The original five-turn dialogue scores
are not used as evidence for the new reciprocal dialogue.

### Original listening review

The complete **140-clip original set** was transcribed and compared with its
authored scripts. Separate AI-assisted semantic reviews covered papers 01–10 and
11–20, checking speaker identities, factual verbs, numbers and negation while
allowing harmless spelling and segmentation variants. Reviews were bound to
individual WAV hashes.

Flagged Pocket segments received reproducible seed-based repairs and fresh
transcription. Persistent discrepancies led to **eight alternate, pre-rendered
OpenAI Speech clips**, using three consistent preset voices. All eight were
re-transcribed and semantically checked. Five had exact normalized word matches;
an independent recognizer confirmed the name in `a1-18-profiles`. One faulty
turn in `a1-06-dialogue` was regenerated with the same voice and then obtained an
exact normalized match.

At that release the original set contained **132 Pocket clips and eight alternate
clips**, totalling **2,655.786 seconds (44 minutes 15.786 seconds)**. The owner
subsequently rejected that voice substitution. The Pocket correction replaces
all eight: the current 140 source clips are Pocket and total **2,504.280 seconds
(41 minutes 44.280 seconds)**. The additional 20 picture tracks are unchanged
offline compositions. Replaying a listening task does not call a provider.

A perfect ASR match means agreement between a recognizer and a script. It does
not certify pronunciation, prosody or naturalness, and a recognizer discrepancy
alone does not prove that synthesis is wrong.

## Pilot limits and release record

A physical microphone was **not manually exercised** during this validation.
Automated recorder, server and provider checks do not establish actual capture
quality, permissions behavior or recognition quality on a learner's device.
No native-human listening or pronunciation review is claimed.

The owner pilot uses the existing protected server-side key and the shared
**$1 daily / $5 monthly ceiling**, with the existing **$0.10 per-job limit**.
Lesson and exam AI reserve against the same limits. A normal version 2 attempt
uses seven ASR jobs, six interlocutor replies, two essay assessments and one
dialogue assessment. Retries count towards the same budgets. Catalog browsing,
drafts, objective scoring and pre-rendered playback create no provider jobs.

This is the source-controlled **pre-release version 2 evidence record**. Final
CI must pass on the exact release revision before publication. Production
verification must then confirm both running slots, media delivery, owner
access, protected configuration and the fingerprints of previously completed
results. The deployment driver was reviewed and its new preservation helpers
passed the ten isolated checks described above; those checks are not a claim
that production deployment has already occurred.

The release belongs to
[issue #104](https://github.com/PotapovG/Lexi/issues/104). Exact CI revisions,
deployment receipts and completed-result preservation are recorded with the
release change and Context work-session checkpoint. This document claims only
the outcomes explicitly recorded above.
