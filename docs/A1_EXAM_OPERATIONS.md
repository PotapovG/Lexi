# A1 practice exam operations

## Scope and content

This is Lexi's authored practice format, covering the independently described learning
objectives of printed chapters 1–10. It is not an official examination paper,
certification, or publisher reproduction. The owner requested this specific exam
experience on 2026-11-29. It reuses the existing login, language choice and Greek
input assistance. Ordinary course grades, learning receipts, card IDs and SRS
remain separate.

There are 20 independently authored papers. Each has three listening tasks,
two reading tasks, two compositions of at least 100 words, and five spoken
responses to a text examiner. For writing, 100–250 words is suggested practice
length; 250 is **not** an upper scoring limit. A 6,000-character technical limit
applies to each composition.

Pre-rendered synthetic listening audio and generated illustrations are public
assets. They require no per-listen paid request. Answer keys, evidence excerpts,
listening scripts and image scene descriptions are omitted from candidate
responses. Full keys/scripts are returned only for the authenticated owner's
completed attempt. Raw JSON papers and Python sources must not be in the HTTP
static allowlist. Papers and media must pass their content/manifest validation
before production activation.

## Scoring

All scores are percentages. Five objective tasks use their fixed answer keys:
each task is a fraction of correct items, unanswered items count as incorrect.
The three listening tasks have equal weights within listening; the two reading
tasks have equal weights within reading.

The three final blocks are:

| Block | Computation |
| --- | --- |
| Understanding | 60% listening + 40% reading |
| Writing | Equal mean of the two composition scores |
| Dialogue | AI rubric for the five confirmed responses |

Each of the **three blocks must be at least 60%**. The overall mean is informative
and cannot compensate for a failed block. Listening and reading remain visible
diagnostic sub-scores. Fractions are compared before display rounding.

Writing feedback covers each distinct detected error in up to thirty concise groups, grouping
repeated instances. The writing response has a 4,000-token cap, with 2,200 for
dialogue assessment and 500 for each examiner reply; ordinary lesson defaults
remain 900/1,400. Feedback is evidence-checked, but is not a claim of infallible
linguistic certification.

Each composition's rubric is task completion 40, intelligibility 25, organization
15, vocabulary 10 and grammar 10. The server caps an off-topic composition at 39,
and a missing critical topic condition or fewer than 100 words at 59. Predominantly
non-Greek text is capped at 39. If either required composition has one of these
caps, the writing block cannot exceed 59: a second strong composition cannot
replace the omitted required task. More than 250 words is not penalized merely
for length.

Dialogue weights are understanding 40, communicated meaning 30, interaction 20,
and language 10. Fewer than three fulfilled communicative goals caps the dialogue
score at 59. Short, relevant A1 answers can fully meet simple goals. There is no
acoustic pronunciation, accent, fluency-speed, or voice-quality score.

The learner explicitly confirms each recognized transcript and can correct an
ASR error. A recording and successful ASR job are required before confirmation;
a typed-only request cannot create a speaking turn. The original and confirmed
transcripts plus an edited flag are retained. Only the confirmed transcript and
edited flag are sent for dialogue/meaning assessment. The result records
`assessmentBasis=confirmed_transcript`, `transcriptEdited`, and
`pronunciationAssessed=false`.

## Configuration and activation

The feature defaults off and uses the existing protected `LEXI_OPENAI_API_KEY`.
Do not print the secret, place it in source, or pass it to the browser.

- `LEXI_EXAM_STAGE=disabled|internal|pilot|enabled`; default `disabled`.
- `LEXI_EXAM_COHORT` defaults to the existing `LEXI_AI_COHORT`.
- `LEXI_EXAM_MEDIA_ROOT` is the read-only external directory containing `audio/`
  (140 MP3 files) and `images/` (four 4-by-2 PNG atlases). Its default is
  `exam-media/` beside the application. Both workers must see the same media.
- `LEXI_EXAM_SPEECH_VALIDATED=1` permits exam microphone processing after
  validation; it defaults false. This does **not** enable ordinary lesson
  speech or alter `LEXI_AI_SPEECH_VALIDATED`.
- Financial limits reuse `LEXI_AI_MONTH_USD`, `LEXI_AI_DAY_USD`, and
  `LEXI_AI_JOB_USD`. Owner/global reservations include both lesson and exam
  jobs in one SQLite transaction. Exam queue allowance is three pending jobs
  for the two compositions and dialogue assessment submitted atomically;
  ordinary lesson enqueue retains its two-job allowance.
- Shared default concurrency is two, global pending queue sixteen, and daily
  jobs per owner forty. One complete exam normally uses thirteen paid jobs:
  five transcriptions, five text replies, two composition assessments and
  one dialogue assessment. Re-recordings and explicit retries add jobs.
- `ffmpeg` and `ffprobe` must be available for browser WebM/Ogg/MP4 decoding.
  No new browser/device TTS dependency is added.

A non-disabled stage with a key starts bounded workers. No paid request occurs
on import, catalog lookup, starting a paper, saving a draft, objective scoring,
or audio replay. Upload only queues work; provider requests run off the HTTP
request thread. Use an owner-only cohort for initial deployment. Root-owned
configuration changes and deployment must follow the existing reviewed
applicator and CI gates.

## HTTP and persistence contract

`GET /api/exam` returns the paper catalog, current owner's recent attempts,
and capabilities. `GET /api/exam?runId=<UUID>` returns an owned attempt.
`GET /api/exam/capabilities` returns the independent exam capabilities.

