# PhD Interview Handbook — SILENCE AI

How to use: for each question, master the **concise answer** first, then the **detailed answer**, then
check the **evidence** yourself. Questions about *your own* contribution have answer *frameworks* only —
you must fill them with what you have genuinely done (record it in `docs/RESEARCHER_ACTIVITY_LOG.md`).
Never claim you personally did work that Claude did.

Status: 150 questions (v1.0, 2026-12-12). Part 1 = core questions 1–48; Part 2 = questions 49–150.

---
## A. Motivation and originality
**1. What is the research question?**
Concise: Can AI find what companies stop disclosing, and does that predict trouble beyond financial ratios?
Detailed: Two parts — a detection problem (separating genuine omissions from rephrasing, relocation,
renaming, rule changes and parsing errors) and a prediction problem (incremental value for next-year
losses/failures of US banks). Evidence: `research/research_protocol.md` §3. Follow-ups: why banks? why
one-year horizon? Master: the difference between association (H1) and incremental prediction (H4).

**2. What exactly is novel?**
Concise: Not omission detection itself — that exists. The novelty is incremental: an abstaining taxonomy
that keeps relocations, renames, industry-wide changes and extraction failures apart from omissions, an
adjusted XBRL discontinuation measure, and a pre-registered test with a negative result.
Detailed: cite Masson & Montariol (2020), Lyle et al. (2023), Beatty et al. (2019); explain
`research/novelty_assessment.md` classifications. Follow-up: "Is a negative result a contribution?" — yes,
if the design is credible and the analysis transparent. Master: the three closest papers in detail.

**3. Why should omissions predict distress?**
Voluntary disclosure theory says silence can be read as bad news (unravelling) but, with disclosure costs or
uncertainty about managers' information, withholding is an equilibrium and silence is noisy (Verrecchia
1983; Dye 1985). Empirically managers may delay bad news (Kothari et al. 2009). So the prediction is
plausible but not guaranteed — which is why it is tested.

**4. Why is corporate silence measurable?**
Because annual reports are repeated, structured documents: each year's 10-K can be compared with the
previous one at sentence level, and XBRL tags give a machine-readable list of reported items.
Measurability depends on handling look-alikes (rephrasing, relocation, renaming) — the core of the method.

**5. What did you find?**
No support for H1, H4 or H5: OR per SD 1.05 (0.86–1.29); ΔAUC +0.002 (−0.008, 0.012); H5 difference p = 0.75.
Detection accuracy is not yet measured (no human labels). SVB showed no distinctive pre-failure signal.

## B. Data and sampling
**6. Where does the data come from?** SEC EDGAR APIs and archives; FDIC BankFind API; every file has
URL, time and SHA-256 (`data/metadata/provenance.jsonl`).
**7. Why these nine banks?** They were the brief's pilot list; they are large and well documented. They were
chosen knowing SVB failed — so the pilot is descriptive only; inference uses the 674-bank panel.
**8. Why is First Republic missing?** It filed with the FDIC, not the SEC (EDGAR shows only third-party
13G filings).
**9. How do you avoid survivorship bias?** The panel includes banks that later failed, merged or
deregistered for all years they were eligible; eligibility is decided from each firm's own filing at the
time. Attrition is audited (`results/panel/attrition_audit.csv`).
**10. What is the unit of analysis?** A Risk Factors unit (paragraph/headline) of filing t−1 compared with
filing t; a firm-year for the index and the outcome models.
**11. How do you handle Exhibit 13?** Wells Fargo and U.S. Bancorp incorporate the annual report by
reference; the extractor searches both documents (`sections.py`).

## C. Detection method
**12. How do you distinguish a genuine omission from a renamed disclosure?** Text: semantic similarity
against every sentence of the later filing (rephrasing keeps similarity high). XBRL: a dropped concept
is "renamed" only if a new concept reports the same value for the identical period and the names are
similar; otherwise it stays a drop (possible renames are flagged). Evidence: `xbrl.py`, regression tests.
**13. How do you detect relocation?** By checking whether retained text still has a retained match inside
the later Risk Factors section; if not, it was moved elsewhere (`matcher.py`).
**14. How do you handle regulatory changes?** Industry-wide removals: if most peer banks with similar text
(from filings made in the previous 365 days) dropped it too, the omission is "contextually explained".
This shows a common cause, not proof of legitimacy.
**15. Why frozen thresholds?** To avoid tuning on the evaluation. They may only be re-tuned on the human-
labelled development split.
**16. Why does the semantic detector miss most deleted paragraphs in the benchmark?** Bank risk text is
highly redundant; generic sentences elsewhere remain similar (cosine ≥ 0.62), so the detector abstains or
says "reduced detail". It is conservative; lexical methods catch deletions but will over-flag rephrasings.
**17. Why MiniLM and not FinBERT?** Speed, a sentence-similarity objective, and a strong baseline; a domain
encoder is listed as future work. It is used frozen — no fine-tuning claims.
**18. What is abstention and why include it?** When evidence is ambiguous (similarity near the boundary) the
system says "insufficient evidence" instead of guessing — 152 units.

