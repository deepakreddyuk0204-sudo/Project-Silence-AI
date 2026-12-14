# Prior-Art Analysis

Date: 2026-12-12. Scope: the works closest to SILENCE AI found by the search in
`systematic_search_protocol.md` (which has documented coverage gaps). Summaries rest on abstracts or
the parts of papers that were read (see `summary_basis` in `literature_matrix.csv`).

## 1. The closest prior work

| Work | What it does | Overlap with SILENCE AI | What SILENCE AI does differently |
|------|--------------|-------------------------|----------------------------------|
| Masson & Montariol (2020), FinNLP [`masson2020`] | Defines a task of **detecting omitted risk factors** in (French/European) annual reports: neural risk-sentence extraction, clustering of risk types, comparison with the risk distribution of same-sector/same-year reports, synthetic omissions for evaluation. | Very high on the core idea: an NLP system to detect omitted risk factors, peer comparison, synthetic-omission evaluation. | Within-firm **temporal** comparison (a firm vs its own prior filing), search of the **whole** later filing for relocated text, explicit separation of rephrasing / relocation / extraction failure / abstention, XBRL numeric omissions with rename and peer-common adjustment, and a pre-registered test of predictive value for adverse outcomes (US banks). |
| Lyle, Riedl & Siano (2023), TAR [`lyle2023`] | Identifies risk-factor **headings** in 10-Ks and uses string similarity between adjoining years to measure **additions and removals** of individual risk factors; relates them to the variance risk premium. | High: year-over-year removal of individual risk factors from Item 1A. | Content-level semantic matching (not only headings), relocation search, abstention and extraction-failure handling, XBRL omissions, distress outcomes rather than option-implied uncertainty. |
| Beatty, Cheng & Zhang (2019), CAR [`beatty2019`] | Market reactions to risk factor disclosures before/after the financial crisis, distinguishing **new, discontinued and continuing** risk factors. | Medium-high: "discontinued" risk factors as a category. | Automated omission taxonomy and explainable evidence; bank focus; distress outcomes. |
| Depoers & Jeanjean (2012), EAR [`withholding2012`] | Determinants of firms' decisions to **stop disclosing** previously disclosed quantitative items in annual reports (French firms). | High conceptually: stopping disclosure of items a firm used to disclose. | Automated (NLP + XBRL) rather than manual item coding; US banks; outcome prediction. |
| Brown & Tucker (2011), JAR [`brown2011`]; Cohen, Malloy & Nguyen (2020), JF [`cohen2020`] | Similarity between consecutive MD&As / 10-Ks; textual **change** predicts returns ("Lazy Prices"). | Methodological ancestor: compare a firm's text with its previous year's text. | Isolates *removals* and explains them; unit-level classes; abstention; XBRL; distress outcome. |
| Hanley & Hoberg (2019), RFS [`hanley2019`] | Dynamic text-based detection of **emerging** risks in banks; exposures predict returns and bank failures. | Bank text predicting failure. | Focus on what disappears rather than what emerges. |
| Gandhi, Loughran & McDonald (2019), JBF [`gandhi2019`] | Annual-report sentiment as a proxy for **bank distress** (delisting, dividend omission, losses). | Bank 10-K text and distress outcomes (incl. dividend outcomes). | Omission signals instead of sentiment. |
| Gow, Larcker & Zakolyukina (2021), JAR [`gow2021`] | Linguistic measure of **non-answers** in conference calls. | Measuring "silence" with NLP. | Filings across years, not answers within a call. |
| Chen, Matsumoto & Rajgopal (2011), JAE; Houston, Lev & Tucker (2010), CAR [`chen2011`, `houston2010`] | Firms that **stop** quarterly earnings guidance; causes and consequences. | Disclosure cessation as a signal. | Mandatory 10-K content and XBRL rather than voluntary guidance. |
| Chin, Liu & Moffitt (2026), CAR [`prominence2026`] | Ordering/**prominence** of risk factors predicts adverse outcomes. | Item 1A structure as a predictive signal. | Omission rather than ordering. |

## 2. Classes of methods already established

- Year-over-year textual similarity of filings (document level): established (Brown & Tucker 2011;
  Cohen et al. 2020; Peterson et al. 2015).
- Additions/removals of risk factors: established (Lyle et al. 2023; Beatty et al. 2019).
- Omitted risk factor detection with neural NLP and peer distributions: introduced (Masson &
  Montariol 2020).
- Sentence embeddings (SBERT), BM25, TF-IDF, NLI: established general methods.
- Ratio-based and hazard-based distress prediction; bank failure models: established.
- Text-based bank distress signals: established (Hanley & Hoberg 2019; Gandhi et al. 2019).

## 3. What appears less explored (not proven novel)

1. A *combined* text + XBRL omission framework that treats extraction failures, relocations,
   renames (value continuity) and industry-wide/taxonomy-driven removals as explicit,
   non-omission classes with an abstention band.
2. Leave-one-out peer-common adjustment and value-continuity rename detection for **XBRL concept
   discontinuation** as a disclosure-omission measure (no prior work found in this search; coverage
   gaps apply).
3. A pre-registered, chronologically split test of whether such omission measures add predictive value
   beyond bank financial ratios — with negative results reported.

## 4. Consequence for the project

The project must **not** claim to be the first system to detect disclosure omissions or risk-factor
removals. Its defensible position is an incremental, methodologically careful extension: an
explainable, abstaining omission taxonomy across text and XBRL with honest evaluation. See
`novelty_assessment.md`.
