# Lexi UI policy — guided learning experience (updated 2026-11-29)

## Default experience: guided lessons

- The default home is an eight-lesson list for each studied textbook chapter.
- Each lesson is a persistent sequence drawn from existing eligible material. Targets are usually 10–14 graded responses, but a short lesson is valid when the chapter lacks suitable material. Show the actual response count and distinguish it from logical cards (a dialogue can have several responses). Time is an estimate. Never fill a lesson with future grammar or meaningless duplicates to meet a number. The next lesson remains server-locked and its title/content is not disclosed until the previous lesson completes.
- Eight completed lessons close a chapter round; the student sees answers, errors, accuracy, active minutes and wall-clock elapsed time, plus their learning backlog. A completed-round acknowledgment unlocks the next round.
- **First submitted answer is final** for each lesson question, correct or incorrect. In the guided course, vocabulary and choice-card practice, choosing an option is an editable draft; the explicit Check action submits it. Existing typed/order tasks use the same boundary. After submission, show explanation/correct form and lock the answer until Next (or Finish lesson). Retyping/choosing a revealed answer must never upgrade the grade. Classic retains its established submission semantics.
- Keep feedback visible until the learner continues. A lost response enters recovery, preserving the exact operation and input; do not silently submit a new answer or restart the lesson. Distinguish pending, unknown outcome, revision conflict, unverified, paused and completed states.
- Home prioritizes the current lesson and a single Continue/Start action. The lesson screen reduces navigation; the completion screen reports that lesson's scope and the next available step. The chapter picker is visible above Start/Continue and supports single, range and arbitrary selection. Excluded unfinished lessons are parked without discarding answers.
- Weaknesses from incorrect answers are recorded in account-owned storage and up to two are recalled in future lessons. A wrong answer still advances the lesson but never counts as correct; mastery is demonstrated only at a future scheduled review. Unverified free-text wording moves ahead without a false error penalty.
- Server verifies answers and account ownership, protects revisions against replay and preserves lesson checkpoints across devices and sessions.
- Optional start-at-selected-chapter skips earlier lessons without falsely granting mastery.
- V1 single-question board progress is archived verbatim on migration; it does not become credit for multi-question lessons. Legacy answer history stays intact.

## Weak Points and legacy compatibility (#106)

- Primary navigation is Lessons, Flashcards, Weak Points, Exams. Vocabulary,
  Statistics and Leaderboard remain auxiliary; Account contains settings.
- Weak Points replaces separate Classic and Greek Life entry points. Choose a
  skill first, then the shared explicit chapter selector. History is optional.
  New words prioritize unseen vocabulary (including prior Flashcards/atlas
  evidence); other skills prioritize saved errors within the selected scope.
- Existing catalogue/scoring/feedback/keyboard/Pocket audio infrastructure is
  shared. Connected A1 reading texts retain their declared chapters 1–10 scope;
  a partial scope shows an explicit empty state. Listening never falls back to
  a reading exercise. No new Greek content is introduced by this migration.
- Each skill/chapter context has a finite cycle, saved active run and results.
  Changing context parks its run and unread feedback. Exhaustion requires an
  explicit new cycle; mistakes can be repeated deliberately. Practice results
  never complete a guided lesson or an exam.
- Speech appears only with existing reading/dialogue AI permissions, reuses a
  completed owned run and its chapter scope, and retains all paid-operation
  gates. There is no pronunciation assessment.
- Legacy `practice`/`classic` links route to Weak Points; `life`, `route` and
  `periptero` route to writing, `likes` to grammar. Existing pre-migration timed
  sessions retain their internal renderer, recovery and endpoints. Historic
  Classic, Life, SRS and Flashcards records are preserved. No deprecated
  trainer remains in the menu.
- Cyprus Culture remains available from the Exams catalogue, with a return
  link. Its questions, progress and independent exam namespace are preserved.
- Keep API, saved-session, mobile and keyboard regressions in the release gate.

## Other modes / data

- The owner-authorized Weak Points replacement and four primary destinations follow #106; do not add another independent trainer.
- Preserve light/dark themes, visible focus, reduced motion, 320px layouts and the six real interface locales. Greek content is explicitly Greek/LTR inside Arabic RTL; a saved lesson's source/translation language is identified when it differs from the interface.
- Loading, signed-out and temporary network/server failure are different states. Authentication owns focus while required; a failed profile fetch is not proof of logout.
- Display Board backlog, Classic mistakes, SRS, vocabulary and Life with explicit scopes. Do not add unlike counts into a fictional global mastery score.
- Greek playback uses verified pre-generated Pocket WAV only; no browser TTS. The narrowly authorized optional AI completion panel (#54–65, 2026-11-26) may record learner audio for reading/dialogue practice. It defaults off, requires explicit sending, stops microphone/playback on exit, and cannot affect first-attempt grades or ordinary SRS. ASR text is not a pronunciation assessment. See docs/AI.md.
- Chapters are 1–20 per the printed textbook; A1 supplemental vocabulary is editorial enrichment, not a precise publisher quotation.