## D. Corporate Silence Index
**19. Why this formula?** Percentile-normalised components averaged with equal weights: transparent,
scale-free, no distributional assumption, additive contributions for explanation.
**20. How were the weights estimated?** Primary: equal (no optimality claim). Sensitivities: PCA and
non-negative logistic weights fitted on training data — none improved prediction.
**21. What happens with missing data?** Weights renormalise over available components; coverage is reported;
the index is withheld below 50% coverage. Missing evidence never forces a high or low score.

## E. Prediction design and leakage
**22. How do you avoid temporal leakage?** Features from filing t only; labels from t+1; splits by filing date
with label maturity; all transforms fitted on training; peers only from filings already public.
**23. Did you ever have leakage?** Yes — honest answer: the first two implementations had fiscal-year
mapping errors, overlapping failure windows, peer statistics from later filings; independent AI review found
them; all were corrected and every version is preserved (`docs/COUNCIL_REVIEW.md`).
**24. Why net loss as the outcome?** Bank failures among SEC registrants are too rare (3 linked); net loss is
a measurable adverse outcome; it is a coarse proxy — a limitation.
**25. Correlation or causation?** Association and prediction only; no causal claim.
**26. Could regulatory changes explain your results?** They are the reason for the peer and rename
adjustments; year fixed effects absorb common shocks in H1/H5.
**27. Why logistic regression, GBM and an MLP?** Interpretable baseline, a non-linear tree model, and a small
neural network to check whether non-linearity helps; none beat logistic controls.
**28. How did you test significance?** Clustered logit SEs; firm-clustered paired bootstrap for AUC; Wald test
for H5; Holm correction across confirmatory tests.
**29. Is the study under-powered?** Possibly for small effects: 67 test events. A power analysis is an
exercise in `PRACTICAL_EXERCISES.md` (D3).

## F. Ground truth and evaluation
**30. How do you establish ground truth?** Human annotation of a frozen, blind, stratified 400-item sample
with a written guide; detector predictions hidden; design weights for corpus estimates.
**31. Why not let Claude label it?** AI labels are not independent human judgement; they would be circular.
**32. How will you measure agreement?** Cohen's κ if two humans label the same items.

## G. Explainability and ethics
**33. How do you explain a score?** Exact additive contributions of each component; evidence cards with the
earlier text, the closest later sentences, locations, SEC links and alternative explanations.
**34. What are the ethical risks?** Mislabelling an innocent change as concealment. Mitigation: abstention,
alternative explanations, no accusatory language, human review.

## H. AI assistance and your contribution (frameworks — fill honestly)
**35. What did Claude Code contribute?** Framework: "Claude wrote the code, collected the data, ran the
analyses and drafted the documents under my direction; two AI reviewers checked the work."
**36. What did you do yourself?** Framework: list only verified items — e.g. "I conceived the question and
wrote the specification; I annotated N items; I checked K extraction boundaries; I re-ran the pipeline; I
implemented [extension]." Evidence: your activity log.
**37. Could you rebuild it without AI?** Framework: describe which parts you have rebuilt
(`INDEPENDENT_REBUILD_GUIDE.md`) and which you are still learning.
**38. Why trust an AI-built system?** Because every number traces to code and data, tests enforce integrity
rules, and independent reviews found and fixed errors — but human validation is still required.

## I. Theory and IS perspective
**39. How does this relate to information systems research?** It is a design-science artefact for
transparency: a system that makes disclosure change auditable; evaluated on utility and validity.
**40. Information asymmetry link?** Removal of previously disclosed information may increase asymmetry;
the system measures that change.

