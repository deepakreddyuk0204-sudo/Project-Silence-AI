# SILENCE AI — What Do Banks Stop Saying?

**Semantic Intelligence for Latent Evidence and Non-disclosure in Corporate Environments**

Final project report · version 1.0 · 14 December 2026

**Deepak Reddy** · independent researcher

Independent research project; not affiliated with or endorsed by any university; not peer reviewed. Every number
in this report is read from the project's generated outputs (`results/`, `experiments/registry.jsonl`).

---

## Abstract

Most computational disclosure research measures what companies say. SILENCE AI studies what they stop saying. The
system compares each annual report (Form 10-K) of a US banking organisation with the previous year's report and
classifies what happened to every previously disclosed Risk Factors passage — unchanged, rephrased, relocated,
reduced in detail, potential omission, explained by an industry-wide change, insufficient evidence, or extraction
failure. It also measures numerical omissions as discontinued XBRL items, adjusted for renamed items and
industry-wide reporting waves, and combines the components into an interpretable Corporate Silence Index (CSI).
Using 105 10-Ks of nine large banking organisations and XBRL data for 674 bank registrants (3,837 eligible
firm-years, FY2015–2024), pre-registered hypotheses that unusual omissions predict next-year losses or failures
beyond financial ratios were tested. After two rounds of independent review that corrected implementation errors,
none of the confirmatory hypotheses is supported: firm-specific XBRL omissions are not associated with adverse
outcomes (odds ratio per standard deviation 1.05, 95% CI 0.86–1.29) and the CSI adds no out-of-sample predictive
value (test ROC-AUC difference +0.002, 95% CI −0.008 to +0.012). A retrospective case study of SVB Financial Group
finds no distinctive omission signal before its 2023 failure. Detection accuracy against human judgement has not
yet been measured; a frozen, blind annotation sample is ready for that purpose. A feasibility check shows that the
detector can be applied to European banks' tagged risk notes from financial year 2022, but the US outcome test
cannot be credibly replicated in Europe yet. The contribution is a transparent, explainable framework and an
honest negative result.

## Contents

1. Research question and motivation
2. Background and research gap
3. Data
4. System design
5. Methods
6. Results
7. Validation and research integrity
8. European extension: feasibility
9. Discussion
10. Limitations
11. Contributions
12. Future research
13. Reproducibility and deliverables

Acknowledgement · References

---

## 1. Research question and motivation

**Can artificial intelligence identify meaningful omissions in corporate financial disclosures, and do these
omissions provide incremental predictive value for future financial risk beyond conventional financial
indicators?**

Banks describe their material risks every year. When a risk that was described last year is no longer described,
there are many possible reasons: the risk ended (LIBOR was replaced), it was reworded or moved to another section,
the whole industry dropped it after a rule change, or the bank chose to say less. Only the last is "silence" in an
interesting sense, and even then it is an investigative signal, never evidence of misconduct. SILENCE AI is built
to separate these cases with evidence, and then to test whether unusual silence carries information about later
financial difficulty.

Hypotheses (pre-registered in `research/research_protocol.md` before outcomes were examined):

| ID | Hypothesis | Status |
|---|---|---|
| H1 | Firm-specific omissions are associated with next-year adverse outcomes, controlling for financial ratios | tested — not supported |
| H2 | The semantic detector identifies omissions more accurately than lexical baselines (human labels) | awaiting annotation |
| H3 | Peer context reduces false omission flags (human labels) | awaiting annotation |
| H4 | Adding the CSI to financial ratios improves out-of-sample prediction | tested — not supported |
| H5 | Persistent omissions are stronger predictors than new ones | tested — not supported |
| H6 | Abstention improves precision on the flagged cases (human labels) | awaiting annotation |
| H7 | Combining text and numeric omissions improves detection | not testable with unit-level labels |

## 2. Background and research gap

**Disclosure theory.** If disclosure is costless and verifiable, investors read silence as bad news and firms are
pushed to disclose (Grossman, 1981; Milgrom, 1981). With disclosure costs (Verrecchia, 1983) or uncertainty about
whether the manager has information (Dye, 1985; Jung & Kwon, 1988), partial disclosure is an equilibrium and
silence becomes a noisy signal. Disclosure reduces information asymmetry (Healy & Palepu, 2001); managers may
delay bad news (Kothari, Shu & Wysocki, 2009); and firms sometimes stop a disclosure practice altogether, as when
they end earnings guidance (Chen, Matsumoto & Rajgopal, 2011).

