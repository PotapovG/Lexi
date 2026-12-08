# A1 practice exam operations

## Scope and versions

Lexi's twenty original practice papers follow the independently described learning
objectives of printed chapters 1–10. They are practice material, not official
examination papers or publisher reproductions. The owner requested the first
release on 29 November 2026 and then requested this mobile/listening/conversation
revision after trying it on a phone.

The section reuses existing login, locale and Greek input assistance. Ordinary
course grades, learning receipts, card IDs and SRS remain separate.

New attempts freeze version 2 of a paper. Each contains three listening tasks,
two reading tasks, two compositions of at least 100 words, six reciprocal spoken
interactions and a final spoken recall. Writing's 100–250-word range is a
suggestion; 250 is not an upper scoring limit. Each composition has a
6,000-character technical limit.

Version 1 attempts retain their frozen paper and completed grades. Unfinished
version 1 conversations can finish their original five turns through the new
private-ASR path. A stored, previously recognized answer can continue without
asking the learner to edit or confirm it. Finished historical scores are never
silently recalculated.

## Handwritten compositions

Both existing composition tasks can accept camera/gallery photos. See
[handwritten compositions](EXAM_HANDWRITING.md) for the review flow, optional
decoder, bounded cost, privacy and deployment requirements.

## Mobile tasks and listening

Fact matching uses readable fact cards and named choices on phones, including
the six-person reading task. Picture matching presents eight tappable scenes,
a five-question selector and visible selected-image summaries. Desktop retains
a compact comparison layout.

Each of the three listening tasks has one player and three permitted playback
starts per attempt. The picture task's single recording contains all five
descriptions in order, separated by four seconds of silence. Its lead and tail
silence are 0.75 and 1.0 seconds. The five individual source recordings remain
available for frozen version 1 content and build provenance, but are not five
separate learner players.

The server atomically persists listening counters and the most recent permit.
An idempotent `listen_start` request consumes at most one permit; a different
request cannot exceed three even across tabs. Pause/resume uses the same
playback, while an explicit restart or completed replay uses another permit.
The UI retains the current permit and position for ordinary reload/resume.
A browser autoplay rejection can be retried with a user tap using the same
permit rather than charging another playback.

This is an application-level practice limit. Pre-rendered synthetic MP3s and
illustrations remain public assets; it is not a claim of DRM or access control
over downloaded audio. Playback itself does not call a paid provider.

## Reciprocal conversation

Version 2 uses `format=reciprocal_v2` and seven recordings:

1. Six conversation exchanges with one consistent fictional interlocutor.
2. A final spoken account of what the learner learned about that interlocutor.

Each persona has six canonical facts: name, origin, residence, work/study,
languages and a relevant daily routine. Only the name is disclosed in the
opening. Other facts are supplied in response to meaningful learner questions.
The server renders the exact authored statements selected by validated fact
IDs; the model cannot write a new biography in its response.

The model chooses a neutral acknowledgement, identifies questions with exact
private evidence, and asks one short contextual follow-up. It advances the
learning goal only after a meaningful answer. A generic nonanswer leads to a
simpler clarification of the current goal. The six-exchange limit still leads
to the final recall prompt, so repeated nonanswers cannot produce an endless
or unbounded paid conversation. The partner does not praise correctness, tutor,
correct grammar or announce a provisional grade during the dialogue.

The final assessment uses the actual prompts and privately recognized speech.
A learner question can be short or imperfect if its meaning is clear, including
a contextual “and you?”. Repeating a question about an already disclosed fact
does not earn a new interaction point. Final recall receives credit only for
correct facts that were actually disclosed in the opening or partner replies.

### Recording and privacy

The learner records, stops, optionally listens to the local recording, and
sends it. Re-recording before sending is local and makes no provider request.

After upload, ASR automatically advances to the partner reply; the final recall
is stored without an extra partner-generation call. There is no displayed
transcript, typed replacement, recognition-confirmation question or
`confirm_turn` action. A typed-only request cannot create a spoken response.

For version 2, each NFC-normalized recognized response must fit both 2,000
UTF-8 bytes and 2,000 bytes for its JSON-escaped string contents. An overlong
response returns recoverable `answer_too_long` before advancing or storing a
turn in the conversation history. The learner records a shorter answer to the
same prompt; no recognized text is shown or silently truncated. The limit
keeps every accepted conversation within the existing per-job reservation
ceiling. Worst-case reservations across all twenty papers are regression
checked. Frozen version 1 history and completed results are not rewritten.