## J. Results interpretation
**41. Why might omissions not predict losses?** Standardised, legally scrutinised bank disclosures; removals
dominated by reporting changes and consolidation; one-year accounting outcomes; small effects.
**42. What about the SVB case?** SVB did not go silent; it added interest-rate and liquidity risk language.
The issue was not omission.
**43. What about the MLP result (p = 0.001)?** It compares two weak MLPs; both are worse than plain logistic
regression on controls — not evidence of value.

## K. Future research
**44. What would you do with three years of PhD funding?** Human-validated benchmark across industries;
domain encoders and NLI checks; market outcomes; call-report linkage; survival models; combining silence in
filings with non-answers in calls; a design-science evaluation with analysts.
**45. What would you change?** Pre-register filing-date splits from the start; build human annotation in
early; use historical industry codes.
**46. How would you publish?** Only after human validation; target financial-NLP or AIS venues that welcome
negative results; no claims of acceptance.
**47. Biggest limitation?** No human ground truth for detection.
**48. One sentence summary?** "I built an explainable system that finds what banks stop saying, and showed —
after careful leakage control — that it does not predict next-year losses beyond financial ratios."

---
# Part 2 — Questions 49–150

Format: **question** · concise answer · *Detail* · *Evidence* (where to check). A † marks a reference that is in
the project's verified literature matrix (`research/literature_matrix.csv`); other names are standard textbook
methods — check the exact citation before using it in writing.

## L. Disclosure theory and accounting
**49. What does disclosure theory predict about silence?** If disclosure is free and verifiable, silence is
read as the worst news, so firms disclose ("unravelling": Grossman 1981†; Milgrom 1981†). *Detail:* with
disclosure costs (Verrecchia 1983†) or uncertainty about whether the manager knows anything (Dye 1985†; Jung &
Kwon 1988†), partial disclosure is an equilibrium and silence becomes a noisy signal. *Evidence:*
`research/literature_review.md` §2.
**50. So which theory do your results support?** None decisively. A null predictive result is consistent with
silence in mandatory bank reports being mostly uninformative noise, but also with a weak measure or a coarse
outcome. *Detail:* I would not claim the results "test" Dye versus Grossman–Milgrom — the setting is mandatory
disclosure with legal review, not a voluntary-disclosure game.
**51. Why bank risk factors rather than MD&A or earnings calls?** Item 1A is a self-contained, mandatory list
of risks with headings, which makes year-to-year alignment feasible; banks share a regulatory vocabulary,
which makes peer comparison meaningful. *Detail:* calls (Gow, Larcker & Zakolyukina 2021† on non-answers) are a
future extension.
**52. Do firms withhold bad news?** The evidence is mixed: Kothari, Shu & Wysocki (2009)† find delayed bad news;
Skinner (1994)† finds pre-emptive bad-news disclosure to reduce litigation risk. Banks face both pressures.
**53. What is "silence" in earlier work?** Stopping a disclosure practice, e.g. ending quarterly earnings
guidance (Chen, Matsumoto & Rajgopal 2011†). *Difference:* that is a policy decision; mine is removal of content
from a mandatory document.
**54. Are risk factors informative at all?** Campbell et al.† find that mandatory risk-factor disclosures are
informative; Beatty, Cheng & Zhang (2019)† show their relevance has changed over time; Hope, Hu & Lu (2016)† find
specific disclosures are more useful than generic ones.
**55. How do your controls relate to bank-failure research?** Cole & White (2011)† show that capital, asset
quality and earnings predicted the 2009–2010 failures — the same family as my controls (equity/assets, ROA,
loss, loans/deposits, size, growth).
**56. What is the information-asymmetry argument?** Disclosure reduces asymmetry and the cost of capital (Healy
& Palepu 2001†; Lambert, Leuz & Verrecchia 2007†); removing previously disclosed information may increase it. My
system measures the removal; it does not measure asymmetry directly (no market data).
**57. Is 10-K text getting longer or shorter?** Longer and more boilerplate over time (Dyer, Lang &
Stice-Lawrence 2017†), which is why a removal must be judged against what peers did the same year.
**58. Isn't year-over-year similarity already a known signal?** Yes: Brown & Tucker (2011)† for MD&A changes and
Cohen, Malloy & Nguyen (2020)† ("Lazy Prices") for document changes. My contribution is to classify *what* changed
(omission vs rephrasing, relocation, reduced detail, peer-wide removal, extraction failure) with evidence.

