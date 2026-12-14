# SILENCE AI — Mathematics Handbook

Every formula used in the project, explained from first principles, with a worked example and the
exact place in the code. Work through it with pen and paper; the exercises at the end of each section
have solutions in `EXERCISE_SOLUTIONS.md`.

---
## 1. Vectors, dot products and cosine similarity
**Plain idea.** Turn each sentence into a list of numbers (a vector). Two sentences "mean similar things"
if their vectors point in similar directions.

**Definition.** For vectors a, b in ℝⁿ: a·b = Σᵢ aᵢbᵢ, ‖a‖ = √(a·a), cos(a, b) = a·b / (‖a‖‖b‖) ∈ [−1, 1].
If both vectors are L2-normalised (‖a‖ = ‖b‖ = 1), cosine = dot product.

**Worked example.** a = (1, 2, 0), b = (2, 1, 1): a·b = 2 + 2 + 0 = 4; ‖a‖ = √5 ≈ 2.236; ‖b‖ = √6 ≈ 2.449;
cos = 4 / 5.477 ≈ 0.730.

**In SILENCE AI.** Sentence embeddings are normalised when created
(`src/silence_ai/semantic_detection/embeddings.py`, `normalize_embeddings=True`), so the similarity matrix
of all earlier sentences against all later sentences is one matrix product: `S = A @ B.T`
(`matcher.py`, `match_to_target`). `S.max(1)` gives each earlier sentence's best match anywhere in the
later filing.

**Common mistake.** Forgetting to normalise: a raw dot product grows with vector length, not similarity.

*Exercise 1.1.* Compute cos((3,0,4), (0,5,0)) and explain the result.

---
## 2. Token sets and Jaccard similarity
**Definition.** J(A, B) = |A ∩ B| / |A ∪ B| for token sets A, B; J ∈ [0, 1].

**Example.** "interest rates could rise" vs "rates could fall" (stop words kept for illustration):
A = {interest, rates, could, rise}, B = {rates, could, fall}; ∩ = {rates, could} (2), ∪ = 5 → J = 0.4.

**In code.** `lexical.py`, `jaccard_best`: binary document-term matrices A and B; intersections are the
matrix product A·Bᵀ; unions are |a| + |b| − intersection. Stop words are removed by `tokenize`.

*Exercise 2.1.* Why does Jaccard fail to see that "loans" and "lending" are related?

---
## 3. TF-IDF
**Plain idea.** A word matters for a sentence if it occurs in it but is rare in the corpus.

**Definition** (scikit-learn, smoothed): idf(t) = ln((1 + N) / (1 + df(t))) + 1, where N is the number of
documents and df(t) the number containing t. With `sublinear_tf=True`, tf = 1 + ln(count). Each sentence
vector has entries tf·idf, then is L2-normalised; similarity is cosine.

**Example.** N = 1,000 sentences; "LIBOR" appears in 10, "risk" in 600. idf(LIBOR) = ln(1001/11) + 1 ≈ 5.51;
idf(risk) = ln(1001/601) + 1 ≈ 1.51. A sentence mentioning LIBOR once gets 3.6× more weight on that word.

**Leakage rule.** The IDF must be learned only from training-period text — otherwise future vocabulary
leaks into past comparisons. Code: `scripts/run_detection.py` fits `TfidfModel.fit` on filings with
fiscal year ≤ 2019 only; a test (`test_tfidf_fitted_only_on_training_years`) checks the registry entry.

*Exercise 3.1.* Compute idf for a word appearing in every document.

---
## 4. BM25 (retrieval)
**Definition.** For a query q and document d:
BM25(q, d) = Σ_{t∈q} idf(t) · f(t,d)(k₁+1) / (f(t,d) + k₁(1 − b + b·|d|/avgdl)), with k₁ = 1.5, b = 0.75 and
idf(t) = ln(1 + (N − df + 0.5)/(df + 0.5)).