**Text change in annual reports.** Year-over-year modifications of 10-K text are informative (Brown & Tucker, 2011;
Cohen, Malloy & Nguyen, 2020). Risk-factor disclosures are informative (Campbell et al., 2013), more so when
specific (Hope, Hu & Lu, 2016), and changes in them carry market information (Beatty, Cheng & Zhang, 2019; Lyle,
Riedl & Siano, 2023). 10-K text has grown longer and more boilerplate over time (Dyer, Lang & Stice-Lawrence,
2017). For banks, emerging risks in text predict trouble (Hanley & Hoberg, 2019), and conference-call non-answers
are a related form of silence (Gow, Larcker & Zakolyukina, 2021).

**Omission detection.** Detecting omitted risk factors with neural methods and peer comparison has been proposed
(Masson & Montariol, 2020). SILENCE AI is therefore *not* the first omission detector.

**Distress prediction.** Accounting ratios have predicted failure for decades (Altman, 1968; Ohlson, 1980;
Shumway, 2001); for US banks, capital, asset quality and earnings explain failures (Cole & White, 2011). Any new
signal must beat these.

**The gap addressed.** (1) An explainable, abstaining classification that keeps rewording, relocation, renamed
items, industry-wide changes and parsing failures out of the "omission" class, comparing each bank with its *own*
previous filing and searching the whole later filing; (2) a measure of discontinued XBRL items adjusted for renames
and filing-time industry waves; and (3) a pre-registered, leakage-controlled test of incremental predictive value,
reported in full including the negative result. The literature review covers 95 references, each verified against
Crossref, arXiv or the ACL Anthology (`research/literature_matrix.csv`).

## 3. Data

All data come from official public sources: SEC EDGAR (submissions API, filing indexes, Archives, XBRL company
facts and frames) and the FDIC BankFind Suite API. Every file has a provenance record — URL, accession number, CIK,
filing date, retrieval time and SHA-256 checksum (2,709 records, none with missing fields).

| Dataset | Content | Size |
|---|---|---|
| Pilot (full text) | JPMorgan Chase, Bank of America, Citigroup, Wells Fargo, Goldman Sachs, Morgan Stanley, U.S. Bancorp, PNC, SVB Financial Group; FY2014–2025 | 105 original 10-Ks (+24 Exhibit 13 annual reports; 3 amendments recorded, not compared); Risk Factors found in 105/105; 14,649 passages; 428,950 sentences; 13,218 year-to-year passage comparisons across 96 consecutive pairs |
| Panel (XBRL) | Bank registrants identified from SEC XBRL deposit data | 1,161 entities screened; 674 included; 6,284 annual filings; 3,837 eligible firm-years FY2015–2024 (598 banks) |
| Discontinued XBRL items | Concepts reported in one annual filing but not the next | 148,014 drops: 11,300 renamed; 17,947 industry-wide (peer-common); 118,767 firm-specific |
| Outcomes | Next-year net loss (NetIncomeLoss < 0) or bank failure (FDIC) within the next filing window; secondary: declared dividend cut > 25% (split-adjusted) | 63 FDIC failures 2014–2026, of which 3 linked to SEC registrants (SVB Financial Group, Republic First Bancorp, First NBC Bank Holding) |

First Republic Bank could not be included: it filed its reports with the FDIC, not the SEC. The pilot was chosen
knowing that SVB failed, so it is used descriptively only; inference relies on the panel.

## 4. System design

```
SEC EDGAR filings (10-K, Exhibit 13, XBRL)
  → HTML parser (hidden XBRL removed, tables and page breaks handled)
  → Risk Factors locator (10-K Item 1A or Exhibit 13)
  → Corporate Memory: passages and sentences per filing
  → Semantic Omission Detector (frozen sentence encoder) + lexical baselines (keyword, Jaccard, TF-IDF, BM25)
  → Peer Disclosure Intelligence (rolling 365-day window of other banks' prior filings)
  → XBRL omissions (strict renames, peer-common drops, firm-specific drops)
  → Corporate Silence Index (training-period percentiles, coverage, abstention)
  → Temporal Risk Intelligence (logistic regression, gradient boosting, neural network)
  → Explainability: evidence cards and exact index decompositions
  → FastAPI service, web interface and blind annotation tool
```

