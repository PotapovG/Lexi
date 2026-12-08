"""Transparent, conservative question distractor ranking for Greek practice.

Never invent translations, never decide that a new synonym is an accepted
answer and never permit out-of-stage material ahead of stage-local options.
Rank stored editorial candidates, or use explicit independently authored
contextual contrasts. Never synthesize a translation or mutate a source card.
"""
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import unicodedata
import greek_variants
import lexical_overlap
import pedagogy_rules

ARTICLE={'ο','η','το','οι','τα','τον','την','τη','τους','τις'}
GREEK_TENSE=re.compile(r'\b(?:θα|χθες|πέρσι|προχθές|αύριο|σήμερα|να|δεν|μην)\b',re.I)
def greek(card):
    return card.get('gr') or card.get('sg') or card.get('pl') or ''

def norm(text):
    text=unicodedata.normalize('NFC',str(text or '')).casefold().strip()
    return re.sub(r'[\s.!?;:·,]+',' ',text).strip()

def topic_set(card):
    tags=card.get('topics') or []
    if not isinstance(tags,(tuple,list,set)):tags=[]
    result=set(str(t) for t in tags if t)
    title=card.get('topic','')
    if title and title not in ('Διαλόγοι','Γραμματική','Λέξεις'):result.add(str(title))
    return result

def source_card(card):
    """Restore source identity/kind for an audio copy's editorial contracts."""
    if card.get("kind") != "listening":
        return card
    return dict(card, id=card.get("sourceId", card.get("id")),
                kind=card.get("sourceKind", "listening"))


def same_sense_or_variant(target,other):
    target, other = source_card(target), source_card(other)
    # Exact alternate Greek spellings approved in the teaching dataset are
    # NEVER plausible "wrong" choices; their grading is a separate matter.
    a=greek(target)
    b=greek(other)
    if not a or not b:return False
    return (lexical_overlap.overlaps(target,other) or
            norm(b) in {norm(x) for x in greek_variants.accepted(a)})

def same_english_meaning(target,other):
    return bool(target.get('en') and other.get('en') and
                norm(target['en'])==norm(other['en']))

# Only explicit editorial aliases, not an unreliable capital-word detector.
# Country/street forms matter too: matching the only recognizable proper name
# (or merely its sequence) must not solve a comprehension question.
_ANCHOR_GROUPS = (
    ("anna", "Άννα"), ("maria", "Μαρία"),
    ("nikos", "Νίκος Νίκο Νίκου"), ("eleni", "Ελένη Ελένης"),
    ("marios", "Μάριος Μάριο"), ("petros", "Πέτρος Πέτρο Πέτρου"),
    ("sofia", "Σοφία Σοφίας"), ("lena", "Λένα"),
    ("dimitris", "Δημήτρης Δημήτρη"), ("kostas", "Κώστας Κώστα"),
    ("andreas", "Αντρέας Ανδρέας Αντρέα Ανδρέα"), ("pavlou", "Παύλου"),
    ("giorgos", "Γιώργος Γεώργιος"), ("lina", "Λίνα"),
    ("panos", "Πάνος Πάνο"), ("papadopoulou", "Παπαδοπούλου"),
    ("nicosia", "Λευκωσία Λευκωσίας"), ("athens", "Αθήνα Αθήνας"),
    ("cyprus", "Κύπρος Κύπρο Κύπρου"), ("greece", "Ελλάδα Ελλάδας"),
    ("russia", "Ρωσία Ρωσίας"), ("larnaca", "Λάρνακα Λάρνακας"),
    ("paphos", "Πάφος Πάφο Πάφου"), ("athinas_street", "Αθηνάς"),
)
_ANCHORS = {norm(form): key for key, forms in _ANCHOR_GROUPS for form in forms.split()}
CONTEXTUAL = json.loads((Path(__file__).parent / "content" /
                        "contextual_choices_20261208.json").read_text("utf-8"))["cards"]
TEXT_KINDS = frozenset(("phrase", "sentence", "listening"))