`POST /api/exam` accepts an action and a new canonical UUID `requestId`.
Actions are `start`, `save`, `confirm_turn`, `submit`, `retry`, and
`erase_run`. Except for `start`, writes include `runId` and the current
integer `revision`. A repeated request ID with the exact same body returns
current owned state without paying again; a changed body conflicts.

Drafts use `answers: {itemId: optionId}` and
`essays: {writing1: text, writing2: text}`. Submission freezes the attempt
and enqueues all three final assessments atomically. Each composition must
contain text; under-length work may be submitted and gets explicit feedback
and a score cap. Five confirmed dialogue turns are required. Objective blanks
remain zero. No provisional passing result is emitted while AI jobs are
pending or failed.

`POST /api/exam/audio?runId=...&revision=...&requestId=...` accepts one raw
audio blob with its supported MIME. Origin, login, displayed-owner header,
feature gate, body/MIME limits and shared decoder-preparation capacity are
checked before body buffering. Audio is restricted to ten MiB and ninety
seconds and validated server-side. The shared preparation semaphore allows
two buffered/decoding uploads across both lesson and exam routes.

Every write requires same-origin `Origin` and a current `X-Lexi-Owner`
matching the account shown in the UI. Reads scope by authenticated owner.
Revision checks prevent a stale tab from replacing a newer draft.

The new tables are `exam_runs`, `exam_jobs`, and `exam_operations`.
They are additive to existing SQLite data. Exam attempts freeze their own
paper version and rubrics, so a later content revision does not rewrite
historical grading.

## Error handling, accounting and privacy

Provider/network/schema failures are displayed as unavailable assessments,
not invented zero grades or a pass. A retry is explicit and replaces only
the failed/unknown request. Unknown paid calls retain their financial
reservation. Model refusals or invalid evidence never become passing scores.
Feedback requires exact source quotations; arbitrary extra fields, fabricated
quotes, out-of-range criterion points and duplicated/missing rubric entries
are rejected.

Worker leases, owner-generation fences and run-generation fences prevent a
late response from restoring deleted content. Interrupted jobs become
unknown and are never automatically billed for a second attempt.

Audio files are private, randomized, mode 0600 and removed after processing;
orphan/expired recordings are removed within the one-hour retention window.
Transcript/draft/result text is retained for thirty days, then scrubbed.
The existing global AI erase action also scrubs exam attempts and recordings;
ordinary course progress is preserved. Minimal financial/idempotency
tombstones remain. Raw provider bodies, credentials and learner audio are
never logged or committed.

## Validation

Offline:
```sh
python3 tests/test_exam_content.py
python3 tests/test_exam_media.py
python3 tests/test_exam_service.py
python3 tests/test_exam_routes.py
node tests/test_exam_ui.cjs
```

Also run the repository's required content/self-hosting gates and existing AI
service/route regressions, since the financial ledger and privacy erase path
are shared. The service tests use fake providers, synthetic WAVs and temporary
SQLite data; the route tests use an isolated HTTP server. They verify three-block
thresholds, two essays, topic/word caps, exact evidence, original/edited ASR,
no typed speaking bypass, queue/budget atomicity, explicit retry, ownership,
privacy races, lease expiry, retention and server-side key protection.

Before enabling speech for a cohort, conduct a bounded synthetic live-provider
check for relevant/off-topic writing, natural text dialogue, transcript
recognition and validation failures. Record the actual charge/reservations
privately and public only aggregate metadata. Automated structure checks are
not a substitute for human linguistic review.

## Packaging listening media

The 32 original illustrations are arranged in four atlases; each paper presents
eight pictures and five clues. The atlases are reused across papers, with
different spoken situations and answer choices. Voices are synthetic.

Generate the independently authored listening scripts explicitly with
`scripts/generate_exam_audio.py` in the installed offline Greek Pocket runtime.
Eight final clips use one-time pre-rendered OpenAI built-in voices after
source-fidelity review; the others use Pocket. Each audio entry records its
engine provenance. This does not add a live Speech API dependency to Lexi.
The web service never imports a synthesis model or starts synthesis. First turns name
their speakers naturally; very short phrases are grouped with an adjacent
sentence by the same speaker. The deterministic seed overrides are in `content/exams/audio_variants.json`;
cache fingerprints bind the exact model/configuration/preset audio. Check
audio fidelity before release: synthesis
and ASR can both confuse names, numbers and factual verbs.

After review, encode and fingerprint the external assets:

```sh
python3 scripts/build_exam_media_manifest.py --media-root /path/to/exam-media
```

This requires the generated `wav/` receipts and four complete PNGs in `images/`.
It writes `audio/` and `content/exams/media.json`. Commit the manifest only.
Publish `audio/*.mp3` and `images/*.png` in `LEXI_EXAM_MEDIA_ROOT`; the WAVs,
model weights, ASR audit and generation caches are offline build artifacts.
The server checks size and SHA-256, binds each paper to its listening source
hash, supports audio range requests, and refuses a paper with missing or stale
media. Assets never expose listening scripts or answer keys.

For optional self-hosted exams, use `compose.yaml`, `compose.ai.yaml` and
`compose.exam.yaml` together, with verified assets in `./exam-media`. Ordinary
self-hosting continues to work with the exam feature disabled and no media.

The initial owner cohort uses a shared $1 daily and $5 monthly envelope, with
the existing $0.10 per-job limit. The old $0.20 daily allowance could reject
the three final assessments at maximum input sizes. These limits are spending
ceilings shared with ordinary AI activities, not prepaid credit.
