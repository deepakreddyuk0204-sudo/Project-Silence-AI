# Security Review (2026-12-12)

Scope: data ingestion, local storage, API, frontend, dependencies, secrets.

| Area | Control | Status / evidence |
|------|---------|-------------------|
| Secrets | No credentials needed; `.env` gitignored; `.env.example` holds no secrets; SEC UA generic (no personal email) | Verified 2026-12-12: only `.env.example` tracked; `git grep` for key/secret/password/token assignments returned no matches |
| Network egress | Ingestion restricted to `https://data.sec.gov`, `https://www.sec.gov` (`url_to_cache_path` allow-list) and the FDIC API; rate limited (4 req/s) | Unit tests `test_ingestion_safety.py` |
| Path traversal | Cache paths derived from URLs with component regex; API never builds paths from request input; figure names regex-checked | Unit + API tests |
| Untrusted content | Filings parsed as data with lxml; scripts/styles/hidden elements dropped; never executed; frontend inserts text with `textContent` only (no `innerHTML`) | Code review of `frontend/app.js` |
| Input validation | Typed path params, regex IDs, bounded pagination, label enums, Pydantic models with length limits | `tests/integration/test_api.py` |
| Write endpoints | Only `POST /api/annotations` (append-only JSONL, validated); rejects AI-like annotator IDs | API tests |
| CORS | Limited to `http://127.0.0.1:8000` / `localhost:8000` | `backend/app.py` |
| Deployment | Binds to 127.0.0.1 by default; **no authentication** — must not be exposed publicly as is | Documented limitation |
| Pickle | TF-IDF vectoriser stored with pickle; loaded only from project-generated files | Comment in `lexical.py`; do not load third-party pickles |
| Dependencies | Locked in `uv.lock`; scanned with `uvx pip-audit` against `uv export --frozen` (2026-12-12) | **Executed: no known vulnerabilities found** (local package `silence-ai` not on PyPI, skipped) |
| Model downloads | One model from Hugging Face (`all-MiniLM-L6-v2`, Apache-2.0) | Pinned by name; revision not pinned (improvement) |