The six engines: **Corporate Memory** (what each bank said each year), **Semantic Omission Detector** (what
happened to each earlier passage), **Peer Disclosure Intelligence** (what other banks did at the same time),
**Corporate Silence Index** (how unusual the bank's omissions are), **Temporal Risk Intelligence** (whether that
predicts outcomes), and **Explainability** (why each result came out as it did, with links to the SEC documents).

![Research dashboard: index trajectories for the nine pilot banks](../docs/screenshots/dashboard.jpg)

## 5. Methods

**5.1 Detection.** Every sentence of a bank's earlier Risk Factors passage is compared with every narrative
sentence of the *whole* later filing using a frozen, pretrained sentence encoder (all-MiniLM-L6-v2, revision
pinned; nothing is fine-tuned). A sentence counts as retained at cosine similarity ≥ 0.80. A passage is classified
into eight classes: *unchanged*, *rephrased*, *relocated* (retained text found mainly outside Risk Factors),
*reduced detail* (30–80% of its text retained), *potential omission* (little retained and best similarity below
0.62), *contextually explained*, *insufficient evidence* (an abstention band of 0.62–0.68), and *extraction
failure*, which can never become an omission. Thresholds were committed at the protocol freeze, before outcomes
were seen.

**5.2 Peer context.** For each potential omission, the detector looks at other banks whose year-to-year comparisons
were filed in the previous 365 days (information public at the time). If at least two of those banks had a similar
passage and at least half of them also dropped it, the omission becomes *contextually explained* — an
industry-wide removal. Peers with extraction failures or abstentions are excluded, and the label before this step
is kept for audit.

**5.3 XBRL omissions.** For each annual filing, the set of concepts the filing itself reported is compared with
the previous filing's set. A dropped concept is a **rename** if a new concept carries the same USD value for the
identical period (|value| ≥ 100,000), one-to-one, with name-token similarity ≥ 0.60; it is **peer-common** if at
least half of at least three eligible peers that reported it dropped it in the previous 365 days; otherwise it is
**firm-specific**. Persistent drops (concepts not restored in later years) are measured separately.

**5.4 Corporate Silence Index.** CSI = 100 × weighted mean of the components' percentiles in the training-period
distribution (mid-rank ties). Weights are equal in the primary specification (PCA and learned weights are
sensitivities). The index reports its coverage and abstains when coverage is below 0.5; it decomposes exactly into
per-component points. The pilot index uses six text and XBRL components; the panel index uses three XBRL
components (firm-specific drop rate, persistent drop rate, peer deviation).

**5.5 Outcomes and splits.** Y1 = next-year net loss or FDIC failure before the next 10-K (truncated at 15 months);
Y2 = declared dividend per share cut by more than 25%, measured against the split-adjusted comparative in the next
filing. Splits use filing dates with label maturity: **train** = filed and labelled before 2021-01-01 (1,441
firm-years, 49 events); **validation** = filed 2021–2022 and labelled before 2023 (332, 4 events); **test** =
filed from 2023-01-01, FY ≤ 2024 (928, 67 events). All fitted quantities (scalers, percentiles, IDF weights) use
training data only.

**5.6 Models and statistics.** Controls: log assets, equity/assets, return on assets, loans/deposits, a loss in the
current year, asset growth and a history indicator (with missing-value indicators). Models: L2-regularised logistic
regression (15 specifications; regularisation chosen on validation), histogram gradient boosting, and a small
neural network (two hidden layers of 16 and 8 units; 353 or 417 parameters) trained from scratch with early
stopping. H1 and H5 use a logistic regression with year fixed effects and bank-clustered standard errors on the full
association sample (3,364 firm-years, 537 banks); H4 uses a bank-clustered paired bootstrap of the test ROC-AUC
difference (2,000 resamples). Holm's correction is applied across H1, H4 and H5.

