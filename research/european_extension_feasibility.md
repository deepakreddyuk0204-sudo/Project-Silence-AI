# Feasibility check: extending SILENCE AI to European banks (ESEF)

Date: 2026-12-14 · Project author: Deepak Reddy · Prepared with the project's AI coding assistant at the author's request · Status: **exploratory scoping
note — no data collected into the project, no results, protocol unchanged.**

## 1. Bottom line

| Question | Answer |
|---|---|
| Can the *detector* run on European bank reports? | **Yes, from financial year 2022.** IFRS risk notes are block-tagged in ESEF reports, so the risk text can be located by tag rather than by heading. The management report's "principal risks" section is not tagged and would need the same heuristics as the 10-K. |
| Can the data be obtained free? | **Partly.** filings.xbrl.org (run by XBRL International) holds ~27,800 ESEF/UKSEF filings with a free API, but the German parent banks checked have **no filings** there, some Italian, Greek and Central European years are missing, and name search is unreliable (LEI lookup works). The official EU portal (ESAP) must go live by 10 July 2027. |
| Can the *US prediction test* be replicated? | **Not credibly.** ESEF reports exist only from FY2020/2021 (≈ 4–5 year-to-year transitions per bank), and almost no listed EU bank has failed in that window. Net-loss events are rare for large EU banks in 2021–2025. |
| What is feasible and worthwhile? | A **descriptive and design-science study** of what European banks remove from their risk notes, with peer context and human validation; optionally a **US–EU comparison** of disclosure change under a rules-based (Item 105) versus a principles-based (IFRS 7) regime; outcome tests only as exploratory, with continuous outcomes (e.g. EBA stress-test capital depletion). |

## 2. How each US component maps to Europe

| US (current project) | European counterpart | Availability (checked 2026-12-14) |
|---|---|---|
| 10-K Item 1A Risk Factors (Reg. S-K Item 105), fixed location since FY2005 | (a) IFRS 7 / IAS 1 risk notes in the financial statements; (b) "principal risks and uncertainties" in the management report | (a) **block-tagged** in ESEF for financial years beginning on or after 1 Jan 2022 (ESMA ESEF Reporting Manual; AFM; XBRL International). (b) not tagged; location and headings vary by issuer and language. |
| EDGAR submissions/Archives APIs (complete, free) | National officially appointed mechanisms (OAMs); filings.xbrl.org aggregator; ESAP (Regulation (EU) 2023/2859) | filings.xbrl.org: free JSON:API, 27,839 filings on 2026-12-14; good coverage for NL, ES, BE, AT, Nordic, IE and UK banks; German parents absent; gaps for IT, GR, PL, CZ. ESAP: go-live by 10 July 2027, phased in to 2030. |
| XBRL company facts since ~2011 | ESEF Inline XBRL: primary statements from FY2020 (FY2021 where a member state used the one-year deferral; UK FCA also FY2021); notes block-tagged from FY2022 | Short history. Detailed tagging of note *numbers* is not required, so an "items a bank stops reporting" measure would be much thinner than the US one. |
| FDIC failures API | Single Resolution Board cases; ECB "failing or likely to fail" assessments | SRB lists Banco Popular (2017), Banca Popolare di Vicenza and Veneto Banca (2017), ABLV (2018), PNB (2019), Sberbank Europe (2022) — mostly unlisted and all before or outside ESEF-era listed banks. |
| Controls from XBRL (assets, equity, ROA …) | ESEF primary statements; EBA EU-wide transparency exercise (bank-level capital, asset quality, with LEIs, annual since 2011, ~100+ largest banks); EBA Pillar 3 Data Hub (public since January 2026) | Free. Transparency-exercise data give comparable prudential ratios; the Pillar 3 hub is too new for a history. |
| English-only text, one encoder | Many reports are published in English by large banks; otherwise national languages | A multilingual encoder would be needed and must be validated per language. |

## 3. Evidence gathered in this check

### 3.1 Coverage probe (filings.xbrl.org, metadata only, 1 request/second)
Script kept outside the repository (scratchpad); results summarised here. Name search via the API's `ilike` filter.

All 41 name searches completed (2026-12-14); each request took 11–15 seconds. A name search matches subsidiaries
and unrelated companies and misses accented names, so the counts are indicative only.