## M. Regulation, EDGAR and XBRL mechanics
**59. When did Item 1A become mandatory?** Risk factors entered the 10-K as Item 1A for fiscal years ending on
or after 1 December 2005; the requirement now sits in Regulation S-K Item 105.
**60. What did the 2020 amendments to Item 105 change?** They replaced "most significant" with "material"
risks, required a summary when the section exceeds 15 pages, and asked for headings and for generic risks to be
grouped at the end. *Why it matters:* many banks restructured their sections in FY2020–2021, creating mass
rephrasing and relocation — exactly the kind of industry-wide change the peer-context rule is designed to
absorb. *Evidence:* `research/research_protocol.md` names the 2020 amendments as a source of legitimate change.
**61. How do you handle Exhibit 13?** Some banks (e.g. Wells Fargo, U.S. Bancorp) put Risk Factors in the annual
report filed as Exhibit 13; the 10-K's Item 1A only points to it. The extractor searches both; 24 of 105 pilot
filings needed Exhibit 13. *Evidence:* `results/data_quality/`, `preprocessing/sections.py`.
**62. Why are 10-K/A amendments excluded?** They usually contain only Part III or exhibits; comparing them with
full reports would create false omissions. Three amendments are recorded but not compared.
**63. What is XBRL and why use it?** Machine-readable tags for every reported number. It allows a second,
independent omission measure — financial items a bank stops reporting — over hundreds of banks without parsing
text.
**64. Why do XBRL concepts disappear legitimately?** Annual taxonomy updates deprecate and rename concepts;
firms switch between standard and extension elements (Huang et al. 2018† study extension use); accounting
standards change (e.g. CECL). Hence strict rename detection and a peer-common rule.
**65. How exactly do you detect a rename?** A dropped concept and a newly added concept in the same filing with
the same USD value for the identical start and end dates, |value| ≥ 100,000, one-to-one, and camel-case token
similarity ≥ 0.60 (≥ 0.50 with two or more matching periods). Value-only matches are kept as "possible renames".
*Evidence:* `ingestion/xbrl.py` (`detect_renames`).
**66. Why such strict rename rules?** Council round 2 found value-only matches with name similarity around 0.3 —
coincidences. Strict rules mean some true renames are missed (counted as drops), which biases towards finding
omissions, not against.
**67. What counts as a peer-common drop?** A concept dropped by at least half of at least three eligible peers
that reported it, using each peer's latest transition within the previous 365 days. 17,947 of 148,014 drops are
peer-common; 11,300 are renames; 118,767 are idiosyncratic.
**68. Why only facts with the filing's own accession number?** To see what each filing reported when it was
filed, not later restatements — point-in-time data without look-ahead.

## N. NLP and models
**69. Why sentence embeddings rather than an LLM?** Reproducible (frozen, pinned revision), cheap enough to
compare 428,950 sentences on a laptop, and explainable at sentence level. An LLM judge would add cost,
non-determinism and opacity; it could be a later validation tool, not the primary measure.
**70. Why all-MiniLM-L6-v2?** A widely used, small sentence-similarity encoder (Reimers & Gurevych 2019†; Wang et
al. 2020†) that runs locally. *Limitation:* not finance-specific; a domain encoder is future work.
**71. What is the main failure mode of semantic matching here?** Generic bank boilerplate: a deleted paragraph
often has a close paraphrase elsewhere, so the detector calls it reduced detail or abstains. On the
semi-synthetic benchmark it called only 6% of deleted paragraphs full omissions, but 72% "omission or reduced
detail"; 23% abstained.
**72. And of lexical baselines?** They recover deletions well (TF-IDF 94%) but cannot tell rewording from
removal; the benchmark had no reworded text, so their false-positive cost is unmeasured until human annotation.
**73. How did you choose the thresholds?** They were committed in `configs/default.yaml` at the protocol freeze,
before any outcome was seen (retained ≥ 0.80; omission threshold 0.65 with a ±0.03 abstention band). The protocol
allows re-tuning only on the 100-item development annotation split; sensitivity is checked with a script.
*Evidence:* `git show 8225117:configs/default.yaml`; `scripts/sod_threshold_sensitivity.py`.
**74. Why search the whole later filing, not just Risk Factors?** Text moved to MD&A or notes is not omitted;
63 units were classified as relocated.
**75. What is "reduced detail"?** Part of a passage retained (a character-weighted 30–80% of its sentences), or
little retained but loosely similar text still present: 1,254 units. A weaker signal than omission, kept separate.
**76. What does "contextually explained" mean?** A would-be omission that most eligible peer banks also made within
the previous 365 days — an industry-wide removal rather than a bank-specific one (7 units; the label before this
step is kept as `label_sod_raw`). It is one of the benign explanations checked before anything is flagged.
**77. How many potential omissions did you find?** 116 of 13,218 compared passages (0.9%), after peer context.
**78. Why not fine-tune a classifier?** No human labels yet; fine-tuning on AI labels would be circular. The
400-item annotation sample is the prerequisite.
**79. Could NLI (entailment) help?** Yes: checking whether the later filing still entails the earlier statement
is a natural next step (cf. omission measurement with NLI in Kim, Lee & Lee 2026†, on language-model answers).
**80. How long can a sentence be?** MiniLM reads 256 word pieces; longer sentences are truncated. Sentences above
2,000 characters (34 cases) are cut before encoding — a documented limitation.

