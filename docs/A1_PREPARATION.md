# A1 preparation from the teacher’s checklist

## Entry and scope

Open **Exams → A1 preparation** or `/greek/?prep=1#exam`. This is a preparation view inside the existing Exams section. Ordinary practice uses the existing Weak Points engine, authentication, Greek keyboard, answer feedback, replay receipts, mistake backlog and adaptive evidence. It does not need paid AI access. The existing twenty mock papers remain available through their original access and accounting gates.

The scope comes from three teacher handouts uploaded by the owner on **9 December 2026**. That is the upload date, not a date printed on the sheets or the examination date. They name five subject groups and six dialogue families. Textbook page references below identify the teacher’s requested learning goals; they do not claim that Lexi’s original exercises appear on those pages.

| Subject group | Teacher’s reference | Coverage |
| --- | --- | --- |
| Personal information | Chapters 1–5 and a separate handout | Introductions and the existing verified early-chapter material. The separate personal-information handout was not supplied. |
| Transport and directions | Chapter 6; directions p. 76 | Transport, route, bus frequency, ticket type and price, departure and arrival, boarding/alighting, directions. |
| Weather, months and seasons | p. 83 and a separate handout | Weather, calendar words, and the contrast between weather and duration: `Τι καιρό κάνει;`, `Πόσον καιρό;`, `Πόση ώρα;`. The separate weather handout was not supplied. |
| Daily activities | Chapter 7 | Present-tense groups Α, Β1, Β2, ΑΒ, Γ1; routine, days, frequency, time and time intervals. |
| Shopping | Chapters 8–9; pp. 96, 99, 102, 104, 109, 113–116 | Goods, quantities and weights, polite requests, prices, clothes/colours, demonstratives, object pronouns, sizes, fitting, payment and receipts. |

Γ1 is explicitly listed; Γ2 is not a requirement of these three sheets. Existing Γ2 lessons remain ordinary course material. Preparation does not introduce noun/name genitives such as `της Μαρίας` or arbitrary later grammar. Listed clitics such as `μου`, `σου`, `σας` are a separate early construction. Historical card chapters, IDs and canonical answers are retained; the named preparation allowlist is restricted to chapters 1–9 and the existing prerequisite checker.

The fixed polite request **`Θα ήθελα` + noun/quantity** has an explicit chapter-8 prerequisite. It is not treated as productive future grammar. Other `θα` forms still require chapter 14; `θα ήθελα να` still requires the later `να` prerequisite. Full noun-genitive constructions remain chapter 11. This correction changes prerequisite metadata, not historic answer keys or grades.

## Content inventory

The final plan maps **37 objectives to 171 distinct catalogue cards**: 104 existing cards and 67 new typed-answer exercises. Calendar words already exist in the independent vocabulary atlas; the new bank practises all twelve months and four seasons in sentences without duplicating that atlas.

| Printed chapter | New typed exercises |
| --- | ---: |
| 6 | 6 |
| 7 | 32 |
| 8 | 16 |
| 9 | 13 |
| **Total** | **67** |

Every new card is mapped to a plan objective. The shared grammar catalogue increases from 615 to 682 cards. The comparison with the exact previous catalogue confirms that all original IDs, prompts, canonical answers, accepted forms and chapter assignments are unchanged. Only the prerequisite metadata for the existing patk14_001 polite phrase changes from future to the fixed shopping formula; its historical chapter remains 14.

## Practice and evidence

Each objective has an explicit, reviewed list of catalogue card IDs. Buttons start a finite existing Weak Points run for the whole plan, a subject, a dialogue family or one objective. The mixed plan rotates through the subject groups; a subject run rotates through its objectives. Existing mistake debt and adaptive priorities apply within each group. This avoids another sequence made entirely of early family questions.

Preparation parks the learner’s ordinary Weak Points preferences and active run. Returning restores the previous chapters, skills, focus, run and unread answer feedback. Guided Lessons preferences are not replaced. Reloading and repeated requests use the same persistent learning track and receipt contracts, so a saved first answer is not graded twice.

The preparation view separates two kinds of evidence:

- **Tasks practised** is accumulated coverage from existing account-owned progress and retained evidence.
- **Recent answers and errors** use the bounded existing 30-day answer model, with the existing ten-minute independent-response rule. Typed production and choosing an answer are shown separately.

Opening a topic, reading a model or checking a self-assessment box earns no exercise credit. These figures are practice evidence, not an examination mark or a prediction of passing. No new grading/SRS table is introduced. Exam and Culture grades remain outside this practice read model.

## Dialogue practice

| Family | Reference | Communicative goal |
| --- | --- | --- |
| Meeting someone | Personal-information block | Exchange personal details; the learner may use real or invented details. |
| Making plans | p. 84 | Suggest an outing; accept/refuse with a reason; propose another time; explain the route; confirm arrangements. |
| Travel agency | p. 70 | Destination, transport, departure, journey time, arrival and price; consider an alternative destination. |
| Kiosk and bakery | pp. 95, 98 | Both venues have their own original model situation. |
| Market and supermarket | pp. 101, 103 | Both venues have their own original model situation, including quantities and prices. |
| Clothes shop | pp. 113, 115 | Choose an item, colour and size; try it; say whether it fits/suits; pay and receive a receipt. |

Eight original model situations support six dialogue families. The learner first rehearses aloud, then opens the model and checks the communicative steps. Self-check boxes are temporary and explicitly separate from scored exercises. Related phrase/grammar practice uses the existing authoritative checker. The model conversations are not microphone recordings, ASR evaluations or pronunciation scores. Existing microphone practice and full exam attempts retain their own gates.

## Implementation and content rights

- `content/a1_preparation.json` stores the sourced plan, localized objectives, explicit card mappings and original dialogue models.
- `a1_preparation.py` supplies the read-only authenticated plan and evidence; `weak_practice.py` supplies named-plan selection through the existing track.
- `a1_prep_ui.js` and `a1_prep_ui.css` render the plan within `exam_ui.js`; `board.js` supplies the training/return bridge.
- New typed exercises use immutable `cmNN_NNNN` IDs and existing grammar-card loading, feedback and accepted-form checking.
- UI, descriptions and teaching feedback are authored in `ru en zh ar es pt`. Automated checks and AI-assisted review are not independent human/native-speaker certification.

The new exercise sentences, translations and model conversations are independently authored from learning goals. No commercial textbook exercises, scans, answer sheets, uploaded photographs, student records, credentials, generated audio or model files are included. Page numbers are reference metadata. The repository’s software license is not asserted to grant rights to third-party teaching material.

## Limits of the supplied syllabus

The missing personal-information and weather handouts may contain additional requirements. These three sheets do not define the examination date, duration, marks, pass threshold, number of listening plays or the precise format of written/listening components. The preparation view therefore makes no claims about those rules, and the separate mock-paper format is not represented as the teacher’s specification.

## Validation

Focused tests cover catalogue availability, source completeness, locale structure, named-scope selection, first-answer receipts, account isolation, evidence windows, ordinary-run restoration and mixed-plan breadth. Browser tests exercise the real app at narrow phone widths, the Greek input flow, stored feedback and return navigation, plus a six-locale synthetic UI suite. Existing content, curriculum, Weak Points, adaptive, exam and self-hosting regressions are run alongside these checks. Exact inventory and final validation results are recorded in the pull request.

![A1 preparation on a narrow phone, using a synthetic learner](images/a1-preparation-mobile.png)
