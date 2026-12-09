"""Curriculum prerequisites shared by guided lessons and focused practice.

Readiness is independent of historical question identity and answer keys.
Possessive/personal clitics are taught before noun-genitive inflection.
"""
import re
import unicodedata

_RULES=(
  ("comparative",11,re.compile(r'\b(?:πιο\s+(?:μεγάλος|μεγάλη|μεγάλο|γρήγορος|γρήγορη|γρήγορο|ακριβός|ακριβή|ακριβό|ήσυχος|ήσυχη|ήσυχο)|μεγαλύτερ\w*|μικρότερ\w*)\b',re.I)),
  ("past",12,re.compile(r'\b(?:χθες|πήγα|πήγαμε|πήγες|ήρθα|ήρθες|είδα|είδαμε|φάγαμε|έφαγα|ήμουν)\b',re.I)),
  # Fixed polite shopping chunk from the teacher's chapter 8–9 syllabus.
  # Other θα forms still need the future unit; να complements stay later.
  ("polite_shopping_request",8,re.compile(r'\bθα\s+ήθελα\b',re.I)),
  ("future",14,re.compile(r'\bθα\b(?!\s+ήθελα\b)',re.I)),
  ("subjunctive",16,re.compile(r'\b(?:μπορείς\s+να|θέλω\s+να|θέλεις\s+να|πρέπει\s+να|για\s+να|θα\s+ήθελα\s+να)\b',re.I)),
  ("conditional",18,re.compile(r'\bαν\s+(?:έχεις|νιώθεις|χρειάζεσαι|κάνει|είσαι|είναι|θέλεις)\b',re.I)),
)
# Audited noun forms, rather than a broad "της + word" heuristic: the latter
# would misclassify legitimate early ο αδελφός της είναι / της αρέσει.
_GENITIVE_NOUNS=(
    "φίλου", "φίλης", "φίλων", "πατέρα", "μητέρας", "μαθητή", "μαθήτριας",
    "αδελφού", "αδερφού", "αδελφής", "αδερφής", "γυναίκας", "άντρα",
    "συζύγου", "λεωφορείου", "λεωφορείων", "αναμονής", "ταινίας",
    "μαγειρέματος", "μαθήματος", "κουζίνας", "μαγαζιού", "δασκάλου",
    "δασκάλας", "παιδιού", "παιδιών", "οικογένειας", "γονιών", "γονέων",
    "σπιτιού", "δωματίου", "κτιρίου", "βιβλίου", "πόλης", "χώρας",
    "σχολείου", "φοιτητή", "φοιτήτριας", "οδηγού", "γείτονα", "γειτόνων",
)
_NOUN_GENITIVE=re.compile(
    r"\b(?:του|της|των)\s+(?:"+"|".join(_GENITIVE_NOUNS)+r")\b",re.I)
_NAME_GENITIVE=re.compile(
    r"\b(?:του|της|των|Του|Της|Των)\s+[Α-ΩΆΈΉΊΌΎΏΪΫ][α-ωάέήίόύώϊϋΐΰ]+\b")
# Two original article questions also require the plural paradigm, unit 8.
_CARD_PREREQUISITES={"g2261021_005":8,"g2261021_006":8}
_TEXT_KINDS={"phrase","sentence","dialogue","order","grammar","listening"}


def completed_greek(card):
    """Inspect the required answer in context, never incorrect distractors."""
    text=(" ".join(card.get("lines",[])) if card.get("kind")=="dialogue"
          else card.get("gr",card.get("prompt","")))
    if card.get("kind")=="grammar":
        text=text.replace("___",card.get("correct","___"))
    return unicodedata.normalize("NFC",text)


def requires_noun_genitive(card):
    if "noun_genitive" in card.get("grammar_tags",[]):
        return True
    if card.get("kind") not in _TEXT_KINDS:
        return False
    greek=completed_greek(card)
    return bool(_NOUN_GENITIVE.search(greek) or _NAME_GENITIVE.search(greek))


def milestone(card):
    value=max(0,int(card.get("chapter",0)),
              int(card.get("curriculum_ready_unit",card.get("chapter",0))),
              _CARD_PREREQUISITES.get(card.get("id"),0))
    if requires_noun_genitive(card):
        value=max(value,11)
    if card.get("kind") not in _TEXT_KINDS:
        return value
    greek=completed_greek(card)
    for _,required,pattern in _RULES:
        if pattern.search(greek):
            value=max(value,required)
    if card.get("kind") in ("sentence","phrase","order") and re.search(
        r"\b(?:αυτό\s+το|εκείνο\s+το|αυτή\s+η)\s+\w+\s+είναι\b",greek,re.I):
        value=max(value,9)
    return value


def align_prerequisites(cards):
    """Route curricular copies to their taught chapter; keep source IDs/answers.

    Linked five-step scenarios move together. Historical source modules and
    stored attempts retain their original data; no user-state rewrite occurs.
    """
    required={}
    scenarios={}
    for card in cards:
        target=max(card.get("chapter",0),_CARD_PREREQUISITES.get(card["id"],0),
                   11 if requires_noun_genitive(card) else 0)
        required[card["id"]]=target
        if card.get("scenarioId"):
            sid=card["scenarioId"]
            scenarios[sid]=max(scenarios.get(sid,0),target)
    result=[]
    for card in cards:
        target=max(required[card["id"]],scenarios.get(card.get("scenarioId"),0))
        if target>card.get("chapter",0):
            routed=dict(card)
            routed.update(
                curriculum_original_chapter=card["chapter"],
                curriculum_original_page=card.get("page"),
                chapter=target,unit=target,
                curriculum_ready_unit=max(target,milestone(card)),
                page={8:96,11:134}.get(target,card.get("page")),
                page_anchor_approximate=True)
            if requires_noun_genitive(card):
                routed["grammar_tags"]=sorted(set(card.get("grammar_tags",[]))|{"noun_genitive"})
            result.append(routed)
        else:
            result.append(card)
    return result


def max_taught_unit(chapters,first_page,last_page,sections):
    if chapters is not None:
        return max((x for x in chapters if x>0),default=0)
    return max((x["id"] for x in sections if x["id"]>0 and x["start"]<=last_page),default=0)


def filter_ready(cards,max_unit):
    ready=[c for c in cards if milestone(c)<=max_unit or c.get("chapter",0)<=0]
    return ready,len(cards)-len(ready)