**Normalisation used here.** We divide the best score by Σ_{t∈q} idf(t) — the score an identical sentence
of average length would get — so "1.0" means "essentially the same words" (`lexical.py`, `bm25_best`).
A bug in session 1 divided by Σ idf·(k₁+1), which made every sentence look omitted; it was caught by
inspecting label counts.

*Exercise 4.1.* What happens to the length normalisation term when b = 0?

---
## 5. Unit-level aggregation and the classification rule
For a unit u with sentences s and character lengths w_s:
- retained share r(u) = Σ w_s·1[cos*(s) ≥ 0.80] / Σ w_s
- verbatim share x(u) = Σ w_s·1[J*(s) ≥ 0.90] / Σ w_s
- mean best similarity m(u) = Σ w_s·cos*(s) / Σ w_s
- relocation share o(u) = weighted share of *retained* text whose best match inside the later Risk
  Factors section is below 0.80.

Rules (`classifier.py`, `classify_semantic`): r ≥ 0.80 → relocated if o ≥ 0.5, else unchanged if x ≥ 0.8,
else rephrased; 0.30 ≤ r < 0.80 → reduced detail; r < 0.30 → potential omission if m < 0.62, abstain if
0.62 ≤ m ≤ 0.68, else reduced detail. **Why weights?** A 400-character sentence carries more information than
a 30-character one.

*Exercise 5.1.* A unit has sentences of 100 and 300 characters; best cosines 0.9 and 0.5. Compute r and m.

