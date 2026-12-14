"""Data-quality report for the pilot corpus and the XBRL panel (writes results/data_quality/).

Checks: provenance completeness, checksum re-verification (all pilot documents), duplicate filings,
amendments, Risk Factors extraction coverage and size distribution, unit counts, page-split merges,
very short/long units, sentence counts, XBRL panel coverage, missing values, implausible values,
fiscal-year anomalies and incomplete firm histories.
"""
import json

import pandas as pd

from silence_ai.preprocessing.html_parser import parse_html_blocks
from silence_ai.utilities.config import ROOT, path
from silence_ai.utilities.io import read_jsonl, sha256_file

OUT = path("results") / "data_quality"
OUT.mkdir(parents=True, exist_ok=True)
meta = path("metadata")
R = {}
docs = pd.read_csv(meta / "documents_manifest.csv")
fm = pd.read_csv(meta / "filings_manifest.csv")
prov = read_jsonl(meta / "provenance.jsonl")
R["provenance_records"] = len(prov)
R["provenance_missing_fields"] = int(sum(1 for p in prov if not all(p.get(k) for k in ("url", "sha256", "retrieved_utc"))))
bad = [r.local_path for r in docs.itertuples() if (ROOT / r.local_path).exists() and sha256_file(ROOT / r.local_path) != r.sha256]
R["pilot_documents"] = len(docs)
R["checksum_mismatches"] = bad
R["missing_local_files"] = int(sum(not (ROOT / p).exists() for p in docs["local_path"]))
o = fm[~fm["is_amendment"]]
R["pilot_original_10k"] = len(o)
R["pilot_amendments_recorded_not_compared"] = int(fm["is_amendment"].sum())
R["duplicate_original_filings_same_fy"] = int(o.duplicated(["cik", "fiscal_year"]).sum())
R["filings_by_company"] = o.groupby("company")["fiscal_year"].agg(["count", "min", "max"]).to_dict(orient="index")
f = pd.read_parquet(path("interim") / "corpus_pilot" / "filings.parquet")
u = pd.read_parquet(path("interim") / "corpus_pilot" / "units.parquet")
s = pd.read_parquet(path("interim") / "corpus_pilot" / "sentences.parquet", columns=["filing_id", "in_risk_section", "text"])
R["risk_found"] = f"{int(f['risk_found'].sum())}/{len(f)}"
R["risk_in_exhibit13"] = int((f["risk_doc_index"] > 0).sum())
R["risk_run_in_heading"] = int(f["risk_run_in_heading"].sum())
R["risk_chars"] = f["risk_chars"].describe().round(0).to_dict()
R["risk_units_per_filing"] = f["risk_n_units"].describe().round(1).to_dict()
R["end_markers"] = f["risk_end_text"].str.slice(0, 40).value_counts().head(12).to_dict()
R["units_total"] = len(u)
R["units_by_type"] = u["unit_type"].value_counts().to_dict()
R["units_very_long_gt_4000_chars"] = int((u["n_chars"] > 4000).sum())
R["sentences_total"] = len(s)
R["risk_sentences_total"] = int(s["in_risk_section"].sum())
R["sentences_truncated_at_2000_chars"] = int((s["text"].str.len() >= 2000).sum())
# page-split merges and layout-table rescues on a sample of documents
merged, layout, nblocks = 0, 0, 0
for p in docs[docs["doc_type"] != "XBRL-COMPANYFACTS"].sample(20, random_state=0)["local_path"]:
    b = parse_html_blocks((ROOT / p).read_bytes())
    nblocks += len(b)
    merged += sum("merged_page_split" in x.flags for x in b)
    layout += sum("layout_table_text" in x.flags for x in b)
R["sample20_blocks"] = nblocks
R["sample20_merged_page_splits"] = merged
R["sample20_layout_table_rows_treated_as_text"] = layout
# boundary spot-check table: first and last unit of each filing's Risk Factors section
sp = []
for fid, g in u.groupby("filing_id"):
    g = g.sort_values("block_idx")
    sp.append({"filing_id": fid, "first_unit": g["text"].iloc[0][:160], "last_unit": g["text"].iloc[-1][:160]})
pd.DataFrame(sp).to_csv(OUT / "risk_section_boundary_spotcheck.csv", index=False)
# panel
fy = pd.read_parquet(path("processed") / "panel_firm_years.parquet")
uni = pd.read_csv(meta / "panel_universe.csv")
e = fy[fy["eligible"] & fy["fiscal_year"].between(2015, 2024)]
R["panel_entities_screened"] = len(uni)
R["panel_entities_included"] = int(uni["included"].sum())
R["panel_firm_years_all"] = len(fy)
R["panel_fiscal_year_range_all"] = [int(fy["fiscal_year"].min()), int(fy["fiscal_year"].max())]
R["panel_eligible_2015_2024"] = len(e)
R["panel_missing_rates"] = e[["assets", "equity", "deposits", "loans", "net_income", "dps"]].isna().mean().round(4).to_dict()
R["panel_implausible"] = {
    "equity_to_assets_outside_[-0.5,1]": int(((e["equity_to_assets"] < -0.5) | (e["equity_to_assets"] > 1)).sum()),
    "loans_to_deposits_gt_3": int((e["loans_to_deposits"] > 3).sum()),
    "abs_roa_gt_0.2": int((e["roa"].abs() > 0.2).sum()),
    "asset_growth_gt_2": int((e["asset_growth"] > 2).sum()),
}
R["panel_y1_missing_rate"] = float(e["y1_adverse"].isna().mean().round(4))
R["panel_firms_with_gaps_in_10k_history"] = int(fy.sort_values("fiscal_year").groupby("cik")["fiscal_year"].apply(
    lambda x: (x.diff().dropna() > 1).any()).sum())
drops = pd.read_parquet(path("processed") / "panel_drops.parquet")
R["xbrl_drops"] = {"total": len(drops), "renamed": int(drops["is_renamed"].sum()), "peer_common": int(drops["is_peer_common"].sum()),
                   "idiosyncratic": int(drops["is_idiosyncratic"].sum())}
R["top_peer_common_drops"] = drops[drops["is_peer_common"]].groupby(["fiscal_year", "concept"]).size().sort_values(ascending=False).head(10).reset_index().astype(str).values.tolist()
R["top_renames"] = drops[drops["is_renamed"]].groupby(["concept", "renamed_to"]).size().sort_values(ascending=False).head(10).reset_index().astype(str).values.tolist()
(OUT / "data_quality_summary.json").write_text(json.dumps(R, indent=1, default=str))
print(json.dumps(R, indent=1, default=str)[:6000])
