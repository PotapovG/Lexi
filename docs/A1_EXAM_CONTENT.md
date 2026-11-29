# A1 practice exam content

## Scope and provenance

These twenty original practice papers implement the owner's 29 November 2026 request for the Alpha-N/A1 preparation format. They follow the independently described learning goals of **printed chapters 1–10** in `textbook_alignment.py:PRINTED_UNITS`; they do not reproduce a publisher's exam or claim official certification.

All new Greek passages, conversations, prompts, facts, explanations and answer keys were independently authored for Lexi. No commercial PDF, screenshot, publisher exercise, dialogue or answer sheet was read or included during this work. The existing first five partial papers were retained and editorially corrected; fifteen new papers and a second writing task in every paper complete the set. These exam assets do not alter existing course IDs, answer histories, lesson grades or SRS.

### Curriculum coverage

| Printed chapter | Independently described objective | How the papers practise it |
| --- | --- | --- |
| 1 | Greetings, introductions, είμαι, basic numbers | Named speakers, profiles and personal introductions |
| 2 | Residence, address, telephone, μένω/έχω/κάνω, numbers | Where people live, contact, simple practical exchanges |
| 3 | Family, jobs and personal relationships | Family routines, work profiles and role descriptions |
| 4 | Languages, nationalities, μιλάω/ξέρω | Language-class friends and everyday communication |
| 5 | Review of 1–4 | Integrated introductions and facts |
| 6 | Transport, clock time, prepositions, πάω | Routes, meeting points and travel to school/work |
| 7 | Daily routines, weather, days and months | Weekday/weekend schedules, weather and daily activities |
| 8 | Daily purchases, articles and plurals | Food shopping, quantities and cloze form selection |
| 9 | Shops, colours, adjectives, έρχομαι/χρειάζομαι | Clothes, gifts, descriptions, needs and prices |
| 10 | Review of 6–9 | Combined daily-life situations |

Productive tasks request present-time, familiar daily situations. They do not require a past-tense narrative, future-tense planning, housing rental, medical consultation or later-chapter service procedures. Reading passages can contain a small amount of extra vocabulary or structure that is understandable from context, as the owner requested. Their content is aligned to goals; this is not a claim that every inflected word appears on a particular textbook page.

## Inventory

Each paper contains:

- A six-to-nine-turn conversation among three named speakers, with six fact-to-speaker selections.
- Three separate self-introductions, one per distinct voice, with six fact selections.
- Eight pictured situations and five spoken clues; three pictures are unused.
- Six substantial person paragraphs with six inferred or paraphrased facts.
- A continuous cloze text with eight gaps, eleven options and three unused words. Each option is used at most once; the instruction states this explicitly.
- Two different writing prompts, each requiring at least 100 words and four explicit requirements. The suggested target is 100–250 words; 250 is not a hard maximum.
- A five-turn conversation with learner microphone answers and a text-only examiner. The final turn invites a learner question.

Totals: 20 conversations, 60 self-introductions, 100 spoken picture clues, 120 reading paragraphs, 160 cloze gaps, 220 cloze options, 40 essays and 100 spoken interaction goals. There are 620 objective answer selections across the set.

The four generated illustration atlases provide **32 distinct scenes**, eight per atlas. Scenes are reused across papers with different clue selections and order; these are not 160 unique illustrations. The stable `atlas`, `tile` and server-only `scene` identifiers map the existing generated assets to the authored clues.

## Paper themes and reading size

Counts below are Unicode words. Cloze counts exclude the eight gap markers.

