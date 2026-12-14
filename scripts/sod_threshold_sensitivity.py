"""EXPLORATORY sensitivity of the SOD omission decision to its thresholds (no threshold is changed).

For a grid of (omission_semantic, unit_partial_frac) values, report on the semi-synthetic benchmark
the strict recall on deleted units and false-omission rates, and on the REAL pilot comparisons the
number of units that would be labelled potential_omission. Primary thresholds stay frozen until the
human-annotated development split exists (protocol §6.1).
"""
import pandas as pd

from silence_ai.utilities.config import path

B = pd.read_csv(path("results") / "semisynthetic" / "benchmark_unit_labels.csv")
real = pd.read_parquet(path("processed") / "unit_comparisons_pilot.parquet")
rows = []
for om in (0.60, 0.65, 0.70, 0.75, 0.80, 0.85):
    for part in (0.3, 0.5):
        def is_om(df):
            return (df["frac_ret_cos"] < part) & (df["mean_cos"] < om - 0.03)
        rows.append({"omission_semantic": om, "unit_partial_frac": part,
                     "synthetic_recall_deleted": is_om(B[B.truth == "deleted"]).mean(),
                     "synthetic_false_omission_kept": is_om(B[B.truth == "kept"]).mean(),
                     "synthetic_false_omission_relocated": is_om(B[B.truth == "relocated"]).mean(),
                     "real_pilot_units_flagged": int(is_om(real).sum())})
t = pd.DataFrame(rows)
t.to_csv(path("results") / "semisynthetic" / "sod_threshold_sensitivity.csv", index=False)
print(t.round(3).to_string())