---
## 6. Empirical CDF and percentile normalisation
**Definition.** Given training values v₁ ≤ … ≤ vₙ, the mid-rank empirical CDF is
F̂(x) = (#{vᵢ < x} + #{vᵢ ≤ x}) / (2n). It maps any raw value to "the percentile among training firm-years".

**Why.** Components have different scales (shares, rates, similarities). Percentiles make them comparable
without assuming a distribution, and fitting on training years only avoids leakage.

**Ties.** If 60% of training values are 0, F̂(0) = (0 + 0.6n)/(2n) = 0.30. The sensitivity variant
("left") uses #{vᵢ < x}/n, so F̂(0) = 0. Code: `silence_index/csi.py`, class `ECDF`.

*Exercise 6.1.* Training values {0, 0, 1, 2}. Compute mid-rank and left F̂ at x = 0, 1, 5.

---
## 7. The Corporate Silence Index
CSI(i,t) = 100 × Σ_{k∈A} w_k x_k / Σ_{k∈A} w_k, coverage = Σ_{k∈A} w_k (A = available components). The CSI is
withheld if coverage < 0.5. Contribution of component k: c_k = 100 w_k x_k / Σ_{A} w_k (contributions add up
to the CSI exactly — this is what the explainability page shows).

**Example.** Six equal weights (1/6). Percentiles: 0.78, 0.47, 0.38, 0.67, 0.71, 0.49 → mean 0.583 →
CSI = 58.3. (Illustrative values close to SVB FY2022 in an earlier version; the explainability page shows current values.)

*Exercise 7.1.* If one of six components is missing, what are the coverage and the renormalised weights?

---
## 8. Logistic regression
**Model.** P(y=1|x) = σ(β₀ + βᵀx), σ(z) = 1/(1+e^{−z}). Coefficient βⱼ = change in log-odds per unit of xⱼ;
e^{βⱼ} = odds ratio. With standardised xⱼ, e^{βⱼ} is the odds ratio per standard deviation.

**Fitting.** Maximise the log-likelihood Σ yᵢ log pᵢ + (1−yᵢ) log(1−pᵢ); L2 regularisation adds −λ‖β‖²
(scikit-learn uses C = 1/λ). Code: `temporal_risk/panel_models.py`, `fit_l2_logit` (C chosen on validation).

**Interpretation of H1.** OR per SD = 1.05 with 95% CI 0.86–1.29: a one-SD higher idiosyncratic drop rate is
associated with between 14% lower and 29% higher odds of an adverse outcome — the data cannot distinguish
this from no effect.

*Exercise 8.1.* β = 0.0534. What is the odds ratio? What is the CI if SE = 0.105?

---
## 9. Clustered standard errors
Observations of the same bank across years are not independent. Cluster-robust ("sandwich") standard errors
allow arbitrary correlation within a bank: V = (XᵀWX)⁻¹ (Σ_g X_gᵀ û_g û_gᵀ X_g) (XᵀWX)⁻¹. Code:
`statsmodels ... fit(cov_type="cluster", cov_kwds={"groups": cik})` in `scripts/run_panel_experiments.py`.

---
## 10. ROC-AUC, PR-AUC, Brier score, calibration
- ROC-AUC = probability that a random positive gets a higher score than a random negative (0.5 = chance).
- PR-AUC (average precision) focuses on the positives — more informative when events are rare (~7%).
- Brier = mean (pᵢ − yᵢ)² (lower is better; it measures calibration and sharpness together).
- Calibration curve: mean predicted probability vs observed rate per bin (`reliability_table`).

**Why the MLP has a bad Brier score.** It is trained with a positive-class weight to counter imbalance,
which inflates predicted probabilities — good ranking, poor calibration.

---
## 11. Firm-clustered paired bootstrap for AUC differences
Resample banks (not rows) with replacement 2,000 times; for each resample compute AUC(B) − AUC(A) on the
same rows; the 2.5th and 97.5th percentiles give the CI; the two-sided p-value is
2·min(P(Δ ≤ 0), P(Δ ≥ 0)). Code: `clustered_bootstrap_auc_diff`. **Why paired?** Both models are evaluated on
identical firms, so their errors are correlated; comparing independent CIs would be wrong.

---
## 12. Multiple testing: Holm–Bonferroni
Order the m p-values p₍₁₎ ≤ … ≤ p₍ₘ₎. Adjusted p₍ⱼ₎ = maxₖ≤ⱼ min(1, (m − k + 1) p₍ₖ₎). Reject where adjusted
p < α. Controls the family-wise error rate without assuming independence. Applied to H1, H4, H5.

*Exercise 12.1.* p = (0.02, 0.04, 0.30). Compute Holm-adjusted values.

---
## 13. Wald test of a coefficient difference (H5)
H₀: β_persistent − β_new = 0. Statistic z = (b₁ − b₂)/√(Var b₁ + Var b₂ − 2Cov(b₁,b₂)), using the clustered
covariance matrix. Code: `m5.t_test("pers - new = 0")`.

---
## 14. Agreement and paired classifier tests
- Cohen's κ = (p_o − p_e)/(1 − p_e), observed vs chance agreement between two annotators.
- McNemar's exact test: among items where exactly one of two detectors is correct, the counts b and c should
  be equal under H₀; p from a binomial test with n = b + c, π = 0.5 (`scripts/evaluate_annotations.py`).

---
## 15. Design weights for a stratified sample
The annotation sample over-samples rare classes. If stratum h has N_h corpus units and n_h,split sampled
units in the evaluated split, each sampled unit has inclusion probability π = n_h,split / N_h and weight 1/π.
Weighted precision = Σ w·TP / Σ w·(TP + FP) estimates corpus-level precision (Horvitz–Thompson idea).

---
## 16. Leakage arithmetic: why the splits use filing dates
A label for fiscal year t (next year's loss) is only known when the next 10-K is filed, about a year later.
If training used FY2019 labels (known in early 2021) to choose a model applied to filings made in 2021, the
model would use information from the same period it is evaluated in. Therefore: training labels must be
observed before 2021-01-01, validation labels before 2023-01-01, and test filings are on/after 2023-01-01.
The cost is fewer training rows (1,441) — the price of honesty.
