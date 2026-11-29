# Cyprus Culture batch 01 — source-checked beta, 2026-11-29

Owner instruction on 2026-11-29: restore Culture as a separate learning area,
fact-check the prepared material, then publish beta. This narrowly supersedes
PR #45's unpublished status and #106's placement under Greek Exams. It does
not waive the independent human review required for a non-beta content release.

This audit covers **20 facts, 20 original questions, all 80 alternatives,
40 question translations, 160 alternative translations and 40 explanations**.
Reviewer: **Codex (AI)**. No human/native Greek reviewer is claimed. The explicit
`source_checked_beta` metadata and visible beta notice preserve this distinction.
Structural tests do not establish factual, linguistic or copyright correctness.

## Evidence matrix

Every row below passed source comparison on 2026-11-29 after the stated fixes.
`cyq_` question and `cyf_` fact share the suffix shown below. Correct indices are
unchanged from the unpublished draft. All other alternatives were checked for
ambiguity; negative questions require exactly one false statement.

| ID suffix | Verified claim / answer and distractor check | Primary evidence |
| --- | --- | --- |
| geo_0001 | Capital is Nicosia; not Limassol, Larnaca or Paphos. | [EU country profile][eu] |
| geo_0002 | Six administrative districts, not four/five/seven. Republic's districts; no claim about current territorial control. | [District Administration][districts] |
| gov_0001 | Presidential system; president heads state and government. “Parliamentary republic” is the sole false option. | [EU country profile][eu] |
| gov_0002 | Five-year House term; early dissolution remains possible. Other numerical terms are wrong. Replaced inaccessible draft URL. | [Electoral Service][house] |
| his_0001 | Proclamation: 16 August 1960; distinct from the 1 October holiday and EU/euro dates. | [Council of Ministers][independence], [holiday list][holidays] |
| his_0002 | Zurich–London agreements, 1959, underlie 1960 independence; none of the three EU treaty distractors do. | [Council of Ministers][independence], [PIO historical overview][history] |
| his_0003 | Turkish invasion in 1974, not 1960/1963/2004. Checked date against UN chronology as well as Cyprus government history. | [PIO overview][history2025], [UNFICYP][un] |
| news_0001 | Council of the EU presidency in January–June 2026; not Parliament, Commission or ECB. Explicit historical period, not “current presidency”. | [Council presidency milestones][presidency] |
| news_0002 | First Council presidency July–December 2012; 2026 is second. | [Council presidency milestones][presidency] |
| trad_0001 | Halloumi/Hellim PDO registration in April 2021, not 2004/2008/2026. | [Regulation 2021/591][pdo] |
| trad_0002 | Ten component monuments in the UNESCO property, not five/seven/fifteen. Reworded “ten Byzantine churches” to churches and a monastery with Byzantine/post-Byzantine paintings. | [UNESCO property 351][unesco] |
| econ_0001 | UK is largest 2025 origin market: 31.8%, ahead of Israel 13.0%, Poland 8.2%, Germany 6.1%. Added government-controlled-area scope to all three languages. | [Statistical Service, published 2026-05-04][tourism] |
| health_0001 | GeSY outpatient phase June 2019, inpatient phase June 2020. Other offered start years wrong. | [Statistical Service health report][health] |
| holidays_0001 | Independence Day 1 October; 16 August is proclamation date. Replaced a year-specific parade URL with holiday list. | [Deputy Ministry of Tourism][holidays] |
| transport_0001 | Left-hand traffic; remaining choices do not describe the rule. | [Deputy Ministry of Tourism][driving] |
| lang_0001 | Republic: Greek and Turkish; EU: Greek but not Turkish. Turkish-as-EU-official is the sole false option. | [EU country profile][eu] |
| entry_0001 | EU citizen may use a **valid national identity card with photo and nationality**, not a driving/library/student card. Added validity and passport comparison; periodic recheck required. | [Government visa information][entry], [MFA information sheet][entrypdf] |
| telecom_0001 | CITA created 1955, renamed CYTA 1961; other proposed years wrong. | [Cyta chronology][cyta] |
| climate_0001 | General climate: long dry summers, mild wetter winters. Does not deny mountain snowfall. Other descriptions wrong as general climate claims. | [Deputy Ministry of Tourism][climate] |
| currency_0001 | EU 2004 → euro 2008 → second presidency 2026. Each alternative sequence reverses at least one dated pair. | [Council presidency milestones][presidency] |

