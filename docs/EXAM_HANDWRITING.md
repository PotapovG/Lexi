# Handwritten A1 exam compositions

## Learner flow

The existing A1 composition tasks support a phone camera or a photo from the
device. The learner writes on paper, previews a page, then explicitly requests
recognition. A private asynchronous OCR job returns a literal Greek transcript
for review. The learner corrects recognition mistakes only, keeps the mistakes
actually written on paper, and accepts the text. Another page can be appended
or can replace the composition after confirmation. Keyboard entry remains
available.

Recognition and grading are separate. Accepting a page saves its text without
grading it. Submitting the existing exam freezes both compositions and uses the
existing task-specific writing rubric. Pending or unreviewed OCR pages block
submission, including through direct HTTP requests. Empty or unreadable OCR
does not become a zero grade.

This is practice, not invigilated assessment. Review allows the learner to
correct the transcription and cannot prove that the final text is an unchanged
copy of the paper. No handwriting accuracy guarantee is claimed.

## Images and retention

The browser accepts JPEG, PNG and WebP; HEIC/HEIF can be used only when the
browser can decode them, otherwise the UI asks for a JPEG copy. A selected
image is limited to 20 MiB and 25 million pixels. Before upload it becomes a
JPEG with a longest side of at most 2,000 pixels. Selection and local preview
make no paid request.

The server independently permits only actual JPEG, PNG or WebP, at most 8 MiB,
4 million pixels and 2,000 pixels on either input side. Large camera originals
are reduced on the device before this boundary. It rejects animation,
invalid/truncated images, format/MIME mismatches and decompression bombs. It
applies EXIF orientation, removes metadata including location, and stores only
a normalized RGB JPEG with the same 2,000-pixel maximum. No arbitrary image
URL, path, PDF or SVG input is accepted.

Normalized files have randomized names and mode 0600 in the existing private
exam spool. They are deleted after processing, cancellation, privacy erasure
or expired work; orphan cleanup has a one-hour deadline. They have no public
download endpoint. Local previews use temporary blob URLs and are never
written into browser draft storage. Recognition text follows the existing
30-day exam retention. Global AI erase removes photo/text state as well as
ordinary exam state while retaining financial tombstones.

## Provider and cost

OCR uses the existing server-side OpenAI adapter, model, protected credential,
exam access rules and shared budget ledger. No new key, external OCR vendor or
browser credential is introduced. One page is one explicitly requested paid
job, in addition to the existing final composition assessment. The same
request ID and identical image replay without a second job or charge.
A changed body with a reused ID conflicts.

Requests contain only literal transcription instructions and the normalized
image, not the exam task, answer hints, account identifiers or reference
answers. Instructions require preserving spelling, grammar, accents, case,
punctuation and line breaks. An unclear short span is marked `[?]`; unclear
work is rejected instead of guessed. The uncertainty flag is not calibrated
confidence.

Responses use `store=false`, a strict schema, no tools, the existing standard
service tier and the 4,000-output-token ceiling. The conservative reservation
is currently 67,860 USD millionths per photo; actual recognized usage settles
through the existing ledger, while unknown paid usage remains reserved. The
reservation is a ceiling used for admission, not a quoted actual price.
There are at most 12 submitted photographs per exam attempt. Explicit retries
consume the same existing shared daily/monthly/job limits; transport replay
does not. No automatic provider retry occurs.

## Protocol and concurrency

`POST /api/exam/photo?runId=...&revision=...&taskId=...&requestId=...` accepts a
raw image body. The route checks origin, login, displayed owner, MIME/length,
exam permission, owned active task and a one-request preparation semaphore
before reading and decoding the body. Admission is checked again inside the
SQLite transaction that reserves the OCR job.

Owned snapshots expose `handwriting[taskId].pendingJobId` and an optional
`preview` with `jobId`, `transcript` and `uncertain`. OCR job summaries
contain the writing task ID, but never file paths or photo data.

Existing `POST /api/exam` adds:

- `accept_photo`: current revision, task ID, source job ID, reviewed text and
  an explicit boolean `append`. It validates the owned current successful
  preview and bounds the combined composition to 6,000 characters.
- `discard_photo`: current revision and task ID. It cancels pending recognition
  or discards a preview without deleting an already accepted composition.

An additive `exam_runs.handwriting` JSON column preserves old attempts.
Current snapshots, request receipts, worker leases, run/owner generations and
the shared financial transaction remain authoritative. Late provider results
cannot restore cancelled or erased material. OCR completion never overwrites
the essay draft; only explicit acceptance changes the composition.

## Optional installation

Core already has Pillow. The reviewed systemd drop-in
`ops/lexi-exam-photo.conf` raises each existing slot's MemoryMax to 384 MiB
before a normal rolling release. The previous 160 MiB ceiling left insufficient
headroom for even a normalized page beside the warm catalogue. The server
serializes photo preparation and rejects images above the UI-normalized
4-million-pixel bound before pixel decoding. Install the same drop-in as
`lexi-exam-photo.conf` under each existing Greek trainer unit's drop-in
directory, reload systemd, then use the normal two-slot release. No network,
credential, filesystem permission, task count or CPU limit changes.

Ordinary self-hosting and typed exams remain usable
without it; photo capability is unavailable if the optional decoder is absent.

The existing `compose.exam.yaml` enables Docker build argument
`WITH_EXAM_PHOTO=1`, installing pinned Pillow 13.0.0. Combine it with
`compose.ai.yaml` for the existing microphone decoder. No exam stage, cohort,
credential, budget or speech quality gate is changed.

## Validation

Offline tests cover image decoding/metadata, literal OCR schema and provider
transport; durable upload/review/append, ownership, replay, reservations,
cancellation/deletion and HTTP boundary behavior; and a mobile browser journey
with synthetic API results. Browser checks include actual blob preview loading
under the application's CSP and overflow at narrow widths.

Existing exam, AI privacy/accounting, self-hosting and content gates remain
required. Real handset camera permission UX and recognition quality on a
learner's actual handwriting require real-device/user samples; synthetic
fixtures must not be reported as optical handwriting accuracy validation.