def anchors(text):
    """Ordered, curated proper-name/location anchors (never used for grading)."""
    return tuple(_ANCHORS[token] for token in re.findall(r"[^\W_]+", norm(text))
                 if token in _ANCHORS)


def question_form(text):
    return bool(re.search(r"[?？؟;;]", str(text or "")))


def display_size(text, lang):
    # Chinese has no word-space boundary; compare actual visible characters.
    return (len(re.sub(r"[\W_]", "", str(text or ""))) if lang == "zh"
            else len(re.findall(r"[^\W_]+", str(text or ""))))


def comparable_length(first, second, lang):
    a, b = max(1, display_size(first, lang)), max(1, display_size(second, lang))
    return max(a, b) <= max(4, min(a, b) * 1.6)


def noun_form(card):
    words = greek(card).casefold().split()
    return words[0] if words and words[0] in ARTICLE else ""


def rank(target, other, lang, stage, noise=0.0):
    word, alt = greek(target), greek(other)
    normalized = pedagogy_rules.canonical_greek(word)
    similar = pedagogy_rules.canonical_greek(alt)
    kind = source_card(target).get("kind", "word")
    other_kind = source_card(other).get("kind", "word")
    family = ("text" if kind in TEXT_KINDS else kind)
    other_family = ("text" if other_kind in TEXT_KINDS else other_kind)
    chapter = other.get("chapter", 0)
    learned = 0 <= chapter <= stage and other.get("curriculum_ready_unit", chapter) <= stage
    source_a, source_b = anchors(word), anchors(alt)
    digits_a, digits_b = re.findall(r"\d+", word), re.findall(r"\d+", alt)
    # Displayed-language shape matters before chapter/topic. Two semantically
    # similar short phrases are better than seven long same-chapter sentences.
    shown_a, shown_b = target.get(lang, word), other.get(lang, alt)
    return (not learned, family != other_family,
            bool(source_a or source_b) and source_a != source_b,
            digits_a != digits_b,
            question_form(word) != question_form(alt),
            not comparable_length(shown_a, shown_b, lang),
            (bool(noun_form(target)) != bool(noun_form(other))) if family == "word" else False,
            abs(display_size(shown_a, lang) - display_size(shown_b, lang)),
            bool(noun_form(target)) and noun_form(target) != noun_form(other),
            not bool(topic_set(target) & topic_set(other)),
            chapter != target.get("chapter", 0), kind != other_kind,
            len(set(GREEK_TENSE.findall(word.casefold())) ^ set(GREEK_TENSE.findall(alt.casefold()))),
            abs(len(normalized) - len(similar)),
            -SequenceMatcher(None, normalized, similar).ratio(), noise)


def contextual_pairs(card, direction, answer, lang):
    """Explicit contrast bank; canonical answer and progress identity stay intact."""
    alternatives = CONTEXTUAL.get(card.get("sourceId", card.get("id")))
    if alternatives is None or direction not in ("gr-ru", "ru-gr", "listen"):
        return None
    key = "gr" if direction == "ru-gr" else lang
    return [(answer, card.get("en", ""))] + [(row[key], row["en"]) for row in alternatives]


