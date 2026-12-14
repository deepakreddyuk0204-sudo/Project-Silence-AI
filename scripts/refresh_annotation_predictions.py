"""Refresh detector predictions for the FROZEN annotation sample (items, splits and strata unchanged).

Writes data/annotations/annotation_sample_v1_predictions.csv with current (v2) detector labels plus the
sampling design: stratum (as assigned at sampling time from v1 labels), stratum population size N_h,
sample size n_h and inclusion probability pi = n_h / N_h, so that evaluations can be weighted (1/pi) to
estimate corpus-level performance. Bank and period were NOT used as stratification variables
(deviation from protocol §8, documented in DECISIONS.md).
"""
import pandas as pd

from silence_ai.utilities.config import path

A = path("annotations")
sample = pd.read_csv(A / "annotation_sample_v1.csv")[["item_id", "unit_id", "split"]]
old = pd.read_csv(A / "annotation_sample_v1_predictions.csv")
strata = old[["item_id", "stratum"]]
v1 = pd.read_parquet(path("processed") / "unit_comparisons_pilot_v1.parquet")
v1["stratum"] = v1["label_sod"]
v1.loc[v1["label_tfidf"].eq("potential_omission") & v1["label_sod"].isin(["unchanged", "rephrased", "relocated"]), "stratum"] = "lexical_disagreement"
N = v1["stratum"].value_counts().rename("N_h")
cur = pd.read_parquet(path("processed") / "unit_comparisons_pilot.parquet")
P = sample.merge(strata, on="item_id").merge(cur[["unit_id", "label_sod", "label_sod_raw", "confidence_sod", "label_keyword", "label_jac", "label_tfidf",
                                                   "label_bm25", "frac_ret_cos", "mean_cos"]], on="unit_id", how="left")
P = P.merge(N, left_on="stratum", right_index=True)
P["n_h"] = P.groupby("stratum")["item_id"].transform("size")
P["n_h_split"] = P.groupby(["stratum", "split"])["item_id"].transform("size")
P["inclusion_prob"] = P["n_h"] / P["N_h"]
# v3: probability that a corpus unit of stratum h is in THIS split (dev or held-out) of the sample;
# evaluations of one split must weight by 1 / inclusion_prob_split
P["inclusion_prob_split"] = P["n_h_split"] / P["N_h"]
P["detector_version"] = "v3"
P.drop(columns=["unit_id"]).to_csv(A / "annotation_sample_v1_predictions.csv", index=False)
print(P.groupby(["stratum", "split"])[["n_h_split", "N_h", "inclusion_prob_split"]].first().round(4).to_string())
