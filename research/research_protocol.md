# SILENCE AI — Research Protocol (pre-registration style)

- **Version:** 1.0 (frozen)
- **Date frozen:** 2026-12-12
- **Frozen by:** Claude Code (AI assistant) on behalf of the independent researcher; must be reviewed
  and countersigned by the researcher (see sign-off at the end). The git commit that adds this
  file is the timestamp evidence of the freeze.
- **State of the data at freezing:** pilot filings downloaded and parsed (105 10-K filings, 9 banks,
  FY2014–FY2025); Risk Factors extraction run; **no omission scores, no outcome variables and no
  model results had been computed** when this protocol was frozen. The XBRL bank panel had only been
  sized (number of entities reporting `us-gaap:Deposits` per year: 487–631); no outcomes were looked at.
- **Change control:** any later change is recorded in `DECISIONS.md` as `PROTOCOL-CHANGE-n` with
  date, reason and whether it was made before or after any test-period outcome was seen.

## 1. Research objectives

O1. Build a transparent, reproducible system that detects when information disclosed in one annual
report (Form 10-K) is absent from the next, and that separates genuine absence from rephrasing,
renaming, relocation, reporting-regime change and extraction failure.

O2. Quantify unusual disclosure omission at firm-year level with an interpretable Corporate Silence
Index (CSI, 0–100) that reports its own uncertainty/coverage.

O3. Test whether omission measures are associated with, and add out-of-sample predictive value for,
subsequent adverse financial outcomes beyond conventional financial ratios.

## 2. Theoretical foundations (to be expanded in `research/literature_review.md`)

- **Information asymmetry** (Akerlof 1970): managers know more than outside investors; disclosure
  reduces asymmetry, so a change in disclosure can be informative.
- **Voluntary / discretionary disclosure theory** (Grossman 1981; Milgrom 1981; Verrecchia 1983;
  Dye 1985): unravelling predicts full disclosure absent costs; with proprietary costs or uncertainty
  about whether the manager is informed, withholding is an equilibrium and non-disclosure is only a
  noisy signal. This motivates treating omission as a *probabilistic signal*, not proof.
- **Signalling theory** (Spence 1973) and **agency theory** (Jensen & Meckling 1976): disclosure
  choices are made by agents whose incentives may differ from those of principals.
- **Mandatory disclosure context:** Item 1A (Risk Factors, Regulation S-K Item 105) is mandatory but
  its content is largely at management's discretion; SEC rule changes (e.g. the 2020 amendments to
  Item 105) and environment changes (LIBOR cessation, COVID-19) create legitimate, industry-wide
  disclosure changes — the reason peer adjustment is required.
- **Prior empirical work** on textual change in 10-Ks (e.g. Brown & Tucker 2011; Cohen, Malloy &
  Nguyen 2020) and on stopping voluntary disclosure (e.g. earnings-guidance cessation) is reviewed in
  Stage 1; the novelty position is in `research/novelty_assessment.md`.

Research philosophy: post-positivist, quantitative, observational. Associations are not interpreted
causally.

## 3. Research questions and hypotheses

RQ: Can AI identify meaningful omissions in corporate financial disclosures, and do these omissions
provide incremental predictive value for future financial risk beyond conventional financial
indicators?

| ID | Hypothesis | Type | Data | Status at freeze |
|----|-----------|------|------|------------------|
| H1 | Unusual (peer-adjusted) disclosure omissions are positively associated with subsequent adverse financial outcomes. | Confirmatory (panel, numerical omissions); exploratory (pilot, text) | P2, P1 | testable |
| H2 | Semantic omission detection outperforms keyword-based detection. | Confirmatory **only once human labels exist** | P1 annotations | blocked on annotation |
| H3 | Peer-adjusted analysis reduces false-positive omission classifications. | Confirmatory once labels exist; descriptive before | P1 | partially testable |
| H4 | The CSI adds incremental out-of-sample predictive value beyond financial ratios. | Confirmatory (CSI-numeric on P2); exploratory (full CSI on P1) | P2, P1 | testable |
| H5 | Persistent omissions are stronger predictors than isolated omissions. | Confirmatory (P2) | P2 | testable |
| H6 | Context-aware classification reduces false positives from legitimate reporting changes. | Confirmatory once labels exist | P1 annotations | blocked on annotation |
| H7 | Combining text and numbers improves omission detection vs either alone. | Exploratory (pilot); detection metrics need labels | P1 | partially testable |