| Search name | Country | Entities matched (first 3) | Filings | Financial years present |
|---|---|---|---:|---|
| ING Groep | NL | ING Groep N.V. | 5 | 2021–2025 |
| ABN AMRO | NL | ABN AMRO Bank N.V. | 5 | 2021–2025 |
| BNP Paribas | FR | subsidiaries only (BNP Paribas Fortis; BNP Paribas Bank Polska; one unnamed) | 25 | 2020–2025 |
| Société Générale | FR | Société Générale Luxembourg only | 1 | 2023 |
| Crédit Agricole | FR | none found by name | 0 | — |
| Banco Santander | ES | Banco Santander S.A.; Banco Santander Totta | 20 | 2020–2025 |
| Banco Bilbao Vizcaya Argentaria | ES | BBVA | 12 | 2020–2025 |
| CaixaBank | ES | CaixaBank SA | 6 | 2020–2025 |
| Banco de Sabadell | ES | Banco de Sabadell S.A. | 5 | 2020, 2022–2025 (2021 missing) |
| Bankinter | ES | Bankinter S.A. | 6 | 2020–2025 |
| Intesa Sanpaolo | IT | Intesa Sanpaolo SpA | 4 | 2021–2022 only |
| UniCredit | IT | subsidiaries (UniCredit Bank Austria; UniCredit Bank Czech Republic and Slovakia; …) | 22 | 2020–2025 |
| Banco BPM | IT | Banco BPM SpA | 4 | 2021, 2022, 2024, 2025 (2023 missing) |
| BPER | IT | BPER Banca S.p.A. | 3 | 2021, 2024 |
| Mediobanca | IT | Mediobanca International (Luxembourg); Mediobanca | 7 | 2022, 2025 |
| KBC Groep | BE | KBC Groep | 10 | 2021–2025 |
| Nordea | FI | Nordea Bank Abp | 13 | 2020–2025 |
| Danske Bank | DK | Danske Bank A/S | 5 | 2022–2025 |
| Erste Group | AT | Erste Group Bank AG | 7 | 2020–2025 |
| Raiffeisen Bank International | AT | Raiffeisen Bank International AG | 12 | 2020–2025 |
| Swedbank | SE | Swedbank AB | 9 | 2020–2025 |
| Skandinaviska Enskilda Banken | SE | SEB AB | 7 | 2021–2025 |
| Svenska Handelsbanken | SE | Svenska Handelsbanken AB | 6 | 2021–2025 |
| DNB Bank | NO | DNB Bank ASA | 5 | 2021–2025 |
| Piraeus | GR | none found by name | 0 | — |
| Alpha (Bank) | GR | unrelated companies only (e.g. Alphawave IP Group) — Alpha Bank not found | — | — |
| Eurobank | GR | Eurobank Ergasias Services and Holdings; Eurobank (names in Greek) | 9 | 2021–2025 |
| National Bank of Greece | GR | none found by name | 0 | — |
| Powszechna Kasa Oszczędności (PKO BP) | PL | PKO Bank Polski | 3 | 2020–2022 |
| Pekao | PL | none found by name | 0 | — |
| OTP Bank | HU | OTP Bank Nyrt. | 10 | 2021–2025 |
| Komerční banka | CZ | Komerční banka, a.s. | 1 | 2020 |
| Commerzbank | DE | Commerzbank AG (entity listed) | 0 | — |
| Deutsche Bank | DE | Deutsche Bank Trust Company Americas; Deutsche Bank AG | 3 | 2020–2022 (not the parent — see LEI check) |
| AIB Group | IE | AIB Group plc | 4 | 2022, 2024, 2025 |
| Bank of Ireland | IE | Bank of Ireland Group plc; The Governor and Company of the Bank of Ireland | 9 | 2021–2025 |
| HSBC Holdings | GB | HSBC Holdings plc | 5 | 2021–2025 |
| Barclays | GB | Barclays plc; Barclays Bank plc; Barclays Bank UK plc | 11 | 2021–2025 |
| Lloyds Banking Group | GB | Lloyds Banking Group plc | 5 | 2021–2025 |
| NatWest | GB | NatWest Group plc; NatWest Markets plc; NatWest Markets N.V. | 17 | 2021–2025, plus a 2026 period end |
| Standard Chartered | GB | Standard Chartered plc; Standard Chartered Bank | 10 | 2021–2025, plus a 2026 period end |

**Follow-up by LEI** (parent entities; LEIs typed from memory, trusted only where the API returned the expected name):

| Parent | API name returned | Filings | Financial years present |
|---|---|---:|---|
| BNP Paribas SA | BNP PARIBAS | 9 | 2021–2025 |
| Société Générale SA | SOCIETE GENERALE | 4 | 2021–2023, 2025 (2024 missing) |
| Crédit Agricole SA | CREDIT AGRICOLE SA | 6 | 2020–2025 |
| Deutsche Bank AG | DEUTSCHE BANK AKTIENGESELLSCHAFT | 0 | — |
| Commerzbank AG | COMMERZBANK Aktiengesellschaft | 0 | — |
| HSBC Holdings plc | HSBC HOLDINGS PLC | 5 | 2021–2025 |
| Lloyds Banking Group, UniCredit SpA, CaixaBank, Banco BPM | — | — | not checked: the server answered HTTP 429 (too many requests); not retried |

Reading:
- **Well covered:** Dutch, Spanish, Belgian, Austrian, Nordic, Irish and UK banks mostly have every year from
  2020/2021 to 2025.
- **French parents are covered once looked up by LEI.** The name-search failures were a method problem, not
  missing data.
