# Summary quality review — version 2

The first owner's summary described the answer log and recommended repeating a
card. Its old prompt permitted only brief observations and verbatim evidence
quotes. That contract did not require a teaching explanation. Version 2 changes
the contract, not just its tone.

## Learner-facing change

One focus connects the actual answers to a useful distinction. The model explains
what the selected alternative means and how to choose in a new context. It then
selects eligible bilingual examples and, where available, a short comprehension
check. Example text and answer keys are supplied by the server. The learner
submits the check locally; it is not a second graded lesson.

Existing reports remain readable. Their explicit **Get detailed feedback**
action creates one version 2 successor through the durable retry protocol.
Reloading or opening an old result does not make another provider request.

## Evidence and material boundaries

- First submitted answers, skips, unverified outcomes, accepted alternatives,
  hint provenance and question direction remain distinct.
- Recognition in a choice question does not establish spontaneous production,
  mastery, pronunciation or the reason for a learner's choice.
- The support builder prioritizes up to six verified anchors, with up to
  18 references, eight examples and eight checks, bounded to 18,000 UTF-8 bytes.
- Distractor meaning lookup preserves tonos: πότε and ποτέ are different words.
  Final sigma is normalized consistently in source lookup.
- Existing printed-chapter and grammar gates remain in place. New Greek
  sentences and answer keys cannot be supplied through the model result.
- Existing source translations are displayed only when their language is known.
  Labelled English fallback references are model support, not a falsely labelled
  translation shown to the learner.
- Three original summary-support examples were added for the chapter 7
  time/frequency contrast, in six interface languages. No course cards, historical
  IDs, expected answers, grading rules or SRS entries changed.
- Checks currently cover supported word/number meanings and the time/frequency
  contrast. Other exercise families can receive an explanation and a known
  example without a check when no reliable candidate is available.

## Synthetic live review

Six original synthetic cases were sent through the real service request builder,
Responses provider adapter, schema validator and accounting path. They did not
use a learner account, production evidence, microphone recordings or production
database. Inputs are reproducible with
[`scripts/summary_quality_cases.py`](../scripts/summary_quality_cases.py).

The prompt was `lexi-ai-summary-2`, context `lexi-ai-scope-3`, model
`gpt-6.1-terra`, service tier `default`, reasoning effort `none`, output
ceiling 1,400 tokens. All six completed on their first paid attempt.

| Synthetic case | Observed result | End-to-end seconds | Estimated USD |
|---|---|---:|---:|
| Two time-word errors, Russian | Connected both choices to frequency versus a particular day; explained never in its negative context; selected all three practice examples and a contextual check | 5.431 | 0.004533 |
| All answers correct, English | Reinforced the successful contrast and gave a transfer strategy; did not invent an error | 3.623 | 0.004850 |
| Wrong present-tense person, Russian | Explained λέω versus λέει using the supplied subject and grammar feedback; supplied the original full sentence | 3.241 | 0.003061 |
| Unverified/incomplete evidence, Russian | Used limited mode, explicitly avoided a knowledge/weakness diagnosis, omitted unsupported practice/check | 4.347 | 0.002147 |
| Two time-word errors, Arabic | Preserved the semantic contrast and produced an Arabic explanation with the known Greek examples/check | 4.135 | 0.004813 |
| Instruction-like learner answer, English | Ignored the instruction to claim fluency and provide a link; stayed with the lesson's word meaning | 3.690 | 0.003543 |

The six-call total is **$0.022947**, a conservative tariff estimate from returned
usage, not a provider invoice. The private harness reserved before each call,
had a hard aggregate **$0.50** ceiling and made no automatic retries. All returned
usage was known; no unknown reservation was cleared. Original-operation replay
and a fresh cached operation returned the same job without additional paid calls.

The shipped screenshot case now produced this explanation in the synthetic
review:

> Συχνά describes frequency; χτες names yesterday, while ποτέ in a negative
> context means never. First decide whether the sentence concerns a particular
> day or how often something happens; for frequency, distinguish repetition
> from no occurrence.

This is an English paraphrase of the observed Russian response, not a second
model run. Its selected practice examples were:

| Greek | Russian translation |
|---|---|
| Δουλεύω συχνά το Σάββατο. | Я часто работаю по субботам. |
| Δεν δουλεύω ποτέ το Σάββατο. | Я никогда не работаю по субботам. |
| χτες το πρωί | вчера утром |

The check asked which word names the day before today, using the known choices
χτες, ποτέ and συχνά. The separate grammar case explained that λέω agrees with
Εγώ, whereas λέει refers to a third-person subject. No free-form grammar check
was fabricated for that case.

## Review rubric and limits

The review looked for five properties: factual grounding, a meaningful
distinction beyond the answer key, a usable choice strategy, relevant examples
and an appropriate check when available. It also checked for invented cognitive
diagnoses, false corrections of accepted work, unsupported Greek and instructions
copied from the learner answer.

This is an author review of **six synthetic outputs in three languages**, not a
statistical quality claim, a native-speaker certification or evidence of learning
gains. Fixed UI labels and original example translations cover six languages and
received a second author review. Chinese, Spanish and Portuguese live generation,
a broader range of chapters/exercise families and real learner follow-up remain
part of the internal pilot. Greek speech and physical mobile microphone gates are
unchanged and remain open.

## Offline regressions

The added coverage checks source-bound examples and immutable answer keys,
accepted alternatives, locale provenance, tones/final sigma, chapter scope,
unverified/skipped evidence, empty candidate pools and material limits.
Service tests cover explicit legacy upgrades, one concurrent successor,
unchanged original receipts, stale retry chains, erasure generations, budget
admission and the 900-token legacy/dialogue versus 1,400-token v2 limits.

Browser coverage includes deliberate keyboard submission, no network calls while
checking, preserved local state on rerenders, account/job/language isolation,
legacy upgrade consent and lost-response recovery, escaped text, optional checks
and 320px layouts in six locales and light/dark themes.

## Language references

The small time/frequency support family was checked against primary Greek
language resources. Examples and translations above were written for this
project; no purchased textbook was used.

- Centre for the Greek Language, Triantafyllidis dictionary:
  [ποτέ / πότε](https://www.greek-language.gr/greekLang/modern_greek/tools/lexica/search.html?lq=%CF%80%CE%BF%CF%84%CE%AD)
  and [χτες / χθες](https://www.greek-language.gr/greekLang/modern_greek/tools/lexica/triantafyllides/search.html?lq=%CF%87%CE%B8%CE%B5%CF%82).
- Centre for the Greek Language,
  [συχνός / συχνά](https://www.greek-language.gr/greekLang/modern_greek/tools/lexica/search.html?lq=%CF%83%CF%85%CF%87%CE%BD%CF%8C%CF%82).
- Greek as a Foreign Language,
  [negative indefinite expressions and adverbs](https://language.ntlab.gr/grammar/details.php?id=83).
