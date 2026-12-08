# Chapter 1–10 coverage audit — 8 December 2026

Audited base: `8712c7c469bebb7dfbde8963602f6545579e78b4`, the code used by both
live slots at the start of this task. Counts use the loaded server catalogue
and existing Weak Points chapter/availability filters. No learner database or
purchased textbook was used. This change adds no learning cards.

| Topic | Current coverage |
| --- | --- |
| Clothes | Chapter 9 has eight clothing nouns, two related sentences, one clothes phrase, a shoe-size dialogue and the existing clothes writing scene. |
| Colours | Three colour word cards in chapter 8; the word for colour and two relevant phrases in chapter 9. There is no systematic colour or colour-agreement drill. |
| Γ1/Γ2 verbs | No systematic conjugation exercises. The declared drill groups are A, B1 and B2. Individual words/forms do not constitute a conjugation curriculum. |

The eight clothing nouns are παντελόνι, μπλούζα, φόρεμα, πουκάμισο,
παπούτσια, φούστα, σακάκι and καπέλο. Associated audio/order tasks reuse
the same material; they should not be counted as new communicative situations.

Colour words available within chapter scope are κόκκινος, πράσινος and άσπρος.
Μπλε occurs inside a chapter-9 phrase. General Flashcards contain more colours,
but that track has its own A1/A2 sequence and no chapter selector.

The existing chapter-9 programme mentions -ομαι verbs and specifically
έρχομαι/χρειάζομαι. The loaded grammar pool has no targeted answers for their
conjugation or for the searched common forms of κοιμάμαι, κάθομαι, ντύνομαι,
θυμάμαι and φοβάμαι. Κοιμάμαι appears as vocabulary/ordinary sentence material,
and έρχονται occurs incidentally in an adjective exercise.

## Chapter 9 Weak Points pool

| Skill | Existing items |
| --- | ---: |
| Words | 16 |
| Listening | 20 |
| Grammar | 12 |
| Writing | 3 |
| Dialogues | 2 |
| Reading | 0 |

Ten grammar cards address general adjective agreement and two address consonant
combinations. These are not twelve clothing/colour/Γ-conjugation drills.
One of the two dialogues concerns fruit shopping. Current scoped reading
requires selecting the full 1–10 range and uses the existing exam readings.

## Source files

- `patakis_context_original.tsv`: independently authored chapter-9 cards.
- `curriculum.py`: chapter-8 colour word cards.
- `greek_life.py`, `dialogues_extra.py`: existing writing scenes/dialogues.
- `grammar2_cards.py`: general adjective agreement.
- `catalog_v2.py`, `topics_verbs.py`: declared conjugation groups.
- `textbook_alignment.py`, `textbook_evidence.py`: independently described objectives.
- `weak_practice.py`: actual skill pools and chapter filters.
- `study_tracks.py`: the separate Flashcards sequence.

A further curriculum batch should address colours with clothing agreement and
the missing Γ1/Γ2 paradigms inside existing exercise kinds; it must preserve
historic IDs, answers and progress and follow the project's content review rules.