- **Gaps:** Italian banks have missing years (Intesa Sanpaolo only 2021–2022; Banco BPM without 2023); Société
  Générale lacks 2024; Greek (Piraeus, National Bank of Greece, Alpha Bank), Polish (Pekao; PKO BP after 2022) and
  Czech (after 2020) coverage is thin or absent by name.
- **German parents are absent:** Deutsche Bank AG and Commerzbank AG are listed as entities but have no filings.
- **Correction to an earlier draft:** a data provider's description said filings.xbrl.org has no German *or Irish*
  filings. The probe shows the Irish banks are covered; only the German claim held for the banks checked.

A complete panel would need LEI-based lookup, and collection from the national OAMs for the gaps (or ESAP from 2027).

### 3.2 One bank, two years (ING Groep, FY2023 → FY2024, English ESEF reports)
Read in memory from the public xBRL-JSON (≈ 19 MB each); nothing stored.

- 796 and 769 facts; 138 and 141 text blocks (~1.2 million characters each year).
- Largest risk-related blocks: `DisclosureOfFinancialRiskManagementExplanatory` (152,585 → 130,577 characters),
  `DisclosureOfCreditRiskExplanatory` (91,863 → 83,365), `DisclosureOfMarketRiskExplanatory` (48,448 → 36,044),
  `DisclosureOfLiquidityRiskExplanatory` (10,378 → 9,267).
- No text-block concept disappeared between the years (3 were added), so the *location* of risk text is stable.
- A crude exact-sentence comparison of the financial-risk-management note finds 63% of 2023 sentences not repeated
  verbatim in 2024 — mostly rewording and table figures that the crude script flattened into text. This is why the
  project's semantic matcher and table handling (`preprocessing/html_parser.py`) would be needed, not exact matching.
- A genuine removal example: the 2023 sentence that ING "continues to work with the very limited number of clients
  that are yet to complete the USD LIBOR transition" is gone in 2024 — a risk that ended for every bank, i.e. exactly
  the industry-wide removal the peer-context rule is designed to label `contextually_explained`.

## 4. Main obstacles

1. **Statistical power for outcome tests.** ≈ 4–5 transitions per bank (FY2021→FY2025), a few hundred listed
   banks at most, and very few adverse events. Failure prediction is not credible; net-loss prediction is weak.
2. **Coverage gaps.** No filings for the German parents checked (Deutsche Bank, Commerzbank) and missing years
   for several Italian, Greek and Central European banks; OAM-by-OAM collection would be needed until ESAP. Terms of use of each source must be
   checked before bulk collection.
3. **Identification of banks.** Name search returns subsidiaries and misses accented names; a real universe must
   be built from LEIs (EBA transparency-exercise lists, ECB list of supervised entities).
4. **Language.** Non-English reports need a multilingual encoder, validated per language with human labels.
5. **Confounds.** The ECB's 2020 recommendation that banks suspend dividends makes dividend-cut outcomes
   meaningless for 2020; IFRS 9, CRR changes and the end of LIBOR create waves of legitimate edits.
6. **Thin numeric omissions.** Without detailed tagging of note numbers, the XBRL-drop measure that drove the US
   panel tests would mostly track the primary statements.

## 5. Designs ranked by feasibility

1. **Descriptive + design science (feasible now, free).** "What do European banks stop saying in their risk notes?"
   FY2022–FY2025, LEI-defined universe of listed banks in filings.xbrl.org, block-tagged IFRS 7 notes, the existing
   detector with peer context, a frozen blind annotation sample in English reports first. Contribution: validated
   detection outside the US, and evidence on which removals are bank-specific versus industry-wide.
2. **US–EU comparison.** The same pipeline on US Item 1A and EU IFRS 7 notes for 2022–2025: do rules-based and
   principles-based regimes produce different patterns of silence? Descriptive, but a clear research question.
3. **Event-centred analysis.** Disclosure change around common shocks (2022 energy and war shock; 2023 interest-rate
   and bank-run episode): do banks add or drop liquidity and interest-rate-risk text, and is a bank's *removal* of
   such text unusual relative to peers?
4. **Exploratory outcome test.** Continuous outcomes (change in NPL ratio from the EBA transparency exercise;
   CET1 depletion in EBA stress tests) instead of failures; pre-register before looking; expect low power.

## 6. What could be reused

`preprocessing/html_parser.py` (text blocks are XHTML fragments), `semantic_detection/*` (matcher, classifier,
peer context), `silence_index/csi.py`, the evaluation and annotation code. New work: an ESEF ingestion module
(filings.xbrl.org API by LEI, xBRL-JSON text-block extraction, provenance records), an LEI-based bank universe,
multilingual embeddings, and outcome data from EBA files.

## 7. What this check did not do

No bulk download; no terms-of-use review of filings.xbrl.org or the OAMs; only one bank's text examined; no
non-English report examined; no check of UK (UKSEF) reports' risk sections; LEIs used in the follow-up probe were
typed from memory and are only trusted where the API returned the expected entity name.
