"""Systematic literature search for SILENCE AI (Stage 1).

Runs a fixed list of queries against public scholarly APIs (Semantic Scholar Graph API,
Crossref REST API, OpenAlex) and stores every raw response plus a search log, so the
search is reproducible and auditable.

Usage:
    python scripts/literature_search.py            # run all queries
    python scripts/literature_search.py --verify research/verify_list.csv  # verify DOIs/titles

Outputs (in research/search_logs/):
    search_log.csv          one row per (database, query) with date, hit count, status
    raw/<db>_<n>.json       raw API responses
    candidates.csv          de-duplicated candidate records for screening

No personal data is sent: requests carry a generic User-Agent only.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "search_logs"
RAW = OUT / "raw"
UA = "SILENCE-AI-literature-search/0.1 (independent non-commercial research)"

QUERIES = [
    # (topic tag, query string)
    ("omission", "corporate disclosure omission"),
    ("omission", "omitted information financial disclosure firms"),
    ("silence", "strategic silence corporate disclosure"),
    ("silence", "firms stop disclosing information"),
    ("withdrawal", "stopping quarterly earnings guidance"),
    ("withdrawal", "disclosure withdrawal discontinue voluntary disclosure"),
    ("theory", "voluntary disclosure theory discretionary disclosure"),
    ("theory", "information asymmetry corporate disclosure cost of capital"),
    ("quality", "financial reporting transparency disclosure quality"),
    ("selective", "selective disclosure regulation fair disclosure"),
    ("text_change", "changes in annual report text 10-K similarity returns"),
    ("text_change", "year-over-year MD&A modifications"),
    ("textual", "textual analysis annual reports 10-K"),
    ("textual", "text as data finance accounting survey"),
    ("risk_factors", "risk factor disclosures 10-K informativeness"),
    ("risk_factors", "risk factor disclosure changes boilerplate"),
    ("semantic_change", "semantic change detection document versions"),
    ("semantic_change", "sentence embeddings semantic textual similarity"),
    ("missing", "missing XBRL financial data quality"),
    ("anomaly", "disclosure anomaly detection financial reports machine learning"),
    ("distress", "financial distress prediction textual disclosure"),
    ("distress", "bank failure prediction"),
    ("distress", "bankruptcy prediction accounting ratios market"),
    ("fin_nlp", "FinBERT financial sentiment language model"),
    ("fin_nlp", "financial natural language processing large language models annual reports"),
    ("peer", "peer firms disclosure comparison industry benchmark text"),
    ("omission_nlp", "omission detection natural language inference"),
    ("omission_nlp", "detecting missing information in text language models"),
    ("readability", "annual report readability earnings persistence"),
    ("bank_disclosure", "bank risk disclosure annual reports"),
    ("svb", "Silicon Valley Bank failure 2023"),
]


def _get(url: str, params: dict, tries: int = 5) -> requests.Response | None:
    delay = 2.0
    for attempt in range(tries):
        try:
            r = requests.get(url, params=params, headers={"User-Agent": UA}, timeout=30)
        except requests.RequestException as exc:  # network error
            print(f"  network error {exc!r}; retry in {delay}s", file=sys.stderr)
            time.sleep(delay)
            delay *= 2
            continue
        if r.status_code == 429 or r.status_code >= 500:
            print(f"  HTTP {r.status_code}; retry in {delay}s", file=sys.stderr)
            time.sleep(delay)
            delay *= 2
            continue
        return r
    return None


def search_semantic_scholar(q: str, limit: int = 25) -> tuple[str, list[dict], int]:
    r = _get(
        "https://api.semanticscholar.org/graph/v1/paper/search",
        {"query": q, "limit": limit,
         "fields": "title,authors,year,venue,externalIds,abstract,citationCount,publicationTypes,url"},
    )
    if r is None or r.status_code != 200:
        return (f"error:{getattr(r, 'status_code', 'none')}", [], 0)
    js = r.json()
    recs = []
    for p in js.get("data", []) or []:
        ext = p.get("externalIds") or {}
        recs.append({
            "title": p.get("title"), "year": p.get("year"), "venue": p.get("venue"),
            "authors": "; ".join(a.get("name", "") for a in (p.get("authors") or [])),
            "doi": (ext.get("DOI") or "").lower(), "ssrn": ext.get("SSRN") or "",
            "arxiv": ext.get("ArXiv") or "", "citations": p.get("citationCount"),
            "abstract": p.get("abstract") or "", "url": p.get("url") or "",
        })
    return ("ok", recs, js.get("total", len(recs)))


def search_crossref(q: str, rows: int = 25) -> tuple[str, list[dict], int]:
    r = _get(
        "https://api.crossref.org/works",
        {"query.bibliographic": q, "rows": rows,
         "select": "DOI,title,author,issued,container-title,type,is-referenced-by-count"},
    )
    if r is None or r.status_code != 200:
        return (f"error:{getattr(r, 'status_code', 'none')}", [], 0)
    js = r.json()["message"]
    recs = []
    for it in js.get("items", []):
        year = None
        try:
            year = it["issued"]["date-parts"][0][0]
        except (KeyError, IndexError, TypeError):
            pass
        recs.append({
            "title": (it.get("title") or [""])[0], "year": year,
            "venue": (it.get("container-title") or [""])[0],
            "authors": "; ".join(f"{a.get('given', '')} {a.get('family', '')}".strip()
                                 for a in it.get("author", [])),
            "doi": (it.get("DOI") or "").lower(), "ssrn": "", "arxiv": "",
            "citations": it.get("is-referenced-by-count"), "abstract": "", "url": f"https://doi.org/{it.get('DOI')}",
        })
    return ("ok", recs, js.get("total-results", len(recs)))


def search_openalex(q: str, per_page: int = 25) -> tuple[str, list[dict], int]:
    r = _get("https://api.openalex.org/works", {"search": q, "per-page": per_page})
    if r is None or r.status_code != 200:
        return (f"error:{getattr(r, 'status_code', 'none')}", [], 0)
    js = r.json()
    recs = []
    for w in js.get("results", []):
        abstract = ""
        inv = w.get("abstract_inverted_index")
        if inv:
            pos = {}
            for word, idxs in inv.items():
                for i in idxs:
                    pos[i] = word
            abstract = " ".join(pos[i] for i in sorted(pos))
        doi = (w.get("doi") or "").replace("https://doi.org/", "").lower()
        venue = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
        recs.append({
            "title": w.get("title"), "year": w.get("publication_year"), "venue": venue,
            "authors": "; ".join(a["author"]["display_name"] for a in w.get("authorships", [])),
            "doi": doi, "ssrn": "", "arxiv": "", "citations": w.get("cited_by_count"),
            "abstract": abstract, "url": w.get("id") or "",
        })
    return ("ok", recs, js.get("meta", {}).get("count", len(recs)))


DBS = {
    "semantic_scholar": (search_semantic_scholar, 1.5),
    "crossref": (search_crossref, 0.5),
    "openalex": (search_openalex, 1.0),
}


def retry_failed(pause: float = 6.0) -> None:
    """Re-run (database, query) combinations whose raw file has an error status, slowly, then
    rebuild candidates.csv / search_log.csv from ALL raw files (successful ones only)."""
    for f in sorted(RAW.glob("*.json")):
        d = json.loads(f.read_text())
        if d["status"] == "ok":
            continue
        db, qi = d["db"], int(f.stem.split("_")[-1])
        fn = DBS[db][0]
        status, recs, total = fn(QUERIES[qi][1])
        d.update({"status": status, "records": recs, "total": total,
                  "retried_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds")})
        f.write_text(json.dumps(d, indent=1))
        print(f"retry q{qi:02d} {db}: {status} got={len(recs)}")
        time.sleep(pause)
    rebuild_from_raw()


def rebuild_from_raw() -> None:
    log_rows, cands = [], {}
    for f in sorted(RAW.glob("*.json")):
        d = json.loads(f.read_text())
        db, qi = d["db"], int(f.stem.split("_")[-1])
        tag, q = QUERIES[qi]
        log_rows.append({"retrieved_utc": d.get("retried_utc", d["retrieved_utc"]), "database": db, "query_id": qi,
                         "topic": tag, "query": q, "status": d["status"], "total_hits_reported": d["total"],
                         "records_retrieved": len(d["records"]), "raw_file": f"raw/{f.name}"})
        for rank, rec in enumerate(d["records"]):
            key = rec["doi"] or norm_title(rec["title"])
            if not key:
                continue
            c = cands.setdefault(key, {**rec, "found_by": set(), "topics": set(), "best_rank": rank})
            c["found_by"].add(f"{db}:q{qi}")
            c["topics"].add(tag)
            c["best_rank"] = min(c["best_rank"], rank)
            for fld in ("abstract", "doi", "venue", "citations"):
                if not c.get(fld) and rec.get(fld):
                    c[fld] = rec[fld]
    log_rows.sort(key=lambda r: (r["query_id"], r["database"]))
    with open(OUT / "search_log.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(log_rows[0].keys()))
        w.writeheader()
        w.writerows(log_rows)
    fields = ["key", "title", "year", "venue", "authors", "doi", "ssrn", "arxiv", "citations",
              "n_hits", "found_by", "topics", "best_rank", "url", "abstract"]
    with open(OUT / "candidates.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for k, c in cands.items():
            w.writerow({"key": k, **{f: c.get(f, "") for f in fields if f not in
                                     ("key", "found_by", "topics", "n_hits")},
                        "n_hits": len(c["found_by"]), "found_by": " ".join(sorted(c["found_by"])),
                        "topics": " ".join(sorted(c["topics"]))})
    print(f"rebuilt: {len(log_rows)} searches, {len(cands)} unique candidates")


def norm_title(t: str | None) -> str:
    """Normalise a title for comparison: unescape HTML entities, drop tags (<scp>, <i>), keep a-z0-9."""
    import html as _html

    t = re.sub(r"<[^>]+>", " ", _html.unescape(_html.unescape(t or "")))
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def run_search() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    log_rows, cands = [], {}
    today = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    for qi, (tag, q) in enumerate(QUERIES):
        for db, (fn, pause) in DBS.items():
            status, recs, total = fn(q)
            fname = f"{db}_{qi:02d}.json"
            (RAW / fname).write_text(json.dumps({"query": q, "db": db, "retrieved_utc": today,
                                                 "status": status, "total": total, "records": recs},
                                                indent=1))
            log_rows.append({"retrieved_utc": today, "database": db, "query_id": qi, "topic": tag,
                             "query": q, "status": status, "total_hits_reported": total,
                             "records_retrieved": len(recs), "raw_file": f"raw/{fname}"})
            for rank, rec in enumerate(recs):
                key = rec["doi"] or norm_title(rec["title"])
                if not key:
                    continue
                c = cands.setdefault(key, {**rec, "found_by": set(), "topics": set(), "best_rank": rank})
                c["found_by"].add(f"{db}:q{qi}")
                c["topics"].add(tag)
                c["best_rank"] = min(c["best_rank"], rank)
                for f in ("abstract", "doi", "venue", "citations"):
                    if not c.get(f) and rec.get(f):
                        c[f] = rec[f]
            print(f"q{qi:02d} {db:16s} {status:10s} hits={total} got={len(recs)}  [{q}]")
            time.sleep(pause)
    with open(OUT / "search_log.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(log_rows[0].keys()))
        w.writeheader()
        w.writerows(log_rows)
    fields = ["key", "title", "year", "venue", "authors", "doi", "ssrn", "arxiv", "citations",
              "n_hits", "found_by", "topics", "best_rank", "url", "abstract"]
    with open(OUT / "candidates.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for k, c in cands.items():
            w.writerow({"key": k, **{f: c.get(f, "") for f in fields if f not in
                                     ("key", "found_by", "topics", "n_hits")},
                        "n_hits": len(c["found_by"]), "found_by": " ".join(sorted(c["found_by"])),
                        "topics": " ".join(sorted(c["topics"]))})
    print(f"\n{len(cands)} unique candidates written to {OUT / 'candidates.csv'}")


def _openalex_abstract(doi: str) -> tuple[str, str]:
    """Return (abstract, openalex_id) for a DOI from OpenAlex, or ('', '')."""
    if not doi:
        return "", ""
    r = _get(f"https://api.openalex.org/works/https://doi.org/{doi}", {})
    if r is None or r.status_code != 200:
        return "", ""
    w = r.json()
    inv = w.get("abstract_inverted_index") or {}
    pos = {}
    for word, idxs in inv.items():
        for i in idxs:
            pos[i] = word
    return " ".join(pos[i] for i in sorted(pos)), w.get("id", "")


def _arxiv(arxiv_id: str) -> dict | None:
    """Verify an arXiv identifier via the arXiv API (Atom feed)."""
    from lxml import etree

    r = _get("https://export.arxiv.org/api/query", {"id_list": arxiv_id})
    if r is None or r.status_code != 200:
        return None
    ns = {"a": "http://www.w3.org/2005/Atom"}
    root = etree.fromstring(r.content)
    entry = root.find("a:entry", ns)
    if entry is None or entry.find("a:title", ns) is None:
        return None
    return {
        "title": " ".join(entry.find("a:title", ns).text.split()),
        "authors": "; ".join(a.find("a:name", ns).text for a in entry.findall("a:author", ns)),
        "year": entry.find("a:published", ns).text[:4],
        "abstract": " ".join((entry.find("a:summary", ns).text or "").split()),
    }


def verify(list_path: Path) -> None:
    """Verify references (columns: id, doi, title, arxiv, source, theme) against Crossref / arXiv.

    * DOI given -> https://api.crossref.org/works/<doi>; title must match the expected title
      (normalised, or one contains the other) or the row is flagged TITLE_MISMATCH.
    * no DOI -> Crossref bibliographic query; accepted only on an exact normalised title match.
    * arXiv id given and no Crossref record -> arXiv API.
    Abstracts are fetched from OpenAlex (DOI) or arXiv for the literature matrix.
    Writes research/search_logs/verification.csv.
    """
    rows = list(csv.DictReader(open(list_path)))
    out = []
    for row in rows:
        doi, title = (row.get("doi") or "").strip(), (row.get("title") or "").strip()
        rec, how, status = None, "", "NOT_VERIFIED"
        if doi:
            r = _get(f"https://api.crossref.org/works/{doi}", {})
            if r is not None and r.status_code == 200:
                rec, how = r.json()["message"], "crossref_doi"
        if rec is None and title:
            r = _get("https://api.crossref.org/works", {"query.bibliographic": title, "rows": 5})
            if r is not None and r.status_code == 200:
                for it in r.json()["message"]["items"]:
                    if norm_title((it.get("title") or [""])[0]) == norm_title(title):
                        rec, how = it, "crossref_title_exact"
                        break
        res = {"id": row["id"], "theme": row.get("theme", ""), "source": row.get("source", ""),
               "status": "", "how": "", "doi": "", "arxiv": row.get("arxiv", ""), "title": title,
               "authors": "", "year": "", "venue": "", "volume": "", "issue": "", "pages": "",
               "publisher": "", "type": "", "abstract": "", "url": ""}
        if rec is not None:
            got = (rec.get("title") or [""])[0]
            nt, ng = norm_title(title), norm_title(got)
            status = "VERIFIED" if (nt == ng or nt in ng or ng in nt) else "TITLE_MISMATCH"
            try:
                year = rec["issued"]["date-parts"][0][0]
            except (KeyError, IndexError, TypeError):
                year = ""
            res.update({"status": status, "how": how, "doi": (rec.get("DOI") or "").lower(), "title": got,
                        "authors": "; ".join(f"{a.get('family', '')}, {a.get('given', '')}".strip(", ")
                                             for a in rec.get("author", [])),
                        "year": year, "venue": (rec.get("container-title") or [""])[0],
                        "volume": rec.get("volume", ""), "issue": rec.get("issue", ""), "pages": rec.get("page", ""),
                        "publisher": rec.get("publisher", ""), "type": rec.get("type", ""),
                        "url": f"https://doi.org/{(rec.get('DOI') or '').lower()}"})
            res["abstract"], _ = _openalex_abstract(res["doi"])
        elif row.get("arxiv"):
            ax = _arxiv(row["arxiv"])
            if ax and (norm_title(ax["title"]) == norm_title(title) or norm_title(title) in norm_title(ax["title"])):
                res.update({"status": "VERIFIED", "how": "arxiv_api", "title": ax["title"], "authors": ax["authors"],
                            "year": ax["year"], "venue": "arXiv", "type": "preprint", "abstract": ax["abstract"],
                            "url": f"https://arxiv.org/abs/{row['arxiv']}"})
            else:
                res["status"] = "NOT_VERIFIED"
        else:
            res["status"] = "NOT_VERIFIED"
        out.append(res)
        print(f"{res['status']:14s} {res['how']:20s} {row['id']:20s} {res['year']} {res['title'][:70]}")
        time.sleep(0.4)
    with open(OUT / "verification.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    digest = hashlib.sha256((OUT / "verification.csv").read_bytes()).hexdigest()[:12]
    print(f"verification.csv written (sha256 prefix {digest})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", type=Path, default=None)
    ap.add_argument("--retry-failed", action="store_true")
    a = ap.parse_args()
    if a.retry_failed:
        retry_failed()
    elif a.verify:
        verify(a.verify)
    else:
        run_search()