Recognized text is private server-side evidence. Candidate API snapshots omit
raw/edited/original transcript fields, recognition previews and evidence quotes
from speaking results. The interface shows submitted-answer markers, the
partner's text, scores and concise feedback. The assessment basis is
`private_asr`; no pronunciation, accent, speaking-speed or acoustic-quality
score is claimed. Historical stored results remain unchanged even where their
original basis was a previously confirmed transcript.

## Scoring

All scores are percentages. Five objective tasks use fixed answer keys:
each task is the fraction of correct items, and unanswered items are incorrect.
The three listening tasks have equal weights within listening; the two reading
tasks have equal weights within reading.

| Block | Computation |
| --- | --- |
| Understanding | 60% listening + 40% reading |
| Writing | Equal mean of the two composition scores, with required-task caps |
| Dialogue | Versioned semantic conversation assessment |

Each of the three blocks must reach at least 60%. The overall mean is
informative and cannot compensate for a failed block. Listening and reading
remain visible diagnostic sub-scores, not additional independent pass gates.
Fractions are compared before display rounding.

Writing weights remain task completion 40, intelligibility 25, organization 15,
vocabulary 10 and grammar 10. An off-topic essay is capped at 39; a missing
critical condition or fewer than 100 words is capped at 59. Predominantly
non-Greek text is capped at 39. If either required essay has one of these caps,
the writing block cannot exceed 59. More than 250 words alone is not penalized.
Feedback identifies distinct detected errors in up to thirty concise groups.

Version 2 dialogue weights are:

| Criterion | Maximum |
| --- | ---: |
| Understanding | 25 |
| Communicated meaning | 25 |
| Reciprocal interaction | 20 |
| Recall of disclosed facts | 20 |
| Language | 10 |

A passing dialogue additionally requires at least three meaningful responses,
two distinct relevant learner questions that seek new persona information, and
three accurately recalled disclosed facts. If any condition is missing, the
dialogue score is capped at 59. Interaction and recall criterion points are
also bounded by the number of credited questions/facts. Repeated bare “I don't
know”, incomprehensible words, unrelated Greek and invented biography cannot
be upgraded into success merely by an optimistic model score. Numeric-only
answers are left to semantic context rather than automatically rejected.

Version 1's historical rubric remains available for frozen attempts:
understanding 40, meaning 30, interaction 20, language 10, and its original
three-fulfilled-goal pass condition. Completed results are immutable.

## Configuration and cost boundaries

The feature defaults off and reuses the protected `LEXI_OPENAI_API_KEY`.
Never expose the key to the browser, source, logs or public receipts.

- `LEXI_EXAM_STAGE=disabled|internal|pilot|enabled`; default disabled.
- `LEXI_EXAM_COHORT` defaults to the existing `LEXI_AI_COHORT`.
- `LEXI_EXAM_MEDIA_ROOT` is the external read-only media directory, with
  160 MP3 files and four illustration atlases. Sixty tracks are used by new
  papers; the other hundred are retained source/legacy picture clips.
- `LEXI_EXAM_SPEECH_VALIDATED=1` permits exam microphone processing after
  validation. Ordinary lesson speech has its own unchanged flag.
- Shared monetary limits remain `LEXI_AI_MONTH_USD`,
  `LEXI_AI_DAY_USD` and `LEXI_AI_JOB_USD`. Owner/global reservations include
  ordinary lesson and exam jobs in the same SQLite transaction.
- Shared defaults remain two workers, sixteen globally pending jobs and forty
  daily jobs per owner. The exam permits three pending final-assessment jobs;
  ordinary lesson enqueue retains its two-job allowance.
- A complete new exam normally makes sixteen paid jobs: seven ASR jobs, six
  partner replies, two essay assessments and one dialogue assessment.
  Explicit retries and recordings sent again add jobs. Local preview and
  listening replay do not.
- Essay and reciprocal-dialogue assessment output limits are 4,000 tokens;
  a reciprocal partner reply has a 1,200-token limit. Legacy dialogue limits
  and ordinary lesson limits remain versioned and unchanged.
- `ffmpeg` and `ffprobe` decode browser WebM/Ogg/MP4 recordings. There is
  no device TTS dependency or runtime synthesis of listening materials.

The initial owner cohort used shared $1 daily, $5 monthly and $0.10
per-job ceilings. Current deployments may configure a verified promotional-credit
period and a different monthly cap; see [AI allowance](AI_BUDGET.md). They are spending ceilings, not prepaid credit. A blocked
follow-up preserves the recognized answer and allows explicit continuation
without recording or transcribing it again.

No paid call occurs on import, catalog lookup, starting a paper, draft saving,
objective scoring or audio playback. Upload only queues bounded work; provider
calls run off the HTTP request thread.

## HTTP and durable state