## O. Statistics in depth
**81. Interpret OR = 1.05 per SD.** One training-period standard deviation more idiosyncratic XBRL drops is
associated with 5% higher odds of next-year loss or failure, holding controls and year fixed effects constant —
but the 95% CI (0.86–1.29) includes no effect.
**82. Why per training SD?** Comparable scaling across exposures, fixed on the training period so test data
never influence the scale.
**83. Why year fixed effects?** To absorb shocks common to all banks in a year (2020 pandemic, 2023 rate shock),
so the omission coefficient is not picking up macro timing.
**84. Why cluster standard errors by bank?** Repeated years of one bank are correlated; clustering widens the
CI honestly. H1 had 3,364 bank-years from 537 banks.
**85. Why a bootstrap for ΔAUC rather than DeLong's test?** DeLong (1988)† assumes independent observations;
resampling banks keeps within-bank correlation. Both compare correlated AUCs on the same test cases.
**86. What can H4 rule out?** The 95% CI upper bound of +0.012 means a gain larger than about one hundredth of
AUC is implausible for this outcome and sample.
**87. What is Holm's correction?** A step-down method controlling the family-wise error rate: order p-values;
compare the smallest with α/3, the next with α/2, then α. All three adjusted p-values are 1.0.
**88. Why only three confirmatory tests?** To keep the family small and pre-specified; everything else
(MLP, GBM, sensitivities, Y2) is labelled exploratory.
**89. Isn't "not significant" just low power?** Partly possible for small effects (67 test events, 4 validation
events). That is why I report CIs, which show the size of effects the data can and cannot exclude.
**90. How would you show "no effect" positively?** An equivalence test (two one-sided tests) against a
pre-specified smallest effect of interest, e.g. ΔAUC = 0.02. Not pre-registered here, so only exploratory.
**91. The persistent-drop coefficient has p = 0.061 (0.031 in a sensitivity). Isn't that a finding?** No. H5 is
the *difference* between persistent and new drops (p = 0.752); single coefficients across variants are multiple
looks; neither survives correction.
**92. Why are validation AUCs ~0.97 but test AUCs ~0.85?** Only 4 validation events: the validation AUC is
extremely noisy. That is also why a fixed-C sensitivity (no validation labels) is reported.
**93. The learned-weight CSI reaches 0.860 test AUC. Why not lead with that?** It is a sensitivity, its own
bootstrap ΔAUC has p = 0.24, and the placebo (XBRL *addition* rate) also reaches 0.860. Differences of this size
are noise. *Evidence:* `results/panel/model_comparison_y1_adverse_final.csv`.
**94. What do design weights do in annotation?** Items were sampled with different inclusion probabilities by
stratum; weighting by 1/probability turns sample accuracy into a corpus-level estimate.
**95. Why McNemar's test?** To compare two detectors on the same annotated items (paired binary outcomes): it
uses only the items where they disagree.