Primary confirmatory tests (family for multiple-testing control, Holm–Bonferroni, α = 0.05,
two-sided): H1-primary, H4-primary, H5-primary as defined in §9.

## 4. Units of analysis

- **Disclosure unit (text):** a Risk Factors paragraph or bold risk-factor headline in filing *t−1*,
  compared against the entire filing *t* (primary 10-K + Exhibit 13).
- **Disclosure unit (numeric):** a `us-gaap` XBRL concept reported (any fact carrying the filing's
  accession number) in 10-K *t−1*, compared against 10-K *t*.
- **Firm-year:** registrant *i*, fiscal year *t* (the fiscal year of the 10-K being scored).

## 5. Samples

**P1 — Pilot (text + numbers).** The 9 SEC-registered organisations of the brief's pilot list
(JPMorgan Chase, Bank of America, Citigroup, Wells Fargo, Goldman Sachs, Morgan Stanley, U.S. Bancorp,
PNC, SVB Financial Group). First Republic Bank is excluded: it filed periodic reports with the FDIC,
not the SEC (EDGAR shows only third-party Schedule 13G filings, verified 2026-12-12). P1 is a
convenience sample selected partly with knowledge of a 2023 failure (SVB); **P1 results are
descriptive/exploratory only** and SVB analyses are labelled retrospective.

**P2 — XBRL bank panel (numbers).** Point-in-time construction without reference to outcomes:
1. For each year *y* in 2014–2024, take all entities in the SEC XBRL frame
   `us-gaap/Deposits/USD/CY{y}Q4I` with value > 0.
2. Keep registrants whose SEC SIC code is 6021, 6022, 6035 or 6036 (commercial banks, savings
   institutions) plus the P1 registrants. (SIC is the current SEC code — a documented limitation.)
3. A firm-year (*i*, *t*) is eligible if registrant *i* filed an original 10-K for fiscal year *t*
   and for fiscal year *t−1* with XBRL facts tagged to each filing's accession number.
4. Robustness subsample: Deposits ≥ USD 1 billion at *t*.
Firms that later fail, merge or deregister remain in the sample for all years they were eligible
(no survivorship filter). Failures are taken from the FDIC failed-bank list and linked by name with
manual verification (each link recorded).

## 6. Variables

### 6.1 Text omission measures (P1)
For each unit *u* of filing *t−1* and the sentence pool of filing *t*:
- sentence-level best match: cosine similarity of Sentence-Transformer embeddings
  (`all-MiniLM-L6-v2`, frozen, pretrained), token-set Jaccard, TF-IDF cosine (IDF fitted on the
  training period only), BM25 (collection statistics of filing *t*, available at time *t*);
- unit-level aggregation: share of the unit's sentences retained (best cosine ≥ τ_ret), mean best
  similarity, location of best matches (inside/outside the new Risk Factors section);
- classes: `unchanged`, `rephrased`, `relocated`, `reduced_detail`, `potential_omission`,
  `contextually_explained` (peer-common drop), `extraction_failure`, `insufficient_evidence`.
  Thresholds start at the values in `configs/default.yaml` and may only be re-tuned on the
  annotation *development* split.
- A unit is `extraction_failure` whenever the Risk Factors section of *t* or *t−1* was not found or
  the narrative text of *t* is implausibly short; such units never count as omissions.

