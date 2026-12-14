# Data Validation Report

Generated from `results/data_quality/data_quality_summary.json` (script: `scripts/data_quality_report.py`)
on 2026-12-12. Every number below is produced by code; re-run the script to refresh.

## 1. Provenance and integrity
| Check | Result |
|-------|--------|
| Provenance records (URL, SHA-256, retrieval time, local path) | 2,388; 0 with missing fields |
| Pilot documents (10-K primary documents, Exhibit 13, XBRL company facts) | 138 |
| SHA-256 re-verification of every pilot document against its manifest | 0 mismatches |
| Missing local files | 0 |
| Original 10-K filings (pilot) | 105 (8 banks × 12 FY2014–2025; SVB 9 FY2014–2022) |
| 10-K/A amendments | 3 recorded, not compared (D-007) |
| Duplicate original 10-K for the same registrant and fiscal year | 0 |

## 2. Section extraction (Risk Factors / Item 1A)
| Check | Result |
|-------|--------|
| Risk Factors found | 105 / 105 |
| Found in Exhibit 13 (annual report incorporated by reference: Wells Fargo, U.S. Bancorp) | 24 |
| Run-in headings handled (U.S. Bancorp FY2014–2018, 2022) | 6 |
| Section length (characters) | min 49,859 · median 92,628 · max 142,947 |
| Units per filing | min 55 · median 125 · max 312 (total 14,649: 12,330 paragraphs, 2,319 headlines) |
| Recognised end markers | "Item 1B / Unresolved Staff Comments" (57), "Controls and Procedures" (12, Wells Fargo EX-13), "Managing Committee"/"Executive Officers" (12, U.S. Bancorp EX-13), Citigroup "Managing Global Risk" / "Human Capital Resources" / "Sustainability and ESG" headings, Morgan Stanley "MD&A"/"Cybersecurity"/"Selected Financial Data" |
| Boundary spot-check | first and last unit of every section in `results/data_quality/risk_section_boundary_spotcheck.csv` |

**Problems found and fixed during validation** (see git history and `DECISIONS.md`):
1. Source-code line breaks inside HTML were initially treated as paragraph breaks, fragmenting pre-2019
   filings into tens of thousands of pseudo-blocks; fixed by collapsing source newlines.
2. Block elements nested in table cells split table rows; fixed by marking table descendants.
3. U.S. Bancorp's run-in heading ("Risk Factors An investment in the Company…") was missed; fixed.
4. Citigroup FY2020+ sections over-ran into "Human Capital Resources" and "Sustainability and Other ESG
   Matters"; end markers added.
5. Goldman Sachs running page headers were read as category headings; repeated short lines are now
   treated as page furniture.

## 3. Sentences and parsing
- Narrative sentences (whole filings): 428,950, of which 42,523 inside Risk Factors.
- Sentences truncated at 2,000 characters: 34.
- In a random sample of 20 documents (97,966 blocks): 1,990 page-split merges and 2,146 long
  alphabetic table rows treated as narrative (layout tables). These heuristics are documented in
  `src/silence_ai/preprocessing/html_parser.py`.

## 4. XBRL panel (P2) — v3 (after two AI council review rounds)
| Check | Result |
|-------|--------|
| Entities screened / included (bank SIC + GS, MS) | 1,161 / 674 |
| Firm-years (original 10-Ks with XBRL, FY2009–2026) | 6,284 |
| Fiscal period source | SEC submissions `reportDate` 6,277; XBRL `Assets` fallback 7; quarantined 0 |
| Eligible firm-years FY2015–2024 (prior 10-K exists AND own Deposits > 0) | 3,837 (598 firms) |
| Missing rates (eligible): assets / equity / net income / deposits | 0.03% / 0.03% / 0.03% / 0% |
| Missing: loans / dividends per share | 2.2% / 28.6% (many banks pay no common dividend) |
| Implausible values: equity/assets outside [−0.5, 1]; loans/deposits > 3; |ROA| > 0.2; asset growth > 200% | 0 / 0 / 0 / 1 |
| Missing primary outcome (eligible FY2015–2024) | 12.3% |
| Firms with gaps in 10-K XBRL history | 24 |
| XBRL concept drops (v3) | 148,014: 11,300 confirmed renames (7.6%), 12,121 possible renames counted as drops, 17,947 peer-common (rolling 365-day peers), 118,767 idiosyncratic |
| Dividend-cut labels (v3) | 1,749 labels (declared DPS only); 1,741 use the split-adjusted year-t comparative from the t+1 filing; 38 positives (v2: 89, many split artefacts) |

**Attrition audit** (`results/panel/attrition_audit.csv`, from later EDGAR forms of each registrant): of
292 eligible FY2015–2024 firm-years without a next 10-K or failure (plus 181 whose next 10-K does not
tag annual NetIncomeLoss), 142 filed a merger proxy afterwards
(likely acquisition), 136 deregistered (Form 15), 2 delisted (Form 25), 5 had no later filings, 3 have a
later 10-K (gap), 4 other/undetermined. (v1's statement "mostly acquisitions" was unaudited and is
withdrawn.)

**Face validity.** Top confirmed renames match known taxonomy changes (`InterestPaid` → `InterestPaidNet`;
`AvailableForSaleSecurities…` → `DebtSecuritiesAvailableForSale…`; continuing-operations cash-flow totals →
total cash-flow concepts). Peer-common waves include available-for-sale unrealised-loss concepts (FY2013)
and past-due recorded-investment concepts (FY2021, credit-loss standard transition). Peer-common status
is evidence of a common cause, not proof that a removal was legitimate.

**v1 problems found by review (now fixed):** fiscal-year mis-mapping from latest fact end dates; spurious
renames from single coincidental value matches; peer statistics using later-published filings.

## 5. Known data limitations
- First Republic Bank (FDIC filer) absent; Signature Bank likewise.
- SIC codes are current, not historical.
- XBRL company facts exclude company-specific extension elements; a standard concept replaced by an
  extension appears as a drop (classified idiosyncratic unless peers do the same).
- A concept can disappear because its value is zero/nil in a year; this cannot be distinguished from
  omission in company facts.
- Section boundary detection is rule-based; spot checks were done by the AI assistant, not by a human.
