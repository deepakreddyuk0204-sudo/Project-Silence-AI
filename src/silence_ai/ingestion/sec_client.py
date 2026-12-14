"""Polite, cached, resumable HTTP client for SEC EDGAR.

Implements the SEC fair-access requirements as documented at
https://www.sec.gov/os/accessing-edgar-data : a declared User-Agent, and no more than
10 requests per second (we default to 4). Every successful download is

* cached under data/raw/sec/ at a path derived from the URL (so re-runs do not re-download),
* written atomically (``.part`` then rename), so interrupted runs resume cleanly,
* recorded in data/metadata/provenance.jsonl with URL, SHA-256, size and retrieval time.

Downloaded content is treated as untrusted data: it is stored and parsed, never executed.
"""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import requests

from silence_ai.utilities.config import ROOT, load_config, path
from silence_ai.utilities.io import append_jsonl, atomic_write_bytes, sha256_bytes, sha256_file, utc_now

ALLOWED_HOSTS = {"data.sec.gov", "www.sec.gov"}


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


class SECAccessError(RuntimeError):
    """Raised when SEC returns a non-retryable error or retries are exhausted."""


@dataclass
class FetchResult:
    url: str
    local_path: Path
    sha256: str
    n_bytes: int
    from_cache: bool
    status: int


class RateLimiter:
    """Simple thread-safe minimum-interval limiter."""

    def __init__(self, max_rps: float):
        self.min_interval = 1.0 / max(max_rps, 0.1)
        self._lock = threading.Lock()
        self._last = 0.0

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            sleep_for = self._last + self.min_interval - now
            if sleep_for > 0:
                time.sleep(sleep_for)
            self._last = time.monotonic()


def url_to_cache_path(url: str, root: Path) -> Path:
    """Map an SEC URL to a safe local path under ``root``.

    Rejects non-SEC hosts and any path component that could escape the cache directory.
    """
    u = urlparse(url)
    if u.scheme != "https" or u.netloc not in ALLOWED_HOSTS:
        raise ValueError(f"Refusing non-SEC URL: {url}")
    parts = [p for p in u.path.split("/") if p]
    for p in parts:
        if p in (".", "..") or not re.fullmatch(r"[A-Za-z0-9._\-]+", p):
            raise ValueError(f"Unsafe path component {p!r} in {url}")
    if not parts:
        raise ValueError(f"Empty path in {url}")
    return root.joinpath(u.netloc, *parts)


class SECClient:
    def __init__(self, user_agent: str | None = None, max_rps: float | None = None,
                 cache_root: Path | None = None, provenance_path: Path | None = None):
        cfg = load_config()["sec"]
        self.user_agent = user_agent or cfg["user_agent"]
        self.limiter = RateLimiter(max_rps or cfg["max_rps"])
        self.timeout = cfg["timeout_s"]
        self.max_retries = cfg["max_retries"]
        self.backoff = cfg["backoff_base_s"]
        self.cache_root = cache_root or (path("raw") / "sec")
        self.provenance_path = provenance_path or (path("metadata") / "provenance.jsonl")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.user_agent, "Accept-Encoding": "gzip, deflate"})
        self.n_requests = 0

    def fetch(self, url: str, *, force: bool = False, meta: dict | None = None) -> FetchResult:
        """Return the cached file for ``url``, downloading it first if needed."""
        local = url_to_cache_path(url, self.cache_root)
        if local.exists() and not force:
            return FetchResult(url, local, sha256_file(local), local.stat().st_size, True, 200)
        delay = self.backoff
        last_err: str = ""
        for attempt in range(1, self.max_retries + 1):
            self.limiter.wait()
            self.n_requests += 1
            try:
                r = self.session.get(url, timeout=self.timeout)
            except requests.RequestException as exc:
                last_err = repr(exc)
            else:
                if r.status_code == 200:
                    data = r.content
                    atomic_write_bytes(local, data)
                    digest = sha256_bytes(data)
                    append_jsonl(self.provenance_path, [{
                        "url": url, "local_path": _rel(local),
                        "sha256": digest, "bytes": len(data), "retrieved_utc": utc_now(),
                        "http_status": 200, "content_type": r.headers.get("Content-Type", ""),
                        "user_agent_declared": True, **(meta or {}),
                    }])
                    return FetchResult(url, local, digest, len(data), False, 200)
                if r.status_code == 404:
                    raise SECAccessError(f"404 Not Found: {url}")
                if r.status_code == 403:
                    # SEC returns 403 when the request is deemed automated without a valid UA
                    # or when rate limits are exceeded. Back off hard; never try to evade it.
                    last_err = "403 Forbidden"
                    delay = max(delay, 10.0)
                elif r.status_code == 429 or r.status_code >= 500:
                    last_err = f"HTTP {r.status_code}"
                else:
                    raise SECAccessError(f"HTTP {r.status_code} for {url}")
            time.sleep(delay)
            delay *= 2
        raise SECAccessError(f"Giving up on {url} after {self.max_retries} attempts: {last_err}")

    def fetch_json(self, url: str, **kw):
        import json

        res = self.fetch(url, **kw)
        return json.loads(res.local_path.read_bytes())