## P. Threats to validity
**96. Construct validity: is an XBRL drop an "omission"?** Imperfectly: drops include reporting changes the
rename and peer rules miss. The text detector is closer to the construct but not yet human-validated.
**97. Construct validity of the outcome?** Net loss is a coarse proxy for distress; only three failures of SEC
registrants could be linked to FDIC records.
**98. Internal validity: leakage?** Controlled by filing-date splits with label maturity, point-in-time XBRL,
training-only fitting of IDF, CDFs and scalers, and peers limited to filings available at the time.
**99. Internal validity: selection?** Attrition (mergers, deregistrations, missing tags) is audited: 12.3% of
eligible firm-years lack Y1, mainly from mergers (142), Form 15 deregistrations (136) and missing NetIncomeLoss
tags (181).
**100. External validity?** US SEC-registered banks, 2015–2024. Not other industries, countries or non-SEC banks
(e.g. First Republic filed with the FDIC).
**101. Statistical-conclusion validity?** Few events; clustered inference; Holm; CIs reported; no tuning on test.
**102. Hindsight in the pilot?** The nine banks include SVB, chosen knowing it failed — so the pilot is
descriptive only and never used for inference.
**103. Researcher degrees of freedom?** Real risk: v2 and v3 were run after earlier results were seen. Every
change is in `DECISIONS.md` with reasons, and every superseded result is preserved; the headline stayed null.
**104. Survivorship?** The panel includes banks that later failed, merged or deregistered, up to their last filing.
**105. Measurement error in controls?** XBRL values can be mis-tagged; winsorising at training 1st/99th percentiles
limits outliers, and the ≥ $1bn deposits robustness check gives the same null (H1 p = 0.81; H4 p = 0.47).

## Q. Data engineering, reproducibility and software
**106. How is provenance recorded?** 2,709 records with URL, accession, CIK, filing date, retrieval time and
SHA-256; no missing fields. *Evidence:* `data/metadata/provenance.jsonl`.
**107. How do you respect SEC access rules?** A descriptive User-Agent, at most 4 requests per second (SEC allows
10), caching, and hard back-off on 403/429 — never evasion.
**108. What happened with the FDIC website?** It refused automated requests, so it was not used; only the
official FDIC API was.
**109. How would someone reproduce your results?** `uv sync`, then the Makefile targets; the embedding model is
pinned; results are regenerated, not hand-edited. *Evidence:* `HOW_TO_RUN.md`, `INDEPENDENT_REBUILD_GUIDE.md`.
**110. Would results be identical on another machine?** Data and statistics yes; floating-point details of
embeddings can differ slightly across hardware (MPS vs CPU), which could move borderline units. Checksums of
inputs and the run manifest make such differences detectable.
**111. What do the tests check?** 54 tests. Unit tests: HTML parsing, section extraction, lexical baselines, XBRL
renames, classifier rules (including peer context) and ingestion safety. Integration tests: API behaviour, and
data-integrity rules such as checksums, "extraction failure never labelled omission", TF-IDF fitted on training
years only, labels observed after the feature filing, prior-only peers, and the frozen blind annotation sample.
**112. What is the run manifest?** A JSON record of a detection run: time, git commit, a hash of the detection
configuration (thresholds), the embedding model and revision, hashes of the inputs and the output files. The API
shows the model version from it on evidence cards. *Evidence:* `data/processed/run_manifest_detection.json`.
**113. How is the API secured?** Localhost only (trusted hosts), Origin checks on writes, annotation writes off
unless enabled with a token, file locking, and no rendering of filing text as HTML.
**114. Why preserve superseded results?** So reviewers can see what changed and why; deleting them would hide
analysis flexibility.
**115. What was the most important bug found?** Fiscal years mapped from fact dates rather than the SEC report
date, and a failure counted in two splits — both found by AI review, fixed and documented.

## R. Data governance and ethics
**116. Is any personal data processed?** No personal data beyond names of officers that may appear in public
filings, which are not analysed; GDPR concerns are minimal, but the data are still handled carefully.
**117. Can you redistribute the data?** SEC filings are public; the repository stores manifests and derived
results, and users re-download raw filings from the recorded URLs.
**118. Could the tool harm a bank?** A false "omission" flag could mislead. Mitigation: abstention, evidence,
alternatives, neutral language, and a statement that an omission is an investigative signal, not evidence of
misconduct.
**119. Who is accountable for AI-written code?** The researcher, who must review, understand and verify it. The
disclosure documents say what Claude did.
**120. Why disclose AI assistance so prominently?** Honesty, and because examiners must judge what the candidate
can do. Hiding it would be misconduct.
**121. Why can't the AI label the annotation sample?** Labels must be independent human judgements; AI labels are
marked `ai_provisional` and never reported as human.
**122. Would you publish the SVB case?** Only as a descriptive illustration with the hindsight caveat — and it shows
SVB did *not* go silent.