[eu]: https://european-union.europa.eu/principles-countries-history/eu-countries/cyprus_en
[districts]: https://www.gov.cy/moi-districtadm/en/organisation/who-we-are/
[house]: https://www.gov.cy/moi/en/ministry/departments/civil-registry-section/central-electoral-service/parliamentary-elections/
[independence]: https://www.gov.cy/cm/en/council-of-ministers/background/
[history]: https://publications.gov.cy/assets/user/publications/2024/2024_155/HTML/28/
[history2025]: https://publications.gov.cy/assets/user/publications/2025/2025_151/HTML/index.html
[un]: https://unficyp.unmissions.org/en/events-summer-1974
[presidency]: https://cyprus-presidency.consilium.europa.eu/en/presidency/cyprus-in-the-eu/
[pdo]: https://eur-lex.europa.eu/eli/reg_impl/2021/591/oj
[unesco]: https://whc.unesco.org/en/list/351/
[tourism]: https://www.gov.cy/en/economy-and-finance/tourism-statistics-2025/
[health]: https://www.gov.cy/en/economy-and-finance/health-and-hospital-statistics-2024/
[holidays]: https://www.visitcyprus.com/useful-info/time-working-hours-holidays/
[driving]: https://www.visitcyprus.com/useful-info/health-safety/
[entry]: https://www.gov.cy/en/information/visas/
[entrypdf]: https://www.gov.cy/media/sites/145/2025/12/Information-on-visas.pdf
[cyta]: https://www.cyta.com.cy/chronology/en
[climate]: https://www.visitcyprus.com/useful-info/climate-weather/

## Retrieval and language limitations

Official EU, Council, UNESCO, Cyta, PIO and tourism pages were read directly.
Some gov.cy pages and UNFICYP returned HTTP 403; their official indexed text
was used. EUR-Lex presented a browser challenge, so the indexed regulation
heading (12 April 2021) was used and corroborated by the [EU Court's report](https://curia.europa.eu/jcms/upload/docs/application/pdf/2024-02/cp240031en.pdf).
This is not a claim that every original URL returned HTTP 200.

UNESCO's English statement and enumerated component list have **ten** monuments;
its Russian summary still says **nine**. We used the current English statement
and component list, and did not reproduce the stale Russian count. EL/RU/EN were
compared for dates, negative polarity, number, named institutions, translation
alignment and answer identity. The resulting review is AI-assisted, not native
human certification. No official exam questions, commercial bank, Patakis PDF,
student data, recordings, or third-party translated passages were imported.
The short questions, distractors, explanations and translations are independently
authored; source links attest facts, not a licence to copy source expression.

## Coverage, freshness and remaining work

| Topic | Questions |
| --- | ---: |
| GEO | 2 |
| GOV | 2 |
| HIS | 3 |
| NEWS | 2 |
| TRAD | 2 |
| ECON / HEALTH / HOLIDAYS / TRANSPORT / LANG / ENTRY / TELECOM / CLIMATE / CURRENCY | 1 each |
| **Total** | **20** |

Formats: **DIRECT 12, CLOZE 5, NEGATIVE 2, CHRONOLOGY 1**. All facts are distinct.
No A1/A2 chapter cards or grammar sequence changed. Culture is civic knowledge
in Greek with RU/EN support and is not restricted to the grammar of A1 chapters
1–4. No new vocabulary/lesson records are claimed.

Entry rules recheck by **2027-02-28**; 2025 tourism figures by **2027-05-31**.
Explicit historical 2012/2026 events are not treated as today's changing office
holders. On expiry, individual records leave new training/catalogue selections
without breaking application startup; strict offline validation still fails.

Beta exposes study, mistake review and opt-in shared SRS with separate progress.
The 25-question mock remains unavailable: there are only 20 distinct facts.
This does not fulfil #35's 120-question target, #42's full release gates, a
native-language review, or any guarantee of official exam coverage. PR #45's
20 drafts are superseded by this audited beta batch; the broader backlog stays open.


## Subsequent full beta

The owner subsequently requested 320 questions and 500 words. [The full release audit](CULTURE_RELEASE_REVIEW.md) documents that expansion and the now-sufficient exam bank. This initial-batch evidence and its original 20 records remain unchanged; the small-bank limitation above describes this batch, not the full release.