### 6.2 Numeric omission measures (P1, P2)
- `xbrl_drop_rate(i,t)`: share of `us-gaap` concepts reported in 10-K *t−1* not reported in 10-K *t*.
- `xbrl_peer_common_drop`: a dropped concept is *peer-common* if ≥ 50 % of P2 firms that reported it at
  *t−1* also stopped at *t* (taxonomy deprecations and rule changes produce such waves).
- `xbrl_idiosyncratic_drop_rate(i,t)`: drop rate excluding peer-common drops (peer adjustment).
- `xbrl_persistent_drop_rate(i,t)`: share of concepts reported at *t−2*, absent at *t−1* **and** *t*
  (backward-looking persistence; no future data).
- `xbrl_add_rate(i,t)`: share of new concepts (control for taxonomy churn).

### 6.3 Corporate Silence Index
CSI(i,t) = 100 × Σ_k w_k x_k(i,t), w_k ≥ 0, Σ w_k = 1, where each x_k ∈ [0,1] is the empirical CDF
(fitted on training years only) of component *k*. Primary weights: **equal**. Alternatives
(secondary): first principal component loadings (training years, clipped at 0 and renormalised) and
non-negative logistic-regression weights fitted on training years only (P2). Missing components:
weights are renormalised over available components; `csi_coverage` = share of nominal weight
available. If coverage < 0.5 the CSI is not reported (abstention).
- CSI-text (P1) components: potential-omission share, semantic discontinuity (1 − mean best
  similarity), detail reduction (relative shrinkage of the Risk Factors section, floored at 0),
  persistence, peer deviation (firm share minus same-year peer median, floored at 0), XBRL
  idiosyncratic drop rate.
- CSI-numeric (P2) components: idiosyncratic drop rate, persistent drop rate, peer deviation of the
  drop rate.

### 6.4 Outcomes (labels use future data; features never do)
- **Y1 (primary):** adverse outcome in fiscal year *t+1*: the registrant reports annual
  `NetIncomeLoss` < 0 in its 10-K for *t+1* (value as originally reported in that filing), **or** an
  insured depository subsidiary of the registrant appears on the FDIC failed-bank list with a closing
  date within 15 months after the filing date of 10-K *t*.
- **Y2 (secondary):** dividend cut: `CommonStockDividendsPerShareDeclared` for *t+1* below 75 % of *t*
  (only firms with a positive dividend at *t*).
- Missing outcome (no 10-K for *t+1* and no failure): excluded from the primary analysis (censoring is
  reported, with acquisition vs other reasons where determinable). Sensitivity: failures counted even
  without a *t+1* 10-K (already part of Y1).

### 6.5 Conventional financial controls (from 10-K *t*, as reported)
ln(total assets); equity/assets; ROA (net income / assets); loans/deposits; prior-year loss
indicator; asset growth. Missing values: training-set median imputation plus missingness indicators.

## 7. Data collection and preprocessing
Official SEC endpoints only (submissions API, filing indexes, Archives, XBRL companyfacts and frames),
User-Agent declared, ≤ 4 requests/s, caching, retries with exponential backoff, atomic writes, and a
provenance record (URL, accession, CIK, retrieval time, SHA-256) for every file. 10-K/A amendments are
recorded but excluded from comparisons in v1.0 (they are mostly Part III or exhibit-only).

## 8. Annotation methodology (detection ground truth)
- A stratified random sample (seed 20261212) of 400 P1 disclosure-unit comparisons, stratified by
  predicted class, bank and period, is frozen in `data/annotations/annotation_sample_v1.csv` before any
  human labelling. 25 % (dev) may be used to tune thresholds; 75 % (held-out) is used once for
  final detection metrics.
- Labels follow `docs/ANNOTATION_GUIDE.md`. Annotator identity is recorded as a pseudonymous ID.
- Claude-generated labels, if any are produced, are stored as `ai_provisional` and are never
  reported as ground truth. Inter-annotator agreement (Cohen's κ / Krippendorff's α) is reported only
  if at least two independent humans label the same items.