**5.7 Human validation design.** A frozen, stratified, blind sample of 400 passages (100 development, 300
held-out) with a written annotation guide; design weights (1 / inclusion probability) for corpus-level estimates;
Cohen's κ for agreement and McNemar's test for paired detector comparisons. Labels produced by any AI system are
never stored as human annotations.

## 6. Results

### 6.1 What happened to 13,218 risk-factor passages

| Classification | Passages | Share |
|---|---:|---:|
| Unchanged | 8,052 | 60.9% |
| Rephrased | 3,574 | 27.0% |
| Reduced detail | 1,254 | 9.5% |
| Insufficient evidence (abstained) | 152 | 1.1% |
| Potential omission | 116 | 0.9% |
| Relocated | 63 | 0.5% |
| Contextually explained (industry-wide) | 7 | 0.1% |

These are detector outputs, not yet validated against human judgement.

### 6.2 Semi-synthetic benchmark (exploratory)

Real paragraphs were mechanically deleted (or moved) and the detectors were asked to find them.

| Method | Deleted → omission | Deleted → omission or reduced detail | Untouched → omission |
|---|---:|---:|---:|
| Semantic detector | 0.06 | 0.72 | 0.00 |
| Keyword | 0.13 | 0.24 | 0.00 |
| Jaccard | 0.89 | 0.99 | 0.00 |
| TF-IDF | 0.94 | 0.99 | 0.00 |
| BM25 | 0.79 | 0.96 | 0.01 |

The semantic detector detected 92% of relocations and abstained on 23% of deletions. It is conservative: similar
bank boilerplate often remains elsewhere, so a deletion looks like reduced detail. The benchmark contains no
reworded text, so it cannot measure how often lexical methods would mistake rewording for omission; that needs the
human annotation.

### 6.3 Confirmatory hypotheses (primary outcome Y1)

| Hypothesis | Test | Result | Verdict |
|---|---|---|---|
| H1 association | clustered logit, year fixed effects, controls (n = 3,364; 537 banks) | odds ratio per training SD 1.05 (95% CI 0.86–1.29), p = 0.61 | not supported |
| H4 prediction | test ROC-AUC, controls vs controls + CSI (928 firm-years, 67 events) | 0.851 → 0.853; ΔAUC +0.002 (95% CI −0.008 to +0.012), p = 0.70 | not supported |
| H5 persistence | Wald test, persistent vs new firm-specific drops | β 0.162 vs 0.114; difference p = 0.75 | not supported |

Holm-adjusted p = 1.0 for all three. The upper confidence bound for H4 means a gain larger than about one hundredth
of AUC is implausible for this outcome and sample.

### 6.4 Model comparison (test period)

| Model | Test ROC-AUC | Test PR-AUC | Brier |
|---|---:|---:|---:|
| Ratios only (logistic) | 0.851 | 0.397 | 0.058 |
| Ratios + CSI (equal weights) | 0.853 | 0.387 | 0.058 |
| Ratios + CSI (PCA weights) | 0.852 | 0.389 | 0.058 |
| Ratios + CSI (learned weights) | 0.860 | 0.381 | 0.067 |
| Ratios + omission components | 0.850 | 0.374 | 0.058 |
| CSI only | 0.549 | 0.093 | 0.068 |
| Placebo: ratios + XBRL *addition* rate | 0.860 | 0.373 | 0.067 |
| Gradient boosting, ratios | 0.777 | 0.321 | 0.061 |
| Gradient boosting + omissions | 0.791 | 0.308 | 0.062 |
| Neural network, ratios | 0.777 | 0.344 | 0.106 |
| Neural network + omissions | 0.826 | 0.363 | 0.102 |

The learned-weight CSI reaches the same test AUC as the placebo (0.860) and its own bootstrap difference is not
significant (p = 0.24). The neural network with omission components beats the neural network on ratios alone
(ΔAUC +0.048, p = 0.001, exploratory), but both are below plain logistic regression on ratios — this reflects
instability with about 50 training events, not incremental value.

![Test-period ROC and calibration curves](../results/figures/panel_roc_calibration_y1_adverse.png)

### 6.5 Robustness and secondary outcomes

