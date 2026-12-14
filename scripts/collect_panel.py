"""Collect the XBRL bank panel P2 (protocol §5): universe from XBRL frames, SIC filter, company facts.

Usage: python scripts/collect_panel.py [--first 2014 --last 2024]

Steps (all official SEC endpoints, cached and resumable):
1. For each year y: https://data.sec.gov/api/xbrl/frames/us-gaap/Deposits/USD/CY{y}Q4I.json
   -> entities with Deposits > 0 at calendar year end y.
2. For each entity: https://data.sec.gov/submissions/CIK##########.json (main page only) -> SIC.
3. Keep SIC 6021/6022/6035/6036 plus the pilot registrants.
4. Download https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json for kept registrants.
Outputs: data/metadata/panel_universe.csv (every entity seen, with SIC and inclusion decision)
"""
import argparse
import sys

import pandas as pd
import yaml

from silence_ai.ingestion.sec_client import SECAccessError, SECClient
from silence_ai.utilities.config import ROOT, path

BANK_SIC = {6021, 6022, 6035, 6036}

ap = argparse.ArgumentParser()
ap.add_argument("--first", type=int, default=2014)
ap.add_argument("--last", type=int, default=2024)
a = ap.parse_args()

c = SECClient()
seen: dict[int, dict] = {}
for y in range(a.first, a.last + 1):
    js = c.fetch_json(f"https://data.sec.gov/api/xbrl/frames/us-gaap/Deposits/USD/CY{y}Q4I.json",
                      meta={"doc_kind": "xbrl_frame", "frame": f"CY{y}Q4I"})
    for d in js["data"]:
        if d.get("val", 0) and d["val"] > 0:
            rec = seen.setdefault(int(d["cik"]), {"cik": int(d["cik"]), "frame_name": d.get("entityName"),
                                                  "years_with_deposits": [], "max_deposits": 0.0})
            rec["years_with_deposits"].append(y)
            rec["max_deposits"] = max(rec["max_deposits"], float(d["val"]))
print(f"{len(seen)} distinct entities reported Deposits > 0 in CY{a.first}-CY{a.last} frames")

pilot = {int(x["expected_cik"]) for x in yaml.safe_load((ROOT / "configs/pilot_companies.yaml").read_text())["companies"]
         if x.get("expected_cik")}
rows = []
for i, (cik, rec) in enumerate(sorted(seen.items())):
    try:
        js = c.fetch_json(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", meta={"cik": cik, "doc_kind": "submissions"})
        sic = int(js.get("sic") or 0)
        name = js.get("name")
    except SECAccessError as exc:
        sic, name = 0, rec["frame_name"]
        print(f"  submissions error {cik}: {exc}", file=sys.stderr)
    include = sic in BANK_SIC or cik in pilot
    rows.append({**rec, "years_with_deposits": " ".join(map(str, rec["years_with_deposits"])), "edgar_name": name,
                 "sic": sic, "included": include,
                 "inclusion_reason": "bank SIC" if sic in BANK_SIC else ("pilot registrant" if cik in pilot else "non-bank SIC")})
    if include:
        try:
            c.fetch(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", meta={"cik": cik, "doc_kind": "companyfacts"})
        except SECAccessError as exc:
            rows[-1]["included"] = False
            rows[-1]["inclusion_reason"] = f"companyfacts unavailable: {exc}"[:120]
    if i % 100 == 0:
        print(f"  {i}/{len(seen)} processed, requests so far {c.n_requests}")
u = pd.DataFrame(rows)
u.to_csv(path("metadata") / "panel_universe.csv", index=False)
print(u["inclusion_reason"].value_counts().to_string())
print(f"requests this run: {c.n_requests}")
