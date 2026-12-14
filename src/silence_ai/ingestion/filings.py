"""Discover company filings and their documents on SEC EDGAR.

Sources (official SEC endpoints, documented at https://www.sec.gov/edgar/sec-api-documentation):
* ``https://data.sec.gov/submissions/CIK##########.json`` — company metadata and filing history
  (the ``recent`` block plus older pages listed under ``files``).
* ``https://www.sec.gov/Archives/edgar/data/<cik>/<acc-no-dashes>/<acc>-index.htm`` — the
  filing index page listing each document with its EDGAR document type (e.g. 10-K, EX-13).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd
from lxml import html as lxml_html

from silence_ai.ingestion.sec_client import SECAccessError, SECClient
from silence_ai.utilities.config import load_config

SUBMISSION_COLS = ["accessionNumber", "filingDate", "reportDate", "acceptanceDateTime", "form",
                   "primaryDocument", "primaryDocDescription", "isXBRL", "isInlineXBRL", "size"]


def cik10(cik: int | str) -> str:
    s = str(int(str(cik).strip()))
    if not s.isdigit() or len(s) > 10:
        raise ValueError(f"Invalid CIK: {cik!r}")
    return s.zfill(10)


def validate_accession(acc: str) -> str:
    if not re.fullmatch(r"\d{10}-\d{2}-\d{6}", acc):
        raise ValueError(f"Invalid accession number: {acc!r}")
    return acc


def get_submissions(client: SECClient, cik: int | str) -> tuple[dict, pd.DataFrame]:
    """Return (company metadata, DataFrame of ALL filings incl. older pages)."""
    base = load_config()["sec"]["base_data"]
    js = client.fetch_json(f"{base}/submissions/CIK{cik10(cik)}.json", meta={"cik": int(cik), "doc_kind": "submissions"})
    frames = [pd.DataFrame(js["filings"]["recent"])]
    for f in js["filings"].get("files", []):
        name = f["name"]
        if not re.fullmatch(r"CIK\d{10}-submissions-\d{3}\.json", name):
            raise ValueError(f"Unexpected submissions page name {name!r}")
        older = client.fetch_json(f"{base}/submissions/{name}", meta={"cik": int(cik), "doc_kind": "submissions_page"})
        frames.append(pd.DataFrame(older))
    df = pd.concat(frames, ignore_index=True)
    for c in SUBMISSION_COLS:
        if c not in df.columns:
            df[c] = None
    df = df[SUBMISSION_COLS].copy()
    df["cik"] = int(cik)
    df["filingDate"] = pd.to_datetime(df["filingDate"], errors="coerce")
    df["reportDate"] = pd.to_datetime(df["reportDate"], errors="coerce")
    meta = {k: js.get(k) for k in ("cik", "name", "sic", "sicDescription", "tickers", "exchanges",
                                    "stateOfIncorporation", "fiscalYearEnd", "category", "entityType")}
    meta["formerNames"] = js.get("formerNames", [])
    return meta, df


def annual_reports(filings: pd.DataFrame, include_amendments: bool = False) -> pd.DataFrame:
    cfg = load_config()["sec"]
    forms = list(cfg["annual_forms"]) + (list(cfg["amendment_forms"]) if include_amendments else [])
    out = filings[filings["form"].isin(forms)].copy()
    # Fiscal year of a 10-K = calendar year of the period-of-report (all pilot banks use Dec FYE;
    # non-December fiscal year ends are handled by the same rule and flagged downstream).
    out["fiscal_year"] = out["reportDate"].dt.year
    out["is_amendment"] = out["form"].str.endswith("/A")
    return out.sort_values(["fiscal_year", "filingDate"]).reset_index(drop=True)


@dataclass
class FilingDocument:
    seq: str
    description: str
    filename: str
    doc_type: str
    size: str
    url: str


def filing_index(client: SECClient, cik: int | str, accession: str) -> list[FilingDocument]:
    """Parse the EDGAR filing index page into a list of documents with their EDGAR types."""
    acc = validate_accession(accession)
    base = load_config()["sec"]["base_archives"]
    folder = f"{base}/{int(cik)}/{acc.replace('-', '')}"
    url = f"{folder}/{acc}-index.htm"
    res = client.fetch(url, meta={"cik": int(cik), "accession": acc, "doc_kind": "filing_index"})
    tree = lxml_html.fromstring(res.local_path.read_bytes())
    docs: list[FilingDocument] = []
    for table in tree.xpath('//table[contains(@class,"tableFile")]'):
        summary = (table.get("summary") or "").lower()
        if "data files" in summary:  # XBRL instance/schema files table; not needed for text
            continue
        for tr in table.xpath(".//tr[td]"):
            tds = tr.xpath("./td")
            if len(tds) < 4:
                continue
            link = tds[2].xpath(".//a/@href")
            fname = tds[2].text_content().strip().split()[0] if tds[2].text_content().strip() else ""
            # Inline-XBRL viewer links look like /ix?doc=/Archives/...; take the real document name.
            if link:
                href = link[0]
                href = href.split("doc=")[-1] if "ix?doc=" in href else href
                fname = href.rsplit("/", 1)[-1]
            if not fname or not re.fullmatch(r"[A-Za-z0-9._\-]+", fname):
                continue
            docs.append(FilingDocument(
                seq=tds[0].text_content().strip(), description=tds[1].text_content().strip(),
                filename=fname, doc_type=tds[3].text_content().strip().upper(),
                size=tds[4].text_content().strip() if len(tds) > 4 else "", url=f"{folder}/{fname}"))
    return docs


def documents_to_fetch(docs: list[FilingDocument], primary_document: str | None) -> list[FilingDocument]:
    """Primary 10-K document plus any Exhibit 13 (annual report incorporated by reference)."""
    cfg = load_config()["sec"]
    ex_types = {t.upper() for t in cfg["exhibit_types_to_fetch"]}
    keep = []
    for d in docs:
        is_text = d.filename.lower().endswith((".htm", ".html", ".txt"))
        if not is_text:
            continue
        if d.doc_type in ("10-K", "10-K405", "10-KT") or (primary_document and d.filename == primary_document) or d.doc_type in ex_types or d.doc_type.startswith("EX-13"):
            keep.append(d)
    # de-duplicate by filename
    seen, out = set(), []
    for d in keep:
        if d.filename not in seen:
            seen.add(d.filename)
            out.append(d)
    return out


__all__ = [
    "FilingDocument",
    "SECAccessError",
    "annual_reports",
    "cik10",
    "documents_to_fetch",
    "filing_index",
    "get_submissions",
    "validate_accession",
]