## S. Alternative designs and extensions
**123. Difference-in-differences around a rule change?** The 2020 Item 105 amendments shifted disclosure for all
filers at once; with a comparison group less affected (e.g. sections under 15 pages), one could study how
omissions respond to regulation. Needs a careful identification argument.
**124. Market outcomes instead of losses?** Returns, volatility or CDS spreads react faster and are continuous —
more power — but need licensed data.
**125. Survival models?** A discrete-time hazard model (Shumway 2001†) suits rare failures and varying firm
histories better than one-year-ahead logits.
**126. Call reports?** Bank-subsidiary regulatory data would give better distress measures (non-performing loans,
capital ratios) and cover non-SEC banks.
**127. Other industries?** Repeating the design on non-financial firms tests generality; peer groups by industry
code become harder (current vs historical codes).
**128. Human-in-the-loop evaluation?** A design-science study with analysts: do evidence cards help them find
material changes faster and more accurately than reading two filings?
**129. Using LLMs responsibly?** As a second reader on flagged cases, with prompts fixed in advance, outputs
logged, and agreement with humans measured — never as ground truth.
**130. Combining text and numbers?** Joint models where a text omission and an XBRL drop about the same topic
reinforce each other (e.g. a dropped funding-risk paragraph and a dropped uninsured-deposits tag).
**131. Earnings calls?** Link 10-K silence with non-answers on calls (Gow et al. 2021†) to see whether the same
topics disappear across channels.
**132. Topic-level silence?** Track whether whole risk themes (e.g. interest-rate risk) shrink across banks, in the
spirit of emerging-risk work in banks (Hanley & Hoberg 2019†), but for disappearing risks.

## T. Hard and hostile questions
**133. "Your project failed — why should we admit you?"** The research question was answered with a credible
null; the pipeline found and corrected its own errors; I can explain every design choice. A well-tested negative
result is a contribution.
**134. "Isn't this just a diff tool?"** A diff finds changed characters. This aligns meaning across the whole
filing, separates eight kinds of change, uses peers to filter industry-wide edits, adds XBRL, and quantifies uncertainty.
**135. "The AI did everything. What do you know?"** Answer only with what is true for you: what you designed,
checked, rebuilt and annotated (activity log). Then demonstrate understanding by explaining a component in depth.
**136. "Why should we trust AI reviewers?"** I don't trust them blindly: each issue was verified against code and
data, some were rejected with reasons, and humans must still validate the detector.
**137. "Your detector has no accuracy number."** Correct, and I do not claim one. The frozen blind sample is ready;
accuracy will be measured on the 300 held-out items.
**138. "Nine banks is tiny."** The pilot is descriptive; inference uses 674 banks and 3,364 bank-years.
**139. "Net loss is not distress."** Agreed — it is a proxy; failures are too rare among SEC registrants; better
outcomes are a stated next step.
**140. "You changed the analysis three times."** Yes, each time to fix verified errors; all versions are kept and the
conclusion never changed — which is evidence against result-chasing.
**141. "Why not use a big model and get better results?"** Better at what? Without labels, "better" cannot be
shown; a bigger model would not fix the outcome measure.
**142. "Your p-values are all large — maybe the code is wrong."** Possible in principle; the tests, the placebo,
sensitivity analyses and the strong controls baseline (AUC 0.851) suggest the pipeline works and the signal is weak.
**143. "Is there a single bank where the method clearly helped?"** I would not cherry-pick a case; that is exactly
the hindsight problem the design avoids.
**144. "What would change your mind?"** A human-validated detector that predicts outcomes out of sample in a new
period or industry, with pre-registered tests.

## U. Fit with the PhD (frameworks — answer only with what is true for you)
**145. Why a PhD now?** Framework: the question you want to keep working on; what this project taught you; the
skills you lack and the programme provides.
**146. Why this programme / supervisor?** Framework: name specific research themes of the group you have actually
read (check their publications yourself); explain how SILENCE AI connects to them.
**147. How does your MBA help?** Framework: finance and accounting knowledge to judge disclosures; data-analytics
training; give concrete modules you completed.
**148. What would your first-year plan be?** Framework: human-validated benchmark (months 1–6); literature and
theory chapter; extension study (one of S.123–S.132); a first working paper.
**149. What skills will you build?** Framework: econometrics for causal designs, NLP evaluation, and independent
coding — say what you can do already and what you are learning.
**150. What questions do you have for us?** Prepare two or three genuine ones: data access, supervision style,
expectations for publication, training in econometrics or NLP.
