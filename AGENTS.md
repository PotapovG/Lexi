# Lexi — agent instructions

These are **instructions to AI coding assistants and human contributors**, not an invitation to deploy autonomously.

## Work boundaries
- One branch/PR per coherent batch. Never push directly to `main`, rewrite history or access production. A coding assistant may merge only when the repository owner explicitly delegates that authority; the owner delegated merging of passing Lexi PRs on 2026-11-10. Respect required checks and branch protection.
- **Owner's permanent rule (2026-11-10): NO NEW LEARNER MODES.** Expand only existing exercise kinds, vocabulary, grammatical explanations, dialogue cards and exercises inside current UI modes. Never create an extra mode/tab/course/parallel trainer; reuse existing SRS, weak review, lesson filtering and progress.
- **Owner-approved narrow exception (2026-11-14, [CULT epic #33](https://github.com/PotapovG/Lexi/issues/33)):** build exactly one learner-facing **Cyprus Culture** section with internal study/vocabulary/mistake/mock-exam views. Use separate namespace for citizenship-exam questions and progress, while reusing existing auth/UI/SRS infrastructure. This exception does **not** authorize any other new modes or changes to A1/A2 learning stages. Scope and acceptance are tracked in #34–#42; no production deployment is authorized by this exception.
- For course expansion, edit **only** `content/community/*.json` unless the maintainer specifically requests backend changes.
- Existing dialogue exercises may be extended with independently authored material in `content/conversations/*.json` through the current dialogue-kind loader. That does NOT authorize adding a new learner mode or changing historic IDs.
- Read `CONTRIBUTING.md`, `docs/CONTENT_AUTHORING.md` and `CONTENT_RIGHTS.md` first.
- Never read, upload or reproduce a purchased Patakis PDF or its exercises, dialogues, translated passages, images, answer keys or screenshots. Follow only the independently described chapter learning goals.
- Do not include student records, names, access codes, database/pepper, secrets, model weights or generated WAVs.
- Original Greek text and independent translations only. Do not assert that MIT grants rights to lesson content. Contributor affirms rights in every PR.
- Keep Greek tonos, final ν, natural modern Greek, and register (formal/informal) correct; account for accepted spelling variants.
- Supported locales are `ru en zh ar es pt`. Never substitute English text as the translation for another locale. Require reviewed translations rather than guesses.
- Never introduce future grammar early. Printed chapters 1–4 cover introductions, addresses, family/jobs and languages; printed chapter 5 reviews chapters 1–4. **No** future tense, aorist, subjunctive `να` or plural-noun drills in these chapters.
- New cards get `cmNN_NNNN` IDs. IDs and answer text of existing cards must not be changed. A phrase with just a different proper name is not enough new pedagogical value.
- **Owner-approved narrow AI exception (2026-11-26, [AI epic #54](https://github.com/PotapovG/Lexi/issues/54)):** implement optional lesson summaries, reading aloud and 4–5-turn voice-answer/text-response practice inside the existing lesson completion experience. This authorizes microphone capture and a server-side optional paid API adapter for that scope only. Default AI is disabled; ordinary lessons, progress and Pocket playback need neither an API key nor a paid service. Activation requires configured credentials, budgets and the documented quality/cohort gates. Do not claim pronunciation assessment from an ASR transcript, or change first-attempt grading/SRS using AI advice.
- The owner also authorized the audit/design backlog #66–88 on 2026-11-26. Preserve existing modes, learning material IDs, answer history and scoped progress.
- Do not add device TTS, ads, compulsory paid services or other production dependencies. The AI exception does not authorize unrelated integrations or bypass of deployment guards.
- **Owner's audio correction (2026-11-29):** exam listening must use the existing Myned AI Greek Pocket TTS model and approved voice prompts. Do not substitute OpenAI Speech or another engine/voice to obtain a better ASR match. Preserve authored scripts and validate content and audio quality separately; any voice/engine exception requires an explicit new owner instruction.

- **Owner-approved A1 exam exception (2026-11-29):** the owner explicitly requested twenty independently authored practice papers covering printed chapters 1–10, with three listening tasks, two reading tasks, two 100+ word essays and microphone-answer/text-response dialogue, plus a live trial link. This authorizes a single A1 exam section, its isolated attempt/AI/media infrastructure and the normal reviewed deployment. Reuse existing authentication and server-side credentials; retain the separate owner cohort and bounded accounting. Require at least 60% in each of three practice blocks (understanding, writing, dialogue). It is not an official exam or pronunciation assessment. Existing lesson IDs, grades and SRS stay authoritative; the exception does not authorize other new modes.

- **Owner-approved statistics AI replacement (2026-11-29, #116):** remove AI from ordinary lesson/practice completion. Put optional longitudinal feedback inside the existing Statistics view after ten completed recent lessons, with evidence-qualified priorities, source-backed explanations and a plan in existing Weak Points. Keep immediate authoritative feedback, current speech access, isolated exams/Culture, AI credentials/caps and historical grades/SRS. Refresh explicitly after new work; no paid calls on view load. This authorizes the necessary backend/UI changes and normal reviewed release, not another learner mode.

## Validate before PR
```bash
python3 tests/test_community_content.py
python3 tests/test_content_guard.py
python3 tests/test_selfhost.py
```
The PR must include per-chapter/card-type counts, coverage goals, grammar limitations, content originality affirmation, and anything not reviewed. Tests are structural checks, **not linguistic or copyright certification**.

- **Owner-approved replacement (2026-11-29, #106):** Weak Points replaces legacy Classic/Greek Life training entry points. The primary menu is Lessons, Flashcards, Weak Points and Exams; Culture remains under Exams. Reuse the existing catalogue, scoring, audio, receipts, chapter scope and progress. Preserve old results and saved-session compatibility. This authorizes the specified backend/UI changes and the normal reviewed two-slot release, without adding another independent trainer or changing AI gates.

- **Owner-approved Culture beta update (2026-11-29, later instruction):** Cyprus Culture is a separate learning direction, outside the four Greek-language tabs above. The owner requested source fact-checking of the prepared batch and beta publication through the normal reviewed release. Batch 01 may use explicit `source_checked_beta` review metadata and a visible beta notice; never fabricate independent human/native-language review. Record evidence and remaining limits in `docs/CULTURE_BATCH01_REVIEW.md`. This does not authorize other modes or claim completion of the full Culture bank/release gates.

- **Owner-approved full Culture beta (2026-11-29, subsequent clarification):** The owner explicitly requested the full **320 questions and 500 vocabulary entries**, completion of the existing Culture study/vocabulary/mistake/mock-exam experience and production publication through the normal reviewed release. Reuse the existing vocabulary, attempt/receipt and SRS engines with isolated `cyq_`/`cyv_` progress; keep Culture outside Greek-language training. Document source checks, linguistic limits and remaining independent human review in `docs/CULTURE_RELEASE_REVIEW.md`; preserve the visible beta disclosure. This expands the prior batch authorization, not the number of learner modes or the AI cohort gates.