def select_pairs(card, candidates, direction, answer, lang, stage, rng,
                 answer_of, accepted=(), maximum=8, include_accepted_variants=True):
    """One selector for Lessons, Weak Points and the compatibility quiz API.

    Use a smaller bank when the chapter offers only a few comparable answers.
    No generated translations, new answer aliases, future material, or grading
    changes. An explicit contrast bank takes precedence over catalogue ranking.
    """
    pairs = contextual_pairs(card, direction, answer, lang)
    if pairs is not None:
        rng.shuffle(pairs)
        return pairs
    pool = list(candidates)
    rng.shuffle(pool)
    pool.sort(key=lambda c: rank(card, c, lang, stage, rng.random()))
    seen = {norm(x) for x in accepted} | {norm(answer)}
    meanings = {norm(card.get("en", ""))}
    rows = []
    for other in pool:
        chapter = other.get("chapter", 0)
        if ((card.get("chapter", 0) > 0 and chapter < 0)
                or chapter > stage or other.get("curriculum_ready_unit", chapter) > stage):
            continue
        if same_english_meaning(card, other) or same_sense_or_variant(card, other):
            continue
        try:
            value = answer_of(other)
        except (ValueError, KeyError):
            continue
        key, meaning = norm(value), norm(other.get("en", ""))
        if not key or key in seen or (meaning and meaning in meanings):
            continue
        seen.add(key)
        meanings.add(meaning)
        rows.append((other, value))
    if not rows:
        raise ValueError("not_enough_scoped_distractors")
    kind = source_card(card).get("kind", "word")
    if kind in TEXT_KINDS:
        # Do not advertise one question among statements, or a uniquely tiny
        # answer among paragraphs. Filter only when a real alternative exists.
        for predicate in (
                lambda other, value: anchors(greek(other)) == anchors(greek(card)),
                lambda other, value: re.findall(r"\d+", greek(other)) == re.findall(r"\d+", greek(card)),
                lambda other, value: question_form(value) == question_form(answer),
                lambda other, value: comparable_length(value, answer, "el" if direction == "ru-gr" else lang)):
            comparable = [row for row in rows if predicate(*row)]
            if comparable:
                rows = comparable
    elif kind == "word":
        # Explicit noun articles provide a reliable coarse form class. Avoid
        # guessing that every bare -ω word is a verb (e.g. εδώ is an adverb).
        comparable = [row for row in rows if bool(noun_form(row[0])) == bool(noun_form(card))]
        if comparable:
            rows = comparable
    pairs = [(answer, card.get("en", ""))]
    # Retain the established visible spelling/gloss-variant behavior when a
    # genuinely distinct accepted answer exists. Contextless semantic pairs
    # stay excluded, as before; neither member becomes a wrong alternative.
    if include_accepted_variants and not lexical_overlap.is_paired_word(source_card(card)):
        alternate = next((value for value in accepted if norm(value) and norm(value) != norm(answer)), None)
        if alternate is not None:
            pairs.append((alternate, card.get("en", "")))
    pairs.extend((value, other.get("en", "")) for other, value in rows[:maximum-len(pairs)])
    rng.shuffle(pairs)
    return pairs


def validate_contextual(cards):
    """Fail closed on malformed editorial banks; no learner records are used."""
    import accepted_glosses
    import grammar_scope_guard
    by_id = {card["id"]: card for card in cards}
    for cid, alternatives in CONTEXTUAL.items():
        target = by_id[cid]
        assert target["kind"] in ("phrase", "sentence"), cid
        assert 1 <= target["chapter"] <= 10 and 2 <= len(alternatives) <= 3, cid
        target_anchors = anchors(greek(target))
        # Contextual contrast banks also cover sparse, unnamed sentences.
        # If there are anchors, at least one wrong answer preserves their order.
        assert any(anchors(row["gr"]) == target_anchors for row in alternatives), cid
        for row in alternatives:
            assert set(row) == {"gr", "ru", "en", "zh", "ar", "es", "pt"}, cid
            assert all(isinstance(value, str) and value.strip() for value in row.values()), cid
            assert sorted(anchors(row["gr"])) == sorted(target_anchors), cid
            assert question_form(row["gr"]) == question_form(greek(target)), cid
            variant = dict(target, gr=row["gr"])
            assert grammar_scope_guard.milestone(variant) <= grammar_scope_guard.milestone(target), cid
        for lang in ("ru", "en", "zh", "ar", "es", "pt"):
            for direction in ("gr-ru", "ru-gr"):
                answer = target["gr"] if direction == "ru-gr" else target[lang]
                allowed = {norm(x) for x in accepted_glosses.accepted(target, direction, lang, answer)}
                values = [row["gr"] if direction == "ru-gr" else row[lang] for row in alternatives]
                assert len(set(map(norm, values))) == len(values), (cid, lang, direction)
                assert not allowed.intersection(map(norm, values)), (cid, lang, direction)
    return {"targets": len(CONTEXTUAL), "alternatives": sum(map(len, CONTEXTUAL.values()))}
