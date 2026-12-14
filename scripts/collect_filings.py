"""Collect 10-K filings (primary document + Exhibit 13) and XBRL company facts from SEC EDGAR.

Usage:
    python scripts/collect_filings.py --companies configs/pilot_companies.yaml
    python scripts/collect_filings.py --ciks 19617 70858 --first-fy 2019

Resumable: already-downloaded files are served from the cache (data/raw/sec/...), so the
command can be re-run after an interruption.

Outputs:
    data/metadata/company_registry.csv    verified company identities (name, SIC, former names)
    data/metadata/filings_manifest.csv    one row per 10-K / 10-K/A with provenance fields
    data/metadata/documents_manifest.csv  one row per downloaded document (sha256, bytes)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import yaml

from silence_ai.ingestion.filings import annual_reports, documents_to_fetch, filing_index, get_submissions
from silence_ai.ingestion.sec_client import SECAccessError, SECClient
from silence_ai.utilities.config import ROOT, load_config, path
from silence_ai.utilities.io import utc_now


def load_companies(args) -> list[dict]:
    if args.ciks:
        return [{"name": None, "ticker": None, "expected_cik": int(c)} for c in args.ciks]
    spec = yaml.safe_load(Path(args.companies).read_text())
    return spec["companies"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--companies", default=str(ROOT / "configs" / "pilot_companies.yaml"))
    ap.add_argument("--ciks", nargs="*", default=None)
    ap.add_argument("--first-fy", type=int, default=load_config()["sec"]["first_fiscal_year"])
    ap.add_argument("--no-companyfacts", action="store_true")
    ap.add_argument("--tag", default="pilot", help="label stored in manifests (e.g. pilot, panel)")
    args = ap.parse_args()

    client = SECClient()
    meta_dir = path("metadata")
    reg_rows, fil_rows, doc_rows = [], [], []
    for comp in load_companies(args):
        cik = comp.get("expected_cik")
        if not cik:
            reg_rows.append({"cik": None, "input_name": comp.get("name"), "ticker_input": comp.get("ticker"),
                             "edgar_name": None, "sic": None, "sic_description": None,
                             "status": "not_on_edgar_periodic", "former_names": "",
                             "n_10k_since_first_fy": 0, "note": comp.get("note", ""), "verified_utc": utc_now()})
            print(f"SKIP {comp.get('name')}: no SEC CIK for periodic reports ({comp.get('note', '')[:60]})")
            continue
        try:
            meta, filings = get_submissions(client, cik)
        except SECAccessError as exc:
            print(f"ERROR submissions {cik}: {exc}", file=sys.stderr)
            continue
        ar = annual_reports(filings, include_amendments=True)
        ar = ar[ar["fiscal_year"] >= args.first_fy]
        originals = ar[~ar["is_amendment"]]
        last_10k = originals["filingDate"].max()
        reg_rows.append({
            "cik": int(cik), "input_name": comp.get("name"), "ticker_input": comp.get("ticker"),
            "edgar_name": meta["name"], "sic": meta["sic"], "sic_description": meta["sicDescription"],
            "status": "active_filer" if pd.notna(last_10k) and last_10k.year >= 2026 else "stopped_filing_10k",
            "former_names": json.dumps(meta.get("formerNames", [])), "tickers_current": json.dumps(meta["tickers"]),
            "fiscal_year_end": meta["fiscalYearEnd"], "n_10k_since_first_fy": len(originals),
            "last_10k_filing_date": str(last_10k.date()) if pd.notna(last_10k) else "",
            "note": comp.get("note", ""), "verified_utc": utc_now(),
        })
        print(f"{cik} {meta['name']}: {len(originals)} 10-K, {int(ar['is_amendment'].sum())} amendments since FY{args.first_fy}")
        for _, f in ar.iterrows():
            acc = f["accessionNumber"]
            row = {"cik": int(cik), "company": meta["name"], "accession": acc, "form": f["form"],
                   "is_amendment": bool(f["is_amendment"]), "filing_date": str(f["filingDate"].date()),
                   "report_date": str(f["reportDate"].date()) if pd.notna(f["reportDate"]) else "",
                   "fiscal_year": int(f["fiscal_year"]) if pd.notna(f["fiscal_year"]) else None,
                   "acceptance_datetime": f["acceptanceDateTime"], "primary_document": f["primaryDocument"],
                   "is_xbrl": bool(f["isXBRL"]), "is_inline_xbrl": bool(f["isInlineXBRL"]),
                   "tag": args.tag, "index_url": "", "n_documents": 0, "has_ex13": False, "status": "ok"}
            # Amendments are recorded but their documents are not fetched in the pilot: 10-K/A filings
            # are typically Part III or exhibit-only amendments. See DECISIONS.md D-007.
            if f["is_amendment"]:
                row["status"] = "amendment_recorded_not_fetched"
                fil_rows.append(row)
                continue
            try:
                docs = filing_index(client, cik, acc)
                want = documents_to_fetch(docs, f["primaryDocument"])
                row["index_url"] = f"{load_config()['sec']['base_archives']}/{int(cik)}/{acc.replace('-', '')}/{acc}-index.htm"
                for d in want:
                    res = client.fetch(d.url, meta={"cik": int(cik), "accession": acc, "doc_type": d.doc_type,
                                                    "doc_kind": "filing_document"})
                    doc_rows.append({"cik": int(cik), "accession": acc, "fiscal_year": row["fiscal_year"],
                                     "doc_type": d.doc_type, "description": d.description, "filename": d.filename,
                                     "url": d.url, "local_path": str(res.local_path.relative_to(ROOT)),
                                     "sha256": res.sha256, "bytes": res.n_bytes})
                row["n_documents"] = len(want)
                row["has_ex13"] = any(d.doc_type.startswith("EX-13") for d in want)
                if not want:
                    row["status"] = "no_text_document_found"
            except (SECAccessError, ValueError) as exc:
                row["status"] = f"error: {exc}"[:200]
                print(f"  ERROR {acc}: {exc}", file=sys.stderr)
            fil_rows.append(row)
        if not args.no_companyfacts:
            try:
                res = client.fetch(f"{load_config()['sec']['base_data']}/api/xbrl/companyfacts/CIK{int(cik):010d}.json",
                                   meta={"cik": int(cik), "doc_kind": "companyfacts"})
                doc_rows.append({"cik": int(cik), "accession": "", "fiscal_year": None, "doc_type": "XBRL-COMPANYFACTS",
                                 "description": "SEC XBRL company facts API", "filename": res.local_path.name,
                                 "url": res.url, "local_path": str(res.local_path.relative_to(ROOT)),
                                 "sha256": res.sha256, "bytes": res.n_bytes})
            except SECAccessError as exc:
                print(f"  companyfacts unavailable for {cik}: {exc}", file=sys.stderr)

    suffix = "" if args.tag == "pilot" else f"_{args.tag}"
    pd.DataFrame(reg_rows).to_csv(meta_dir / f"company_registry{suffix}.csv", index=False)
    pd.DataFrame(fil_rows).to_csv(meta_dir / f"filings_manifest{suffix}.csv", index=False)
    pd.DataFrame(doc_rows).to_csv(meta_dir / f"documents_manifest{suffix}.csv", index=False)
    print(f"\nDone. HTTP requests this run: {client.n_requests}. Filings: {len(fil_rows)}, documents: {len(doc_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
