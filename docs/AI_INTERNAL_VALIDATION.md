# Internal AI validation — 2026-11-28

This records a bounded technical validation of Lexi's existing AI implementation before an internal, owner-only lesson-summary rollout. It is not the speech-quality acceptance report required by issues #61 and #65.

## Scope and source

The initial real lesson-summary probe used deployed source `4065092ded7b59934a351743bd91e68692f2111e`. Subsequent dialogue probes used the reviewed readiness changes in this pull request, including the same `dialogue_request` builder and curriculum validator called by production.

All learner answers and lesson evidence in the probes were synthetic. Speech inputs were short, author-owned Pocket Listening audio, including converted copies for browser container formats. No real account history, login codes, private learner recordings, API keys or cohort identifiers belong in this report.

The supplied existing API key authenticated successfully to both configured models. This verifies API access, not the account balance or the amount/eligibility of a credit grant.

## Observed results

| Check | Observation | Practical limit |
|---|---|---|
| Lesson summary | Correctly identified five correct answers, corrected the deliberately wrong greeting, and distinguished a skipped item from an unverified item. End-to-end probe took 5.325 seconds. | One synthetic Russian-language example; not a multilingual pedagogical evaluation. |
| Replay/idempotency | Replaying the same operation and requesting the cached summary with another operation did not make another provider call. | Separate offline tests cover concurrency, erasure and explicit retry. |
| WAV transcription | `Είμαι από την Κύπρο.` was recognized exactly without reference text supplied to ASR. Probe took 1.395 seconds. | Clean synthetic speech, 1.84 seconds; not evidence about learner accents. |
| WebM/Opus, Ogg/Opus, M4A/AAC | Each passed the production audio validator and transcribed `Μένω στη Λευκωσία.` exactly. | Files were converted with ffmpeg; physical Safari/Chrome microphone capture remains unverified. |
| Silence | Synthetic silent audio was rejected before any paid transcription request. | Real quiet rooms, clipping and background noise still need recorded examples. |
| Reading comparison | Exact recognition matched the reference; an intentionally incomplete reference comparison showed the expected missing material. | Text alignment only. It does not measure accent, stress, phonemes or pronunciation. |
| Five-turn dialogue | Five distinct questions, five meaningful replies accepted, correction of `Εγώ είναι` to `Εγώ είμαι`, and clean completion without a sixth question. | Synthetic text replies through the real semantic request builder; ASR was tested separately. |
| Dialogue scope control | One of five generated replies was replaced by the existing safe vocabulary fallback. | The quality/naturalness of these fallbacks needs Greek-language review before the learner speech pilot. |

Individual dialogue requests took approximately 1.54–3.45 seconds in this run. These observations are examples, not latency guarantees or percentile measurements.

The dialogue used questions about name, origin, residence, wellbeing and a friend's origin. The deliberate grammatical error remained understandable and counted as a completed turn. The final response carried no next question.

## Defects found and fixed

- A failed/cancelled/unknown summary could remain permanently cached for a lesson and language. The explicit retry endpoint creates one successor, preserves historical receipts and unknown cost, and applies fresh budget checks. It never retries a paid request automatically.
- The actual Responses usage included separate 30-minute and 12-hour cache-write counts that the earlier parser treated as unknown. The parser now accepts and validates that exact shape, retains bounded metadata and rounds the estimate upward.
- Responses previously inherited the project's service tier. New requests explicitly select `default`; non-default or unknown returned tiers retain a reservation instead of being priced as Standard.
- Typed dialogue replies and edited transcripts could be rejected by an inflated reserve on later turns because the entire saved state was counted, including duplicate transcript fields. Reservation now covers the actual provider request/schema and remains conservative.
- Changing interface language replaced the lesson-summary DOM twice and detached the AI state. The real `board.js` integration test now verifies preserved drafts, conversation state and language provenance.
- Some extracted questions relied on a missing previous sentence, imposed a fixed learner name or repeated the same intent. Eight independently answerable derived prompts are now selected. Original lesson/card/reading text and stable IDs remain unchanged.
- The deploy rollback could restore slot pointers with mode `0600` under the process umask. Both promotion and rollback now atomically publish root-owned `0644` pointers readable by the DynamicUser services.
- The production systemd units denied non-local traffic. A narrowly scoped operator helper prepares additive API/DNS IPv4 exceptions and the private environment-file attachment for the two Lexi units. It preserves the existing deny-by-default policy and does not restart services.

## Cost evidence

The validation guard had a hard aggregate ceiling of **$0.50**, reserved before every call, with no automatic provider retries. Ten calls were made: one summary, four short transcriptions and five semantic dialogue turns.

| Item | Conservative tariff estimate |
|---|---:|
| Four transcriptions (reported two billed seconds each) | $0.000600 |
| Five dialogue responses, confirmed `default` service tier | $0.005042 |
| First summary, assuming Standard pricing | $0.002475 |
| Combined estimate with that assumption | $0.008117 |

The first summary used the old provider adapter, which did not persist the returned service tier. Its $0.002475 figure is therefore a Standard-price estimate, not a confirmed historical charge. The private guard deliberately retains **$0.10** for that call; its total charged-or-reserved value is **$0.105642**. Unknown reservations have not been cleared to make the result look cheaper. Provider billing remains the authority.

Prices and usage contracts checked against official documentation:

- [GPT-6.1 Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra)
- [GPT Transcribe](https://developers.openai.com/api/docs/models/gpt-transcribe)
- [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)
- [Responses service tier](https://developers.openai.com/api/reference/resources/responses/methods/create)

## Offline regression evidence

The readiness changes passed the following relevant local checks before publication:

- 53 AI service tests and 12 AI route tests.
- 11 provider/audio transport tests; one compressed-audio test was skipped in the Python-only container. The real compressed files above passed on the host with ffmpeg; CI also tests the audio image.
- 9 curriculum tests.
- 21 browser AI scenario groups, including the real board language-change handler, retries, uncertain receipts, account switching, narrow layouts and four/five-turn completion.
- 6 egress helper tests.
- 4 complete applicator tests covering secondary failure, primary failure, success and a competing deployment lock. A negative control reproduced the old unreadable rollback pointer.
- Required community content, content guard and self-hosting gates.
- `git diff --check`.

GitHub's `selfhost` and `browser` checks on the exact published head remain the merge/deploy gate; a local passing run does not replace them.

## Internal rollout and outstanding acceptance

The first deployment is limited to an explicit owner cohort and **summary only**:

```dotenv
LEXI_AI_STAGE=internal
LEXI_AI_FEATURES=summary
LEXI_AI_SPEECH_VALIDATED=0
LEXI_AI_MONTH_USD=1
LEXI_AI_DAY_USD=0.20
LEXI_AI_JOB_USD=0.10
```

The cohort identifier and existing key are kept only in the private server environment. Day boundaries are UTC, as used by the ledger. This document defines the reviewed configuration; the deployment checkpoint/PR records whether it has actually been activated.

A summary requires evidence captured when a **new lesson is completed**. An older aggregate result is not sufficient, and no artificial learner attempts are inserted to make an old result eligible. The action remains optional and does not alter scoring, progress or the next ordinary lesson.

Reading and voice dialogue stay unavailable to learners until the existing speech gate is satisfied. Outstanding work includes 40–60 consented real recordings from at least three speakers, the required control/correct-variant examples, actual iOS and Android capture, and independent Greek-language review. Pronunciation/acoustic assessment is a separate capability and is not inferred from a transcript. Issues #61 and #65 remain open.
