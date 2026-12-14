"""FDIC BankFind Suite API (official public API, https://api.fdic.gov/banks/docs/).

Used for (a) the list of failed insured institutions and (b) the holding-company name of each failed
institution, so failures can be linked to SEC-registered holding companies. The FDIC *website*
(www.fdic.gov) refuses automated clients; it is not accessed. Responses are cached with provenance.
"""

from __future__ import annotations

import json
import time

import requests

from silence_ai.utilities.config import ROOT, load_config, path
from silence_ai.utilities.io import append_jsonl, atomic_write_bytes, sha256_bytes, utc_now

BASE = "https://api.fdic.gov/banks"


def _get(endpoint: str, params: dict, cache_name: str) -> dict:
    cache = path("raw") / "fdic" / cache_name
    if cache.exists():
        return json.loads(cache.read_bytes())
    ua = load_config()["sec"]["user_agent"]
    delay = 2.0
    for _ in range(5):
        r = requests.get(f"{BASE}/{endpoint}", params=params, headers={"User-Agent": ua}, timeout=60)
        if r.status_code == 200:
            atomic_write_bytes(cache, r.content)
            append_jsonl(path("metadata") / "provenance.jsonl", [{
                "url": r.url, "local_path": str(cache.relative_to(ROOT)), "sha256": sha256_bytes(r.content),
                "bytes": len(r.content), "retrieved_utc": utc_now(), "http_status": 200, "doc_kind": f"fdic_{endpoint}"}])
            return r.json()
        time.sleep(delay)
        delay *= 2
    raise RuntimeError(f"FDIC API failed for {endpoint} {params}")


def failures(first_year: int, last_year: int) -> list[dict]:
    js = _get("failures", {"filters": f"FAILYR:[{first_year} TO {last_year}]", "limit": 1000,
                           "sort_by": "FAILDATE", "sort_order": "ASC", "format": "json"},
              f"failures_{first_year}_{last_year}.json")
    return [d["data"] for d in js["data"]]


def institution(cert: int) -> dict | None:
    js = _get("institutions", {"filters": f"CERT:{int(cert)}", "limit": 1, "format": "json",
                               "fields": "CERT,NAME,NAMEHCR,RSSDHCR,CITY,STALP,ACTIVE,INACTIVE,ENDEFYMD"},
              f"institution_{int(cert)}.json")
    return js["data"][0]["data"] if js.get("data") else None
