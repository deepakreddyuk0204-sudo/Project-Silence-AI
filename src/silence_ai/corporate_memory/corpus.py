"""Corporate Memory Engine (CME), part 1: build the structured disclosure corpus.

For every 10-K filing this produces, with exact pointers back to the source document:
* ``filings``  — one row per filing with extraction-quality fields;
* ``units``    — Risk Factors units (headlines and paragraphs) of the filing;
* ``sentences``— every narrative sentence of the WHOLE filing (primary document + Exhibit 13),
                 flagged ``in_risk_section``. These form the search pool when a later filing's
                 units are checked for omission, so information that moved to another section is
                 found rather than mislabelled as omitted.

Identifiers
* filing_id  = "<cik>_<accession>"
* block_ref  = "<filing_id>:<doc_index>:<block_idx>"  (doc_index 0 = primary 10-K document)
* unit_id    = block_ref of the unit's block
* sentence_id= "<block_ref>:<sentence_no>"
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from silence_ai.preprocessing.html_parser import parse_html_blocks, split_sentences
from silence_ai.preprocessing.sections import find_risk_factors, section_units
from silence_ai.utilities.config import ROOT, load_config


@dataclass
class FilingCorpus:
    filing: dict
    units: list[dict]
    sentences: list[dict]


def build_filing(cik: int, accession: str, fiscal_year: int, filing_date: str,
                 docs: list[dict]) -> FilingCorpus:
    """docs: list of {doc_type, local_path, url, sha256} ordered primary first."""
    cfg = load_config()["text"]
    filing_id = f"{cik}_{accession}"
    parsed = []
    for d in docs:
        raw = (ROOT / d["local_path"]).read_bytes()
        parsed.append(parse_html_blocks(raw))
    rf = find_risk_factors(parsed, min_chars=cfg["risk_section_min_chars"],
                           min_paragraph_chars=cfg["min_paragraph_chars"])
    units: list[dict] = []
    if rf.found:
        for u in section_units(parsed[rf.doc_index], rf, cfg["min_paragraph_chars"]):
            ref = f"{filing_id}:{rf.doc_index}:{u['block_idx']}"
            units.append({"unit_id": ref, "filing_id": filing_id, "cik": cik, "fiscal_year": fiscal_year,
                          "doc_index": rf.doc_index, "block_idx": u["block_idx"], "unit_type": u["unit_type"],
                          "category": u["category"], "headline": u["headline"], "text": u["text"],
                          "n_chars": len(u["text"]), "source_url": docs[rf.doc_index]["url"]})
    sentences: list[dict] = []
    total_narr_chars = 0
    for di, blocks in enumerate(parsed):
        in_rf_range = (rf.found and di == rf.doc_index)
        for b in blocks:
            if b.is_table or b.n_chars < 40:
                continue
            total_narr_chars += b.n_chars
            in_risk = bool(in_rf_range and rf.start_block <= b.idx < rf.end_block)
            for si, s in enumerate(split_sentences(b.text)):
                if len(s) < 25:
                    continue
                sentences.append({"sentence_id": f"{filing_id}:{di}:{b.idx}:{si}", "filing_id": filing_id,
                                  "doc_index": di, "block_idx": b.idx, "sent_no": si,
                                  "in_risk_section": in_risk, "text": s[:2000]})
    filing = {
        "filing_id": filing_id, "cik": cik, "accession": accession, "fiscal_year": fiscal_year,
        "filing_date": filing_date, "n_documents": len(docs),
        "doc_types": ";".join(d["doc_type"] for d in docs),
        "doc_sha256": ";".join(d["sha256"] for d in docs),
        "risk_found": rf.found, "risk_doc_index": rf.doc_index, "risk_start_block": rf.start_block,
        "risk_end_block": rf.end_block, "risk_start_text": rf.start_text[:120], "risk_end_text": rf.end_text[:120],
        "risk_run_in_heading": rf.run_in, "risk_chars": rf.n_chars, "risk_n_units": len(units),
        "risk_reason": rf.reason, "n_candidates": len(rf.candidates),
        "total_narrative_chars": total_narr_chars, "n_sentences": len(sentences),
        "n_risk_sentences": sum(s["in_risk_section"] for s in sentences),
        "extraction_ok": bool(rf.found and total_narr_chars > 50_000),
    }
    return FilingCorpus(filing, units, sentences)


def build_corpus(documents_manifest: pd.DataFrame, filings_manifest: pd.DataFrame,
                 out_dir: Path) -> dict[str, pd.DataFrame]:
    out_dir.mkdir(parents=True, exist_ok=True)
    docs = documents_manifest[documents_manifest["doc_type"] != "XBRL-COMPANYFACTS"].copy()
    fm = filings_manifest[~filings_manifest["is_amendment"]].set_index("accession")
    F, U, S = [], [], []
    for (cik, acc), g in docs.groupby(["cik", "accession"], sort=True):
        g = g.assign(_ex=g["doc_type"].str.startswith("EX")).sort_values(["_ex", "filename"])
        meta = fm.loc[acc]
        fc = build_filing(int(cik), acc, int(meta["fiscal_year"]), str(meta["filing_date"]),
                          g[["doc_type", "local_path", "url", "sha256"]].to_dict("records"))
        F.append(fc.filing)
        U.extend(fc.units)
        S.extend(fc.sentences)
        print(f"{cik} FY{fc.filing['fiscal_year']} risk_found={fc.filing['risk_found']} units={len(fc.units)} "
              f"sentences={len(fc.sentences)} risk_sentences={fc.filing['n_risk_sentences']}")
    tables = {"filings": pd.DataFrame(F), "units": pd.DataFrame(U), "sentences": pd.DataFrame(S)}
    for name, df in tables.items():
        df.to_parquet(out_dir / f"{name}.parquet", index=False)
    return tables
