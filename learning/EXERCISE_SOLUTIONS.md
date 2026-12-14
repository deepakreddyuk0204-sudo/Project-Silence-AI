# Exercise Solutions (attempt the exercises first)

1.1 Dot product 0; norms 5 and 5 → cos = 0: the vectors are orthogonal (no shared direction).
2.1 Jaccard compares exact tokens; "loans" ≠ "lending". Stemming would not fully help; embeddings place
related words near each other, which is why a semantic detector is used alongside lexical ones.
3.1 idf = ln((1+N)/(1+N)) + 1 = 1 (scikit-learn's smoothing keeps such words at weight 1, not 0).
4.1 With b = 0, the denominator becomes f + k₁: document length no longer matters.
5.1 Weights 100/400 and 300/400. r = 0.25·1 + 0.75·0 = 0.25 (only the first sentence ≥ 0.80);
m = 0.25·0.9 + 0.75·0.5 = 0.60. r < 0.30 and m < 0.62 → potential omission.
6.1 n = 4. Mid-rank: F(0) = (0 + 2)/8 = 0.25; F(1) = (2 + 3)/8 = 0.625; F(5) = (4 + 4)/8 = 1.
Left: F(0) = 0; F(1) = 2/4 = 0.5; F(5) = 1.
7.1 Coverage = 5/6 ≈ 0.833 ≥ 0.5, so the CSI is reported; each remaining weight becomes 1/5.
8.1 OR = e^0.0534 ≈ 1.055. CI: exp(0.0534 ± 1.96·0.105) = exp(−0.152) to exp(0.259) ≈ 0.86 to 1.30
(the project's exact estimate is 1.05, 0.86–1.29).
12.1 Sorted: 0.02, 0.04, 0.30. Adjusted: 3·0.02 = 0.06; max(0.06, 2·0.04 = 0.08) = 0.08; max(0.08, 0.30) = 0.30.

B1 `match_to_target` computes `cos_in` and `cos_out`; `aggregate_units` marks a retained sentence as
relocation evidence only if its best match INSIDE Risk Factors is below 0.80. A single global best match
mislabelled retained text as relocated when a duplicate existed elsewhere (review round 1 found 124 cases).
B2 A failed extraction is missing evidence, not a peer that "kept" the disclosure; counting it would bias
the share of peers that dropped the text downward.
B3 Otherwise one failure (SVB, March 2023) would be labelled in two firm-years (FY2021 and FY2022), one in
validation and one in test — double counting and leakage across splits.
B4 TF-IDF IDF (detection, FY ≤ 2019 text), CSI ECDFs (filings before 2021), PCA and non-negative-logit CSI
weights, Preprocessor winsorisation bounds / medians / means / SDs, logistic regressions, GBMs, MLP weights;
C, depth and learning rate are chosen on validation; early stopping uses validation loss.