## 9. Statistical methodology and experimental design

**Splits (by fiscal year *t* of the scored filing):** train 2015–2019, validation 2020–2021, test
2022–2024 for P2 outcomes (Y1 for *t* = 2024 uses FY2025 10-Ks, the latest available). Labels for
training years are observable before the validation/test features are produced (no overlapping
outcome windows). All fitted transforms (IDF, CDFs, imputation medians, scalers, weights, model
parameters, thresholds) use training data only; validation is used for model/threshold selection; the
test period is evaluated once.

**H1-primary (P2):** logistic regression of Y1(*t+1*) on `xbrl_idiosyncratic_drop_rate(i,t)`
(standardised) with the §6.5 controls and fiscal-year fixed effects, all eligible firm-years
2015–2024, standard errors clustered by firm. Test: coefficient > 0 reported with two-sided p-value.

**H4-primary (P2):** on the test period, compare model A (controls only) with model B (controls +
CSI-numeric), both L2-logistic regressions fitted on train, regularisation chosen on validation.
Metric: ROC-AUC difference, 95 % CI and p-value from a firm-clustered paired bootstrap (2,000
resamples). Secondary metrics: PR-AUC, Brier score, calibration.

**H5-primary (P2):** in the H1 model, add both `isolated_drop_rate` (drops at *t* not dropped
persistently) and `xbrl_persistent_drop_rate`; test whether the persistent coefficient exceeds the
isolated one (Wald test of equality, clustered SE).

**Exploratory analyses:** gradient boosting and a PyTorch MLP on the same features (does
non-linearity help?), CSI weight alternatives, P1 text-omission descriptive analysis, SVB
retrospective case study versus peers, semi-synthetic deletion/relocation benchmark (clearly
labelled, built by mechanically deleting or moving real paragraphs; never mixed with primary results),
ablations (§10 of the brief).

**Effect sizes:** odds ratios per SD with 95 % CI; AUC differences with CI.

## 10. Validation framework and leakage controls
Chronological splits; firm-clustered inference; point-in-time XBRL facts (only facts carrying the
filing's own accession number); outcome values from the *t+1* filing as originally reported; peer
statistics at *t* use only filings for *t* and *t−1*; automated leakage tests in `tests/`.

## 11. Ethical considerations
Public regulatory data only; no personal data processing beyond names of executives that appear
incidentally in filings (not analysed). Outputs are investigative signals, never allegations; every
alert lists alternative explanations. AI assistance is disclosed.

## 12. Limitations known at freeze
Small P1; P1 selected with hindsight; current-SIC classification; net loss is a coarse proxy for
distress; bank failures among SEC registrants are very rare (supervised failure prediction is not
credible); detection metrics depend on future human annotation; single pretrained embedding model;
English-language US filings only.

## 13. Reproducibility
`uv.lock`, configs, seeds, manifests with SHA-256, Makefile targets, experiment registry.

## Sign-off
- Frozen by Claude Code: 2026-12-12.
- Researcher review: ☐ reviewed ☐ agreed / changes requested — *to be completed by the researcher*.

---
## Errata and post-freeze changes (appended 2026-12-12; the frozen text above is unchanged)
1. §9 states that training labels are observable before validation/test features and that outcome
   windows do not overlap. In the v1 implementation this was not fully true: the 15-month failure
   window could exceed the next filing (SVB's failure entered both FY2021 and FY2022 labels) and some
   validation labels became observable after the first test-period filing. Corrected in v2
   (DECISIONS.md PROTOCOL-CHANGE-3).
2. Other post-freeze corrections (fiscal periods, NetIncomeLoss-only outcome, filing-time peers, strict
   renames, persistence definition for H5, label-independent CSI population, point-in-time eligibility,
   detector fixes, added robustness analyses) are listed as PROTOCOL-CHANGE-1 … 10 in DECISIONS.md.
   All were made after v1 test results were seen, following an AI council review; v1 results are kept.
