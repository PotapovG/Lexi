# Fair scoring for parent vocabulary — 2026-12-08

## Report and behavior

A learner answered the contextless Russian prompt **папа** with **ο πατέρας** and received a wrong-answer receipt because the card's canonical answer was **ο μπαμπάς**. Both words identify a father; the latter is familiar speech. The question did not explicitly require that register, yet placed a defensible translation among wrong alternatives. Its generic explanation did not teach the distinction.

This change accepts the reviewed parent counterpart for these exact contextless word cards and excludes that counterpart from new wrong-answer choices. After a correct submission, feedback preserves the learner's selected answer and explains neutral/familiar usage. An explicit register/context exercise still requires its own answer. This is a bounded pedagogical decision, not a general claim that synonyms are interchangeable in every sentence.

## Coverage and counts

| Printed chapter | Existing kind | Existing canonical targets | New cards |
| --- | --- | --- | --- |
| 3 | word | w083 ο πατέρας; w084 η μητέρα; w085 ο μπαμπάς; w086 η μαμά | 0 |
| All other chapters | All kinds | Unchanged | 0 |

The allowlist also recognizes each target's existing `book_` vocabulary identity and `personal_book_` learned copy: four targets, twelve explicit identities, no new catalogue records. The baseline counts remain 1,887 main-book records, 1,700 vocabulary records, 615 supplemental grammar records and 2,773 practice records. Existing IDs and canonical Greek/translations are unchanged.

Both translation directions use the narrow aliases in **ru, en, zh, es, pt**. Similar parent words are excluded as distractors in all six supported locales. Integration covers existing Lessons and Weak Points, lexicon questions, vocabulary study, Flashcards, and source-restored listening **meaning** questions. Listening dictation, accent placement, grammar gaps and contextual sentences do not acquire parent-word aliases.

Examples:

- `папа` → `ο πατέρας`: accepted, with the familiar `ο μπαμπάς` explained after scoring.
- `мама` → `η μητέρα`: accepted, with the familiar `η μαμά` explained after scoring.
- `ο πατέρας` → `dad`: accepted for the reviewed contextless English card.
- A father answer to a mother prompt, a wrong article, inflection, plural or tonos remains wrong.

## Boundaries and compatibility

Eligibility requires an explicit reviewed identity, word kind, exact Greek and canonical Russian/English snapshot, and exact active translation. Context/register/sense metadata rejects eligibility. No fuzzy matching, global synonym service, paid provider or new dependency is introduced. Existing reviewed marital-status overlaps and spelling-variant rules are retained.

Arabic needs separate editorial treatment: the existing familiar-parent glosses **أبي / أمي** are possessive (my father/my mother), whereas **الأب / الأم** are not. This patch does not change canonical translations or automatically accept those pairs as equivalent. Arabic receives the conservative distractor exclusion only; no new parent grading aliases or register notes are emitted there. Six-locale explanatory strings are present, with Arabic reserved pending a properly reviewed source translation correction.

A pending saved question can still contain both old alternatives; either reviewed answer now grades correctly. Frozen-choice validation remains authoritative. Retries/reloads return the saved receipt without another attempt or wrong-answer debt. **Already finalized historical receipts and SRS are not regraded or rewritten**, including a wrong answer submitted before this release.

The UI labels an accepted alternative as the learner's answer instead of presenting it as a correction. Register notes appear only after submission, not as clues in the question. Existing Flashcards also display this feedback. Board and Flashcards asset versions are advanced for cache refresh.

## Evidence and authorship

The [Centre for the Greek Language, Grammar and Vocabulary](https://www.greek-language.gr/digitalResources/modern_greek/tools/lexica/glossology_edu/iframe.html?heading=2&id=202) explicitly contrasts πατέρας/μπαμπάς as a stylistic lexical choice while distinguishing mandatory grammatical forms. The [Triantafyllides dictionary, μπαμπάς](https://www.greek-language.gr/greekLang/modern_greek/tools/lexica/triantafyllides/search.html?lq=%CE%BC%CF%80%CE%B1%CE%BC%CF%80%CE%AC%CF%82) marks the familiar father sense. The [same dictionary, μαμά](https://www.greek-language.gr/greekLang/modern_greek/tools/lexica/triantafyllides/search.html?dq=&lq=%CE%BC%CE%B1%CE%BC%CE%AC+) supports the familiar mother sense. The [official school dictionary, μητέρα](https://ebooks.edu.gr/ebooks/v/html/8547/2332/Ermineutiko-Lexiko-Neas-Ellinikis_A-B-G-Gymnasiou_html-apli/index_12.html) provides a further mother-sense cross-check.

The short register explanations and their translations were independently written for this change and checked against the narrow source meanings and current catalogue; they are not copied or minimally paraphrased from a commercial textbook. No purchased/private textbook, publisher exercise, image or answer key was accessed or included. The submitted original explanations may be handled under the repository's applicable content terms when specified; the software MIT license is not asserted to license the teaching corpus. Automated and AI-assisted review is not an independent native-speaker or copyright certification. Native-language review remains desirable, particularly before broadening translation aliases. No new grammar, tense or learning mode is introduced.

## Validation

All checks below used disposable state, no learner database and no paid AI calls:

- `tests/test_community_content.py`, `tests/test_content_guard.py`, `tests/test_selfhost.py` passed.
- `tests/test_parent_equivalents.py`: six tests passed, including four targets × five grading locales × both directions, all-six-locale distractors, personalized copies, strict grammatical/context guards, old saved Lessons/Weak Points and lexicon questions, Flashcards, listening-meaning source restoration, and idempotent receipts.
- `qa_lexical_overlap.py`, `tests/test_contextual_distractors.py`, `tests/test_learning_audit.py`, `tests/test_learning_reliability.py`, `qa_board_chapter_audit.py` passed.
- Real-browser `tests/test_parent_equivalents_ui.cjs` passed: six saved-question cases across all five enabled locales, both parent families and directions, canonical/selected feedback, reload persistence, mobile widths 320/390 and desktop1280. Real-browser `tests/test_weak_practice.cjs` and `tests/test_culture_beta.cjs` also passed.
- The Culture browser test now explicitly waits for its independently loaded dictionary count before checking500; the existing assertion and product behavior are unchanged. This removes the previously observed asynchronous test race.
- The optional legacy `qa_greek_variants.py` completed its spelling/grading checks but not its final aggregate assertion: it expects the obsolete1,795-book count and717 recordings, while this baseline has1,887 records and the disposable harness deliberately has no optional recorded audio. The script is unchanged; the full legacy/audio audit is not reported as passed. Real recording playback was not re-audited for this non-audio change.

After rebasing onto the concurrently merged scenario-feedback change (`9a7ade0`), both `tests/test_parent_equivalents.py` and `tests/test_scenario_feedback.py` passed together. Both sets of regression suites and the upstream style cache update are retained.

The new Python and browser regressions are included in GitHub CI. Browser CI uses a separate synthetic SQLite database and pepper for each navigation suite. A real mobile screenshot from the passing fixture is below; it contains no learner data.

![Accepted father variant with register explanation](images/parent-equivalence-feedback-mobile.png)