`GET /api/exam` returns the authenticated owner's catalog/recent attempts.
`GET /api/exam?runId=<UUID>` returns an owned attempt, and
`GET /api/exam/capabilities` returns the independent exam capabilities.

`POST /api/exam` accepts `start`, `save`, `listen_start`,
`continue_turn`, `submit`, `retry` and `erase_run`, with a canonical UUID
`requestId`. Except for start, writes include the owned `runId` and current
integer `revision`. Listening adds `taskId`. Continuation accepts no
transcript text. Repeating an identical request ID returns current owned state
without repeating the action or paid work; a changed body conflicts.

Drafts use `answers: {itemId: optionId}` and
`essays: {writing1: text, writing2: text}`. Submission freezes the attempt and
atomically enqueues both essay grades and the dialogue grade. Both essays must
contain text; under-length work can be submitted and receives its explicit cap.
The required number of spoken responses depends on the frozen paper version.

`POST /api/exam/audio?runId=...&revision=...&requestId=...` accepts one raw blob.
Origin, authentication, displayed-owner header, feature gate, MIME/body limits
and shared preparation capacity are checked before buffering. Uploads remain
limited to ten MiB and ninety seconds, with server-side decoder validation.

Every write requires same-origin `Origin` and `X-Lexi-Owner` matching the
account displayed in the UI. Revision checks prevent a stale tab overwriting a
newer draft. Listening counters use an additive `exam_runs.listening` column;
the existing runs/jobs/operations tables and frozen paper snapshots remain
authoritative. No ordinary learner/SRS table is repurposed.

## Failure handling and retention

Provider, network and schema failures are unavailable/retryable work, not
invented zero grades or a pass. Retry is explicit. Unknown paid calls retain
their reservation. A failed reply can retry against the stored private ASR
answer; it need not make another ASR call. Failed recognition requires a new
recording rather than a typed workaround.

Exact quoted evidence, IDs, criterion ranges and schema shapes are checked.
Generation fences and worker leases prevent late responses restoring erased
content. Interrupted jobs become unknown and are not automatically billed twice.

Server audio files are private, randomized and mode 0600, removed after
processing; orphan recordings expire within one hour. Private transcript,
draft and result text retains its existing thirty-day window. Global AI erase
also scrubs exam attempts and audio while preserving ordinary course progress.
Minimal financial/idempotency tombstones remain. Raw provider bodies, access
codes, learner recordings and credentials never enter Git or public logs.

## Media packaging and compatibility

The four original atlases contain 32 scenes, reused across papers with different
clues and order. Existing listening source text and all 144 published version 1
assets remain byte-identical in this revision.

The offline builder validates all source WAV receipts, joins the five picture
clips as exact PCM with the fixed silence recipe, encodes twenty new MP3s and
records ordered source WAV/MP3 hashes. No TTS model, key, provider call or new
spoken wording is used.

```sh
python3 -B scripts/build_exam_media_manifest.py \
  --media-root /path/to/exam-media \
  --previous-manifest /path/to/previous/content/exams/media.json \
  --preserve-existing
```

Manifest schema 2 binds each paper's exact listening hash separately for
versions 1 and 2. A version 2 hash cannot authorize a changed version 1 payload.
Every asset remains size/SHA-256 checked with HEAD and Range support. New
combined entries also carry the ordered composition recipe. Publish only
`audio/*.mp3` and `images/*.png`, never WAVs, build receipts or model weights.

The web service never imports a synthesis model. Self-hosted exams still use
`compose.yaml`, `compose.ai.yaml` and `compose.exam.yaml` with separately
verified media; ordinary self-hosting works with exams disabled.

## Validation and release

Run content, media, service, route and reciprocal-policy tests plus the mobile
browser journey and real-shell canary. Shared AI accounting/privacy changes
require their existing service/route regressions. Required repository gates
remain community content, originality, self-hosting and the full CI workflow.

New gates cover persistent concurrent playback limits; exact combined audio
order/silence; strict versioned manifests; hidden persona and ASR fields;
automatic ASR/reply/recall; no typed bypass; meaningful answers/questions/recall;
legacy attempts; and readable mobile facts/pictures at narrow widths and RTL.

Before release, run bounded synthetic live-provider checks for a meaningful
reciprocal conversation, generic nonanswers, missing questions and fabricated
or missing final recall. Report actual results and reservations, not a promise
of infallible language assessment. Never use real learner submissions as QA
fixtures or read a purchased textbook.

Deployment uses the existing reviewed applicator after exact merged-main CI.
Only the versioned media-root setting needs to change; credentials, cohort,
budgets, feature and ordinary speech flags stay unchanged. Preserve exact
prior code/media for rollback and verify existing completed result bytes.
