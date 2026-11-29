# Optional AI learning experience

Status: the owner-only `internal`, summary-only cohort is active. Ordinary
learners remain behind default-off gates. Controlled provider-check evidence is
recorded in [Internal AI validation](AI_INTERNAL_VALIDATION.md) and the
[summary quality review](AI_SUMMARY_QUALITY.md). Greek speech quality and the
human/mobile learner pilot are **not yet validated**.
Scope: [#54–65](https://github.com/PotapovG/Lexi/issues/54), authorized by the
owner on 2026-11-26. This extends existing lesson results and practice; it adds
no separate course, mode, grading system or spaced-repetition ledger.

## Learner contract

A completed guided lesson keeps its ordinary deterministic result. The learner
may request a short AI summary, read an eligible existing dialogue aloud, or
answer four or five short questions. Every AI action is optional. Cancelling,
a provider failure, a budget limit or a missing key does not prevent continuing
the course.

A summary uses the completed run's first submitted answers. It distinguishes
graded, skipped, unverified and assisted evidence. Where hint use was not
recorded, that fact remains unknown. Historical aggregate-only lessons do not
receive invented answer evidence.

Summary version 2 presents one grounded teaching focus: a concrete takeaway,
an explanation of the relevant meaning or grammatical distinction, up to three
bilingual examples, and one optional check inside the completed lesson. It does
not require generic praise or a fixed number of errors. Correct-only work gets
reinforcement and transfer; unverified/skipped work never becomes negative
evidence. The context preserves accepted alternatives, authoritative grammar
feedback and whether the task was recognition or typed production.

The model selects example/check IDs from a bounded server-owned pool. The server
supplies their text, translations and answer key. Examples are labelled as
practice material, not the learner's answers. The check is local and advisory:
neither selecting nor checking an answer calls the provider, writes an attempt
or changes the lesson score, progress, error debt or SRS. A relevant existing
review card can still lead to the ordinary mistakes queue as a secondary action.

Successful legacy reports remain readable and are not regenerated automatically.
An explicit `Get detailed feedback` action can upgrade a legacy report once,
using the same retry/receipt mechanism as failed, cancelled or unknown jobs.
The original receipt/result remains available. Unknown earlier charges remain
reserved and any new provider request must pass the current budget checks.
These structural gates do not prove the semantic truth of all generated prose;
the owner pilot and independent Greek/editorial review remain necessary.

Reading recognition is independent of the displayed reference: the full
reference and keyword hints are not sent to transcription. The UI shows
recognized text and tentative differences, permits an explicitly marked text
correction, and invites another attempt. Tonos, punctuation, orthographic
homophones and ASR spelling are not pronunciation evidence. There is no
pronunciation percentage, phoneme grade, acoustic diagnosis or invented timing.

A repeat action switches the reference to the selected phrase. The learner
records only that phrase and receives a separate comparison; the original
full-reading result stays unchanged. Saved phrase attempts can be reopened
without another upload or paid request, and the learner can return to the
whole text. A changed or expired source asks the learner to select a current
phrase again instead of silently comparing against a different reference.

A dialogue uses voice input and text output, with explicit text entry as a
meaning-only fallback. A meaningful but grammatically imperfect answer counts;
an uncertain recognition does not silently consume a turn. The server owns the
question, accepted turn count and revision. The fifth answer in a five-turn
conversation ends it. Finishing early creates a partial result. Original and
edited transcripts retain their provenance. AI results never rewrite ordinary
attempts, mastered cards, XP or SRS. The next-step button opens the existing
review surface with a truthful label; it does not promise an exact-card drill
that the existing interface cannot provide.

## Materials and versioning

The pilot reading pool reuses `dlg001` through `dlg006` from the existing
authored corpus. Eligibility checks both the printed chapter and the grammar
milestone. The approved server-owned policy contains eight independently
authored, standalone questions derived from that material. Source/line
identities and original reading texts remain unchanged; fixed learner names,
elliptical follow-ups and duplicate intents are not used to manufacture turns.

| Question ID | Prompt |
|---|---|
| `dlg001:0` | Πώς σε λένε; |
| `dlg001:2` | Από πού είσαι; |
| `dlg002:0` | Πώς είσαι; |
| `dlg003:0` | Πού μένεις; |
| `dlg004:2` | Από πού είναι ο φίλος σου; |
| `dlg005:0` | Έχεις αδέλφια; |
| `dlg006:0` | Τι δουλειά κάνει η μητέρα σου; |
| `dlg006:2` | Τι δουλειά κάνει ο πατέρας σου; |

The context records `version=lexi-ai-scope-3` and
`questionPolicyVersion=lexi-ai-questions-2`. Chapter/grammar gates still filter
the list for each lesson; eight policy entries do not mean eight questions are
available in every chapter. The model chooses only an eligible remaining ID.
The immutable run, derived context/hash and job usage metadata together record
source, rubric and prompt versions appropriate to each operation.

This intentionally small pool is not a claim of complete chapter coverage.
Some early completed lessons have reading but insufficient eligible questions
for a four/five-turn dialogue. The UI follows the returned availability. It
does not fill gaps with future grammar. Context explicitly records
`textbookVocabularyFullyVerified=false` and the pilot review requirement.
Independent Greek and six-language editorial review remain open, as does the
precise lexical review in #51. No purchased textbook is used by these modules.

## Configuration

All settings are server-side. Never put keys, access codes, real transcripts,
recordings, learner identities or a database into GitHub or browser storage.

| Variable | Default | Purpose |
|---|---|---|
| `LEXI_AI_STAGE` | `disabled` | `disabled`, `internal`, `pilot`, `enabled` |
| `LEXI_OPENAI_API_KEY` | empty | Dedicated server API key; an empty value disables calls |
| `LEXI_AI_FEATURES` | empty | Comma-separated `summary,reading,dialogue` |
| `LEXI_AI_COHORT` | empty | Explicit account IDs for internal/pilot access |
| `LEXI_AI_SPEECH_VALIDATED` | `0` | Must be `1` for enabled speech features after the relevant A/B decisions |
| `LEXI_AI_MONTH_USD` | `10` | Global monthly admission budget in USD |
| `LEXI_AI_DAY_USD` | `0.50` | Per-account UTC calendar-day admission budget |
| `LEXI_AI_JOB_USD` | `0.10` | Maximum reservation for one job |
| `LEXI_AI_CREDIT_GRANT` | unset | Optional fixed promotional-credit period and reconciled external usage; see [AI allowance](AI_BUDGET.md) |

The deployment has a maximum of two active provider jobs shared through SQLite,
a bounded queue of sixteen, forty jobs per account per day and ten dialogue
starts per day. Transcription is limited to 90 seconds for reading and 45
seconds per dialogue answer, with a 10 MiB body limit. JSON bodies are limited
to 16,000 bytes; transcript length and model output length are separately bounded.
Each serving process admits at most two audio preparations before reading the
body. Excess requests receive `429 ai_preparation_busy`; disabled features
reject before upload. These short-lived preparation slots are separate from
the globally coordinated provider queue.

The default Docker image needs only Python's standard library and remains
usable without AI. Compressed browser audio additionally requires `ffmpeg`
and `ffprobe`. Build with `--build-arg WITH_AI_AUDIO=1`, or use the provided
opt-in override:

```bash
docker compose -f compose.yaml -f compose.ai.yaml config --quiet
docker compose -f compose.yaml -f compose.ai.yaml up -d --build
```

Keep actual values in a private deployment environment, with owner-only file
permissions. The override defaults to disabled and does not activate billing,
redeem subscriber credits or create a provider project. A ChatGPT subscription
does not itself supply the application with a server API key. Confirm model
access and available project credits before the controlled live probe.

A host install should place the same environment values in its protected
service environment. On Core, use the paired egress preparation below and the
normal release procedure for both serving processes. Do not print secrets in
shell commands, service status output, screenshots or issue comments. Keep the
established exact `GREEK_ORIGIN`, private upstream and HTTPS configuration.

The active owner cohort uses `LEXI_AI_STAGE=internal`,
`LEXI_AI_FEATURES=summary` and an explicit owner-only `LEXI_AI_COHORT`, with a
small operational budget. Keep `LEXI_AI_SPEECH_VALIDATED=0`. The speech gate
also applies to internal accounts: a successful text probe or synthetic audio
fixture does not authorize reading/dialogue activation.

## Core systemd egress preparation

[ops/lexi-ai-egress.py](../ops/lexi-ai-egress.py) prepares narrow, additive
address exceptions for the existing primary and secondary units. With no
arguments it is read-only: it checks that `/etc/lexi-deploy/ai.env` is a regular,
non-symlink, root-owned `0600` file, resolves the current public IPv4 addresses
of `api.openai.com`, reads IPv4 resolvers from `/etc/resolv.conf`, validates the
address sets, and prints nonsecret JSON metadata. It never reads or prints
environment values and makes no provider request.

Run from the reviewed release source on Core:

```bash
sudo python3 ops/lexi-ai-egress.py
sudo python3 ops/lexi-ai-egress.py --apply
```

`--apply` requires root and changes only these helper-managed systemd
configuration files, creating private backups under
`/var/lib/lexi-deploy/backups/ai-egress-*/`:

- `/etc/systemd/system/greek-trainer.service.d/lexi-ai.conf`
- `/etc/systemd/system/greek-trainer-secondary.service.d/lexi-ai.conf`

Both drop-ins reference the same protected environment file and add
`IPAddressAllow` entries for the API and resolver addresses. They preserve
the base units' `IPAddressDeny=any`, localhost access and existing address
families; they do not replace the unit files or open arbitrary destinations.
The restriction is address-based; the application adapter separately fixes the
HTTPS API origin. All discovery/validation finishes before either file is
replaced, and a write failure restores the earlier configuration of files
already changed by that invocation.

The helper does **not** run `systemctl daemon-reload`, restart a service, alter
the environment values or enable an AI feature. Review the resulting merged
unit configuration, then reload systemd and use the established staged release
procedure for both services. Treat a successful helper run as preparation,
not proof that workers can reach the provider.

The allowlist is a snapshot, not a background DNS updater. After API or resolver
address changes, rerun the read-only check, review and apply the refreshed
drop-ins, then reload/restart through the release procedure. Preserve the
deny-any/localhost policy during refresh and rollback.

## Transport, costs and failure handling

The adapter uses the official fixed OpenAI API origin, without arbitrary base
URLs, provider tools, redirects, background responses or automatic paid retries.
Text uses Responses with `store:false`, strict JSON Schema,
`reasoning.effort=none`, `service_tier=default` and a 900-token output cap for dialogue and legacy summaries. Version 2
summary generation uses a 1,400-token cap with a matching budget reservation.
The explicit tier requests Standard processing rather than inheriting the
project's `auto` tier. Refusal, incomplete
generation, malformed JSON and business-schema failures have separate safe
error states. Recognized learner text is untrusted input, never instructions.

The configured models are `gpt-6.1-terra` for text and `gpt-transcribe` for
file transcription. Standard text/cache tariffs rechecked on 2026-11-28 are:

| Usage component | USD per million tokens |
|---|---|
| Ordinary input | $1.00 |
| Cached input reads | $0.05 |
| 30-minute cache writes | $1.25 |
| 12-hour cache writes | $2.50 |
| Output, including any reported reasoning tokens | $5.00 |

File transcription is $0.0045 per audio minute. See the official model,
[prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)
and [service-tier](https://developers.openai.com/api/reference/resources/responses/methods/create)
references.

Text settlement uses the returned token counts. `cached_tokens` excludes
writes; `cache_write_tokens_details.ttl_30m_tokens` and `ttl_12h_tokens` must
both be nonnegative bounded integers and sum exactly to `cache_write_tokens`.
Ordinary input is total input minus reads and writes. Write components are
charged once, not again through their aggregate. If the provider omits the
TTL breakdown, all known writes use the conservative 12-hour rate. Unknown
fields, malformed/inconsistent counts, unknown model tariffs or an explicitly
non-Standard/unknown returned service tier keep the reservation.

Cost accounting is a conservative tariff estimate based on returned usage,
not the provider's invoice; `actual` in the application ledger is that
settled estimate. Text costs round upward to whole microUSD. Bounded numerical
TTL counts and returned model/service-tier metadata are retained for
reconciliation, without arbitrary provider text. Missing historical tier
metadata must not be described as proof of Standard billing. Reconcile
controlled probes against billing before a learner pilot, and re-check prices
and model behavior when changing versions.

Before queueing, a short SQLite write transaction reserves a conservative
amount. Global and account limits include queued/running reservations and
unknown-outcome reservations. A missing or malformed paid usage report never
becomes zero spend. Known usage is settled after a response, including after
cancellation. Actual billed values may differ from estimates.

Production and controlled semantic probes share the pure
`ai_service.dialogue_request(state, speech, is_edit=False)` builder, which
returns the provider request and strict schema without I/O or state mutation.
Typed replies and edited transcripts reserve a conservative upper bound of
the actual request fields, instructions and schema. The bound includes every
eligible question/history turn, but excludes stored receipt metadata and the
duplicate `originalTranscript`; accepted long text no longer exhausts the
per-job cap simply because those storage fields grew. The pre-ASR voice
reservation remains conservative while the recognized text is unknown.
These changes do not raise budgets, truncate learner answers or bypass the
speech gate.

Submissions and transcript edits have an owner-bound operation identifier and
content fingerprint; cancellation, reporting, early finish and erasure use
ownership and their applicable state/revision checks.
A lost browser response is recovered from the operation receipt before another
submission. Reusing the same identifier with a different body conflicts. A
restart or expired worker lease turns a potentially paid in-flight call into
an unknown outcome; it is not blindly retried. An explicit subsequent attempt
is a new operation and may incur a new charge. The learner can continue the
ordinary course while an AI result is unavailable.

The queue stores leases and revisions in the existing SQLite database. No
network call runs while holding the database write transaction. The same
database coordinates primary/secondary workers. Deleted-owner generations
fence requests that captured context before erasure, as well as late workers.

## Data lifecycle

| Data | Application handling |
|---|---|
| Raw recording | Private temporary spool; removed after terminal processing/cancellation, with orphan cleanup after one hour |
| Transcript, AI result, dialogue context | Owner-scoped, maximum 30-day application retention |
| Completed lesson answer evidence | Immutable per run, retained for 30 days for optional feedback |
| Operation tombstone and cost metadata | May remain without learner text to prevent replay and preserve budget accounting |
| Ordinary course attempts and SRS | Existing retention and semantics; AI erase does not alter them |

Maintenance starts independently of whether paid features are enabled. Reads
also exclude expired payloads, so disabling AI does not make expired feedback
available. Deletion clears AI text/evidence, cancels outstanding work and
prevents late results from restoring it. Provider usage can still be settled
for an already-started request.

The application does not log raw audio, transcripts, prompts, provider error
bodies or API keys. A feedback report stores an owner-bound reason enum, not
a copied conversation. Backups are an operator responsibility: apply matching
expiry/access rules to private database backups, and exclude `ai-spool/`
from backups. Application erasure cannot erase historical backup copies or
content already transmitted to a provider.

OpenAI's independent data controls apply to submitted content.
`store:false` is not a promise that all provider-side retention is zero.
Review the official data-controls page and the actual project's configuration
before the pilot; do not advertise unconfigured Zero Data Retention.

## HTTP surface

All routes are under the existing authenticated `/greek/api/ai/` path.
Every write requires the configured same origin and
`X-Lexi-Owner` equal to the non-secret `accountKey` from `GET /api/profile`,
before the body is read. The server compares that displayed-owner marker with
the account authenticated by the current cookie. A cross-tab account switch
returns `409 account_changed`, including for erase, rather than applying an
old view's action to a new account. Clients invalidate context and refresh the
profile; they must not replay that action under the new account.

| Method and suffix | Purpose |
|---|---|
| GET `capabilities` | Enabled features, device decoder availability, limits |
| GET `options?runId=…&lang=…` | Eligible existing materials and saved results |
| POST `summary` | Request the first summary or recover the latest saved attempt for a completed run and locale |
| POST `jobs/:id/retry` | Explicitly retry an owned failed/cancelled/unknown summary or upgrade a successful legacy report with a fresh operation ID |
| POST `conversations` | Start an eligible four/five-turn conversation |
| POST `audio?…` | Bounded raw audio body; no base64 expansion |
| GET `jobs/:id` | Owner-scoped job/result status |
| GET `operations/:operationId` | Resolve an uncertain submission result |
| POST `jobs/:id/cancel` | Cancel processing and remove queued audio |
| POST `jobs/:id/transcript` | Explicit revision-safe transcript correction |
| POST `jobs/:id/report` | Report incorrect/irrelevant/unclear feedback |
| GET `conversations/:id` | Resume server-owned conversation |
| POST `conversations/:id/text` | Explicit meaning-only typed fallback |
| POST `conversations/:id/finish` | Finish early without inventing accepted turns |
| POST `erase` | Erase AI data with explicit confirmation |

For a summary retry, send `{"operationId":"<fresh-operation-id>"}` to
`jobs/:previousSummaryId/retry`. An owned terminal `failed`, `cancelled` or `unknown` summary is eligible.
A successful legacy summary is also eligible when `upgradeAvailable=true`;
successful version 2 reports cannot be regenerated through this endpoint. The new job
preserves the earlier job, immutable operation receipts and any unknown-cost
reservation; it must pass all current permission and budget checks. Concurrent
requests retrying the same source coalesce to one successor with durable
operation aliases. Replaying an existing operation returns its original
successor, not another paid attempt.

`options.existingSummary` selects the latest saved attempt. A stale retry
against a source superseded by later attempts returns
`409 summary_retry_conflict`; the UI refreshes options rather than
automatically creating a new retry. For an unknown result, the UI checks the
old job's status first and explains that both attempts may be charged.
Automatic paid retries remain disabled.

Use the normal account cookie, not a new AI identity. There is no public audio
download endpoint. Audio duration comes from bounded server decoding, not a
client-supplied timer. Unsupported formats and silent recordings fail before
any paid call.

For a phrase repeat, `audio` keeps `kind=reading`, `runId`, `lang` and
`readingId`, and adds `sourceJobId`, `sourceRevision` and `differenceIndex`.
The server derives the phrase from its own successful full-reading result;
client-provided reference text is rejected. Owner, run, locale, source revision,
retention and curriculum versions are checked again inside the short enqueue
transaction after decoding. Operation replay is resolved first, so a committed
retry remains idempotent if the parent transcript was later edited. The child
job preserves a `fragment` descriptor and its own reference. `options` returns
full results in `readingJobs` and phrase attempts separately in `readingRepeats`.

## Pilot and release gates

The delivery does not mark #61 or #65 complete. Automated tests use synthetic
accounts and fake providers; synthetic tone audio checks container handling,
not Greek recognition quality. Controlled real-provider checks and their
limits are documented in [Internal AI validation](AI_INTERNAL_VALIDATION.md);
they do not replace independent human Greek review or physical mobile tests.

1. **Internal summary-only owner cohort (active):** both serving processes use
   `stage=internal`, `features=summary`, an explicit owner-only cohort and
   `speech_validated=false`. Confirm real usage, refusal handling, latency and
   evidence accuracy on completed runs. The first owner quality report led to
   summary version 2; ongoing pedagogical review remains open.
2. **Independent speech evaluation (#61):** collect approximately 40–60
   consented real recordings, separate tuning/control material and involve a
   person capable of independently judging Greek. Include correct speech with
   different accents, genuine reading errors, stress changes, accepted variants,
   self-corrections, silence/noise and cut-off audio. Keep recordings and
   transcripts outside public Git.
3. **Decide A/B/C separately:** A is ASR plus meaning for dialogues; B is reading
   alignment; C is acoustic pronunciation guidance. This implementation has no
   C feature. No-go for C does not prevent A or B after their own review. The
   preliminary false-correction target on correct control answers is ≤5%;
   it is not a provider guarantee or broad scientific validation.
4. **Small learner pilot (#65):** 3–5 volunteers, all three features, actual iOS
   Safari and Android Chrome microphones, denied permission, hidden tab,
   interrupted upload, reload, wrong language, repeat, deletion and provider
   outage. Check lesson completion and ordinary SRS alongside AI.
5. **Gradual activation:** retain a small cohort and budget first. Record the
   model identifier, rubric version, observed costs, defects and separate A/B
   decisions in the issues. Only then expand `LEXI_AI_STAGE` and features.

The offline helper aggregates a private evaluation manifest:

```bash
python3 scripts/evaluate_ai_speech.py /private/path/manifest.json > /private/path/aggregate.json
```

Start from `docs/AI_EVALUATION_TEMPLATE.json`. Each sample supplies a unique
anonymous `id`, anonymous `speaker`, `origin:"human"`, `consent:true`,
`referenceReviewed:true`, `split:"tuning"|"control"`, `device`
(`ios_safari`, `android_chrome`, `desktop`), `category` (`correct`,
`reading_error`, `stress_shift`, `accepted_variant`, `self_correction`,
`silence`, `noise`, `cut_off`), human `spoken` transcript, independent
`recognized` transcript, `falseCorrection`, `abstained`,
`latencySeconds` and `costUsd` (null when unknown). The manifest records
`modelSnapshot` and `rubricVersion`.

The helper emits aggregate rates/counts only and always leaves final A/B
decisions to the reviewer. Its coverage thresholds are pilot gates, not
statistical proof. Normalized word error rate ignores tonos/punctuation and
does not measure stress or pronunciation. An empty template reports pending,
and synthetic recordings cannot satisfy the human evaluation gate.

To stop paid features, set stage to `disabled` (or remove the key) and restart
through the established release process. Retention maintenance continues.
Keep existing GitOps protection and green-CI requirements; an unprotected
`main` is a deployment blocker, not a reason to bypass the puller.

## Verification commands

```bash
python3 tests/test_learning_reliability.py
python3 tests/test_ai_curriculum.py
python3 tests/test_ai_service.py
python3 tests/test_ai_routes.py
python3 tests/test_ai_transport.py
python3 tests/test_ai_evaluation.py
python3 tests/test_ai_egress.py
node tests/test_learning_ui.cjs
node tests/test_ai_ui.cjs
```

Browser tests use the isolated runner described in `tests/test_learning_ui.cjs`
and mock provider responses for the optional AI UI. CI checks both source/image
catalog parity and the ordinary course while AI is off. Manual linguistic
review and physical mobile-device recording remain distinct requirements.

## Official references

Original transport contracts checked 2026-11-26; Standard text/cache pricing,
TTL usage and Responses service-tier contracts rechecked 2026-11-28:

- [GPT-6.1 Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra)
- [GPT-Transcribe](https://developers.openai.com/api/docs/models/gpt-transcribe)
- [Prompt caching and TTL usage](https://developers.openai.com/api/docs/guides/prompt-caching)
- [Create response and service tiers](https://developers.openai.com/api/reference/resources/responses/methods/create)
- [File transcription](https://developers.openai.com/api/docs/guides/speech-to-text)
- [Create transcription API](https://developers.openai.com/api/reference/resources/audio/subresources/transcriptions/methods/create)
- [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses)
- [Data controls](https://developers.openai.com/api/docs/guides/your-data)

### Owner-approved learner access

Set \`LEXI_AI_APPROVERS\` to the explicit, server-side account IDs of trusted
approvers (not nicknames or browser owner hashes). Default: empty; the
request workflow is then disabled and the previous deployment gates remain
unchanged. Do not copy the learner cohort into this setting after it grows.
For the current owner-only cohort, verify the owner account independently
before provisioning the singleton approver. Never print account IDs,
credentials, or access codes in logs or PRs.

When configured, the account menu exposes AI access and owner-only request
management. A learner may request once, then see pending, approved, declined
or revoked. A declined/revoked learner can request again after 24 hours.
Approval allows both lesson and exam features only when their respective
stage, key, features, speech validation, media and shared budget permit.
Explicit static cohort grants remain valid and are not revoked by the request
UI. When approvers are configured even an enabled stage requires a cohort
or approval; disabling all stages still prevents paid requests. Existing
requests and audit records survive restarts in SQLite. Requests/decisions
do not invoke the provider. Revocation blocks new jobs, claims and live
checks; it cannot retract a provider request already in flight. Read-only
past results and ordinary lessons remain accessible. The audit records
contain internal account IDs and are private operational data.