| Paper | Theme | Six-person reading | Cloze text |
| --- | --- | ---: | ---: |
| a1-01 | Μια μέρα στο μάθημα | 219 | 130 |
| a1-02 | Σάββατο χωρίς βιασύνη | 224 | 130 |
| a1-03 | Ώρες δουλειάς | 229 | 133 |
| a1-04 | Το πρωινό της οικογένειας | 239 | 141 |
| a1-05 | Γλώσσες στη γειτονιά | 235 | 137 |
| a1-06 | Στη στάση του λεωφορείου | 227 | 128 |
| a1-07 | Η λίστα για την αγορά | 230 | 134 |
| a1-08 | Χρώματα και νούμερα | 230 | 133 |
| a1-09 | Όταν αλλάζει ο καιρός | 233 | 134 |
| a1-10 | Ένα διάλειμμα για καφέ | 230 | 140 |
| a1-11 | Παρέα για τα ελληνικά | 233 | 143 |
| a1-12 | Μικρά μαγαζιά της γειτονιάς | 237 | 134 |
| a1-13 | Δουλειά και μάθημα την ίδια μέρα | 235 | 140 |
| a1-14 | Κυριακή στο πάρκο | 243 | 138 |
| a1-15 | Ένα δώρο για έναν φίλο | 236 | 135 |
| a1-16 | Το κυριακάτικο οικογενειακό τραπέζι | 238 | 139 |
| a1-17 | Το βράδυ μετά τη δουλειά | 235 | 137 |
| a1-18 | Ψώνια με είκοσι ευρώ | 240 | 136 |
| a1-19 | Ραντεβού στην πλατεία | 239 | 140 |
| a1-20 | Μια καινούρια παρέα στην πόλη | 243 | 140 |

These are distinct situations and independently written passages, not copies with changed names. Tests reject exact repeated conversation passages, self-introductions, reading paragraphs and cloze texts. That structural check supports review; it cannot certify linguistic originality by itself.

## Answer reliability and feedback

Each objective key includes explicit source evidence. For listening and person reading, evidence must be an exact nonempty substring spoken/written by the keyed person. Facts should follow from that evidence without assuming an unstated job, preference, schedule or family relationship. Reading includes simple inference such as using a quiet early hour for studying, sharing a journey, comparing prices or preparing food for work.

The candidate payload removes answer keys, evidence, listening scripts, spoken clue text, examiner goal expectations and descriptive image scene keys. Revealed content is for an owned, finished attempt only; route authorization is handled by the service. Public catalog files must not be served as static JSON.

Cloze options have one unambiguous intended completion under the stated one-use rule. The editorial audit removed notable distractor ambiguities, including a glass/dish alternative and competing στη/στην options. Correct common final-ν variants should not become artificial spelling traps; unrelated free-text AI feedback treats minor grammar proportionately.

The objective scorer awards equal weight to tasks within each diagnostic skill and uses exact fractions before conversion to display numbers. Missing or malformed answers receive zero; client-supplied scores or extra IDs cannot add points.

## Three-block scoring

The server combines diagnostics as the owner requested:

1. Understanding: 60% listening and 40% reading.
2. Writing: the two essays are equally weighted, with strict topic/required-content/minimum-length checks.
3. Spoken interaction: understanding, relevant response and turn-taking; minor grammar has limited weight.

Each of these three blocks must reach at least 60%. Listening and reading remain visible diagnostics and are not additional independent pass gates. The overall percentage is informative and cannot compensate for a failed block. A required essay that misses its critical topic conditions or falls below 100 words cannot be compensated by the other essay. ASR text cannot establish pronunciation quality, so no pronunciation score is claimed.

## Validation and limitations

Run `python3 tests/test_exam_content.py` for catalog completeness, schema, evidence grounding, scope metadata, hidden answer material, immutable copies, malicious/invalid IDs, scorer injection resistance, exact 60% boundary and word-count behaviour. Service and browser suites separately verify attempt ownership, persistence, AI grading, retry/cost handling, media and presentation.

Content was reviewed for natural modern Greek, clear references, supported inferences, plausible distractors and chapter-goal fit. The independent audit is separate from schema tests. Automated checks do **not** constitute a native-speaker examination board, official CEFR certification or an exhaustive textbook-vocabulary audit. Production media QA and real-provider validation are documented in the operations/acceptance record.