- Banks with deposits of at least $1bn: H1 p = 0.81; H4 p = 0.47.
- Alternative weightings, ties rule, fixed regularisation (no validation labels) and filing-lag controls: all null.
- Alternative net-income concepts for Y1: null.
- Secondary outcome Y2 (dividend cuts, split-adjusted; 9 test events): H1 p = 0.27; H4 p = 0.19.

### 6.6 Case study: SVB Financial Group (retrospective, descriptive)

SVB filed its FY2022 10-K on 24 February 2023; Silicon Valley Bank was closed on 10 March 2023. Comparing FY2021
with FY2022, 171 earlier passages were classified as 123 unchanged, 36 rephrased, 11 reduced detail and 1 potential
omission. SVB **added** 19 passages, 9 of them on market and liquidity risk (rising interest rates, liquidity, the LIBOR
transition, market instability and recession risk). Its FY2022 CSI was 54.1, sixth of nine banks (median of the nine: 61.5); 19 XBRL items were dropped
(16 firm-specific, 3 industry-wide). SVB did not go silent before it failed; the problem was not omission.

![Model explainability: SVB FY2022 index decomposed into component points](../docs/screenshots/explainability.jpg)

### 6.7 Detection accuracy

H2, H3 and H6 require human labels. The evaluation code is complete and tested; the frozen 400-passage sample awaits
annotation. No accuracy figure is claimed.

## 7. Validation and research integrity

- **Pre-registration.** The protocol was frozen before outcomes were examined; every later change is recorded with
  its reason (`DECISIONS.md`, PROTOCOL-CHANGE-1 to 16) and every superseded result is preserved
  (`results/*_superseded/`).
- **Independent review.** Two rounds of independent AI-based review found real errors in earlier versions: fiscal
  years mapped from fact dates instead of the SEC report date; a bank failure counted in two splits; peer
  comparisons that used filings published later; coincidental "renames"; validation purging that shrank the
  association sample; and dividend cuts that were really stock splits. Each was verified, corrected and
  documented. The headline conclusion did not change.
- **Tests.** 54 automated tests pass, including integrity tests: checksums match manifests; extraction failures are
  never labelled omissions; TF-IDF is fitted on training years only; labels are observed after the feature filing;
  peers use only prior filings; the annotation sample is frozen and blind. A dependency audit found no known
  vulnerabilities.
- **Language.** An omission is an investigative signal; no output implies intent, fraud or deception, and every
  flag lists alternative explanations.

## 8. European extension: feasibility

A separate check (`research/european_extension_feasibility.md`) asked whether the study could be extended to
European banks using ESEF annual reports.

- **Detection is feasible from financial year 2022.** ESEF requires block tagging of the notes to IFRS financial
  statements from that year, so risk notes can be located by tag. In ING Groep's FY2023 and FY2024 reports every
  risk text block kept its tag; the financial-risk-management note alone runs to 130,000–150,000 characters a year.
  A sentence about clients yet to complete the USD LIBOR transition disappears in FY2024 — an industry-wide removal
  of the kind the peer-context rule is designed to explain.
- **Free data are partial.** The filings.xbrl.org repository (27,839 filings) covers Dutch, Spanish, Belgian,
  Austrian, Nordic, Irish and UK banks well; French parents are found by LEI; German parents (Deutsche Bank,
  Commerzbank) have no filings there; Italian, Greek, Polish and Czech coverage has gaps. The EU's single access
  point (ESAP) must go live by 10 July 2027.
- **The outcome test cannot be replicated credibly yet.** ESEF starts in FY2020/2021 (about 4–5 year-to-year
  transitions per bank), and almost no listed EU bank failed in that window (Single Resolution Board cases since
  2017 are mostly unlisted banks).
- **Most promising designs:** a descriptive, human-validated study of what European banks remove from their risk
  notes, and a US–EU comparison of disclosure change under a rules-based (Item 105) versus a principles-based
  (IFRS 7) regime.

## 9. Discussion

Why might omissions not predict losses? Bank risk disclosures are standardised, legally reviewed and dominated by
reporting changes, consolidation and regulatory waves; most removals are mundane. One-year accounting losses are a
coarse proxy for distress, and true failures among SEC registrants are too rare for supervised prediction. The
financial-ratio baseline is strong (test AUC 0.851). A small effect cannot be ruled out, but a large one can.

