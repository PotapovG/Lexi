# A1 exam Pocket voice correction

The owner rejected the eight OpenAI Speech substitutions on 29 November 2026.
The correction restores the existing Myned Greek Pocket model and the approved
Athina, Eleni and Kostas prompts. No new speech provider, voice or runtime
dependency is introduced. The previous substitution was not voice approval.

## Scope and reproducibility

The replacement IDs are `a1-03-dialogue`, `a1-04-dialogue`, `a1-05-dialogue`,
`a1-05-profiles`, `a1-06-dialogue`, `a1-09-profiles`, `a1-17-profiles` and
`a1-18-profiles`. Authored scripts, speaker assignments, questions, keys,
paper versions and frozen listening hashes are unchanged.

The generator supports selecting exact IDs and rendering complete speaker
turns. The repaired `a1-04-dialogue` uses complete turns; the other seven use the
existing sentence boundaries, which preserved difficult words more reliably in
the comparison. Reproducible repair seeds remain in `content/exams/audio_variants.json`.
The small `audio_renderings.json` map supplies internal punctuation/syllable
boundaries for difficult phrases. Validation requires the exact original words,
case, accents and Greek question marks after joining intra-word hyphens. These
rendering hints are never used as learner-facing text or answer keys.
Unchanged segments are reused only within a matching engine fingerprint.
Use a fresh output directory for `--chunking turns`: the existing sentence
cache has a different fingerprint and must not be silently reused.

```sh
python3 scripts/generate_exam_audio.py \
  --papers content/exams/a1 --output "$LEXI_REPAIR_OUTPUT" \
  --model-dir "$LEXI_POCKET_MODEL" --threads 2 \
  --audio-ids a1-03-dialogue,a1-05-dialogue,a1-05-profiles,a1-06-dialogue,a1-09-profiles,a1-17-profiles,a1-18-profiles
python3 scripts/generate_exam_audio.py \
  --papers content/exams/a1 --output "$LEXI_TURN_REPAIR_OUTPUT" \
  --model-dir "$LEXI_POCKET_MODEL" --threads 2 --chunking turns \
  --audio-ids a1-04-dialogue
```

The model and prompt fingerprints are retained in the private rendering receipt.
Approved prompt SHA-256 values:

| Prompt | SHA-256 |
| --- | --- |
| Athina | `7af7bf09ac04934f1860c7e6d888d1e4b209eb1fc5bfd115600215da6c3404c8` |
| Eleni | `583c41ed2503f11427ab3a747f87395d442a9ca99fe328e635cd23d2fa85cf74` |
| Kostas | `fe1007c6ee95c320da293c7f232a21ed9ebd56f149c9c619b07714c274b1f018` |

## Preventing a repeat

The generator previously accepted a cached final WAV when its script and seed
map matched, without checking its speech engine. A previously substituted voice
could therefore survive a later Pocket generation run. Reuse now also requires
the Pocket engine, matching chunking method and exact rendering hints. Segment
hashes use the actual rendering input so a tuned phrase cannot reuse old PCM.

Packaging rejects foreign speech-engine receipts, including picture-clue
sources. Source scripts still require exact receipt hashes. Ordered picture
tracks remain offline compositions of the existing verified Pocket clips.

Public exam snapshots include the current media hash, and the player uses it in
the audio URL. A corrected recording cannot be hidden behind the old URL's
one-hour browser cache. An unfinished listening permit and the server play
counter survive a replacement; only the obsolete seek offset is discarded.
Stored papers and completed results are never rewritten.

## Verification boundaries

The final inventory has 140 Pocket source clips and 20 unchanged picture
compositions. All 20 papers are media-ready. Exactly eight MP3 files changed;
the other 152 MP3s, four PNGs and every frozen-paper listening hash match the
previous release byte-for-byte. The 60 active tracks total 2,859.280 seconds.
All eight replacement MP3s decode successfully; none of their source WAVs has
clipped samples (maximum sample peaks range from 0.740 to 0.912).

Candidate recordings are checked using local Whisper medium and large-v3-turbo
transcription without feeding the expected script as a recognition prompt.
Content discrepancies trigger Pocket repairs, with separate checks for signal
clipping, silence and duration. These checks do not certify naturalness or
native pronunciation. No human listening review is claimed.

The repair uses no OpenAI API calls. Generation and recognition run in isolated
temporary containers, with no network during inference. Model weights and WAVs
are external artifacts and are not committed to Git.

The release must verify that exactly these eight MP3 hashes changed, the other
152 MP3 files and four images remain byte-identical, and both frozen-paper hash
sets remain intact. It stages a new immutable media directory and changes only
`LEXI_EXAM_MEDIA_ROOT` before the normal reviewed two-slot code release. The old
media directory and protected environment backup remain available for rollback.

The regression checks cover foreign-engine cache/packaging rejection, public
media revisions without frozen-paper mutation, and browser cache refresh while
preserving listening permits, replay counters and same-recording resume offsets.
The three required content/self-host gates and the exam service, route, content,
media and reciprocal-dialogue suites are included.

Curriculum change counts are zero for every chapter and card type. Existing
independently authored exam scripts and all grammar/coverage limitations remain
unchanged. No commercial textbook material was accessed or reproduced.