The detection results show that most year-to-year change is rewording (27% of passages) rather than removal
(0.9%). A system that equates "text that changed" with "text that was withheld" would therefore produce many false
alarms; explaining changes before flagging them is the core design principle.

## 10. Limitations

- No human ground truth yet for detection accuracy.
- The nine-bank pilot was selected with hindsight.
- Net loss is a coarse distress proxy; only three linked failures; four validation events.
- Current rather than historical industry codes; observational associations only.
- One general-purpose encoder (256-word-piece limit); rule-based section extraction; no entailment check.
- Later analysis versions were run after earlier results were seen; all versions are kept.
- Literature coverage is incomplete (Google Scholar, SSRN, IEEE, ACM and patent databases not searched
  systematically).

Full list: `docs/KNOWN_LIMITATIONS.md`.

## 11. Contributions

1. An explainable, abstaining classification of what happened to each previously disclosed passage, with
   relocation, industry-wide change and extraction failure kept apart from omission.
2. An adjusted measure of discontinued XBRL items (strict value-continuity renames; filing-time peer waves).
3. A pre-registered, chronologically split test showing no incremental predictive value of omissions for US bank
   adverse outcomes — a credible negative result.
4. Open, reproducible tooling: data provenance, a web interface with evidence cards, a frozen annotation design, and
   a feasibility map for a European extension.

## 12. Future research

Human-validated detection metrics and threshold calibration on the development split; entailment (NLI) checks of
whether later text still supports earlier statements; financial-domain and multilingual encoders; market-based
outcomes; regulatory call-report data for bank subsidiaries; survival models for rare failures; combining filing
omissions with conference-call non-answers; and the European study outlined in Section 8.

## 13. Reproducibility and deliverables

`make setup && make test && make reproduce` rebuilds the pipeline from public data (about 1.5 hours and 4 GB on an
Apple M4 Pro); `make api` starts the web interface at http://127.0.0.1:8000; `make portfolio` rebuilds the
showcase page. Python 3.13 with locked dependencies (`uv.lock`); seeds in `configs/default.yaml`.

| Deliverable | Location |
|---|---|
| Source code (Python package, scripts, API, web interface, tests) | `src/silence_ai/`, `scripts/`, `backend/`, `frontend/`, `tests/` |
| Research protocol, literature review, novelty assessment | `research/` |
| Working paper (LaTeX, with generated tables and figures) | `paper/main.tex` |
| Results, figures and experiment registry | `results/`, `experiments/registry.jsonl` |
| Data provenance and manifests | `data/metadata/` |
| Methodology, data dictionary, dataset card, security and quality reports, AI-assistance disclosure | `docs/` |
| Portfolio site | `portfolio/` |
| European extension feasibility note | `research/european_extension_feasibility.md` |
| Requirement-by-requirement status | `FINAL_PROJECT_REPORT.md` |

---

## Acknowledgement

The software, data processing, analyses and first drafts of the documents were produced by an AI coding assistant
under the author's direction; the author defined the research question and the specification. Two rounds of
independent AI-based review checked the work. No language model produced any label, score or result in the
pipeline. Details are in `docs/AI_ASSISTANCE_DISCLOSURE.md`.

## References

All references were verified against Crossref, arXiv or the ACL Anthology (`research/references.bib`).

- Altman, E. I. (1968). Financial ratios, discriminant analysis and the prediction of corporate bankruptcy. *The Journal of Finance*. https://doi.org/10.1111/j.1540-6261.1968.tb00843.x
- Beatty, A., Cheng, L., & Zhang, H. (2019). Are risk factor disclosures still relevant? Evidence from market reactions to risk factor disclosures before and after the financial crisis. *Contemporary Accounting Research*. https://doi.org/10.1111/1911-3846.12444
- Brown, S. V., & Tucker, J. W. (2011). Large-sample evidence on firms' year-over-year MD&A modifications. *Journal of Accounting Research*. https://doi.org/10.1111/j.1475-679x.2010.00396.x
- Campbell, J. L., Chen, H., Dhaliwal, D. S., Lu, H., & Steele, L. B. (2013). The information content of mandatory risk factor disclosures in corporate filings. *Review of Accounting Studies*. https://doi.org/10.1007/s11142-013-9258-3
- Chen, S., Matsumoto, D., & Rajgopal, S. (2011). Is silence golden? An empirical analysis of firms that stop giving quarterly earnings guidance. *Journal of Accounting and Economics*. https://doi.org/10.1016/j.jacceco.2010.10.006
- Cohen, L., Malloy, C., & Nguyen, Q. (2020). Lazy prices. *The Journal of Finance*. https://doi.org/10.1111/jofi.12885
- Cole, R. A., & White, L. J. (2011). Déjà vu all over again: The causes of U.S. commercial bank failures this time around. *Journal of Financial Services Research*. https://doi.org/10.1007/s10693-011-0116-9
- Dye, R. A. (1985). Disclosure of nonproprietary information. *Journal of Accounting Research*. https://doi.org/10.2307/2490910
- Dyer, T., Lang, M., & Stice-Lawrence, L. (2017). The evolution of 10-K textual disclosure: Evidence from Latent Dirichlet Allocation. *Journal of Accounting and Economics*. https://doi.org/10.1016/j.jacceco.2017.07.002
- Gow, I. D., Larcker, D. F., & Zakolyukina, A. A. (2021). Non-answers during conference calls. *Journal of Accounting Research*. https://doi.org/10.1111/1475-679x.12371
- Grossman, S. J. (1981). The informational role of warranties and private disclosure about product quality. *The Journal of Law and Economics*. https://doi.org/10.1086/466995
- Hanley, K. W., & Hoberg, G. (2019). Dynamic interpretation of emerging risks in the financial sector. *The Review of Financial Studies*. https://doi.org/10.1093/rfs/hhz023
- Healy, P. M., & Palepu, K. G. (2001). Information asymmetry, corporate disclosure, and the capital markets: A review of the empirical disclosure literature. *Journal of Accounting and Economics*. https://doi.org/10.1016/s0165-4101(01)00018-0
- Hope, O.-K., Hu, D., & Lu, H. (2016). The benefits of specific risk-factor disclosures. *Review of Accounting Studies*. https://doi.org/10.1007/s11142-016-9371-1
- Jung, W.-O., & Kwon, Y. K. (1988). Disclosure when the market is unsure of information endowment of managers. *Journal of Accounting Research*. https://doi.org/10.2307/2491118
- Kothari, S. P., Shu, S., & Wysocki, P. D. (2009). Do managers withhold bad news? *Journal of Accounting Research*. https://doi.org/10.1111/j.1475-679x.2008.00318.x
- Lyle, M. R., Riedl, E. J., & Siano, F. (2023). Changes in risk factor disclosures and the variance risk premium. *The Accounting Review*. https://doi.org/10.2308/tar-2021-0174
- Masson, C., & Montariol, S. (2020). Detecting omissions of risk factors in company annual reports. *Proceedings of the Second Workshop on Financial Technology and Natural Language Processing (FinNLP)*, 15–21. https://aclanthology.org/2020.finnlp-1.3/
- Milgrom, P. R. (1981). Good news and bad news: Representation theorems and applications. *The Bell Journal of Economics*. https://doi.org/10.2307/3003562
- Ohlson, J. A. (1980). Financial ratios and the probabilistic prediction of bankruptcy. *Journal of Accounting Research*. https://doi.org/10.2307/2490395
- Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. *Proceedings of EMNLP-IJCNLP 2019*. https://doi.org/10.18653/v1/d19-1410
- Shumway, T. (2001). Forecasting bankruptcy more accurately: A simple hazard model. *The Journal of Business*. https://doi.org/10.1086/209665
- Verrecchia, R. E. (1983). Discretionary disclosure. *Journal of Accounting and Economics*. https://doi.org/10.1016/0165-4101(83)90011-3
- Wang, W., Wei, F., Dong, L., Bao, H., Yang, N., & Zhou, M. (2020). MiniLM: Deep self-attention distillation for task-agnostic compression of pre-trained transformers. arXiv:2002.10957. https://arxiv.org/abs/2002.10957
