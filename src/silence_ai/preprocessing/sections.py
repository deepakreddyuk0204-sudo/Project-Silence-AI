"""Locate the Risk Factors section (Form 10-K Item 1A) in parsed filing documents.

Why this is non-trivial
* Many 10-Ks contain the phrase "Risk Factors" in the table of contents, in cross-references
  ("see Item 1A. Risk Factors") and in unrelated phrases ("market risk factors").
* Some registrants (e.g. Wells Fargo, U.S. Bancorp) incorporate the annual report by reference:
  the 10-K's Item 1A only points to Exhibit 13, where the section is titled "Risk Factors".
* Others (e.g. Citigroup) structure the 10-K as an annual report with a "RISK FACTORS" heading
  and a Form 10-K cross-reference index.

Approach (transparent rules, every decision recorded)
1. Start candidates: short blocks whose normalised text is exactly an Item 1A / Risk Factors
   heading (no page numbers, not "(continued)").
2. For each start, the end is the first later short block matching a known next-section
   heading (Item 1B/1C/2, Unresolved Staff Comments, Cybersecurity, Properties, Managing Global
   Risk, Controls and Procedures, ...).
3. Among candidates, choose the longest span with at least ``min_chars`` narrative characters.
   If none qualifies the result is an explicit ``extraction_failure`` (never an omission).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from silence_ai.preprocessing.html_parser import Block

_START = re.compile(
    r"^(part\s+i\s+)?(item\s*1a\s*[\.\:\-]?\s*)?risk\s+factors\s*[\.\:]?$", re.IGNORECASE)
# Run-in heading: the heading shares a block with the first paragraph ("Risk Factors An investment
# in the Company involves risk ..."), as in some U.S. Bancorp annual reports.
_RUN_IN = re.compile(r"^(?i:risk\s+factors)\s+(?=[A-Z])")
_CONTINUED = re.compile(r"risk\s+factors\s*\(continued\)", re.IGNORECASE)
_END_PATTERNS = [
    r"^item\s*1b\b", r"^unresolved\s+staff\s+comments\b",
    r"^item\s*1c\b", r"^cybersecurity\.?$",
    r"^item\s*2\b", r"^properties\.?$",
    r"^item\s*3\b", r"^legal\s+proceedings\.?$",
    r"^item\s*7\b", r"^management'?s\s+discussion\s+and\s+analysis",
    r"^managing\s+global\s+risk", r"^controls\s+and\s+procedures\.?$",
    r"^disclosure\s+controls\s+and\s+procedures", r"^selected\s+financial\s+data\.?$",
    r"^executive\s+officers", r"^managing\s+committee", r"^(board\s+of\s+)?directors$", r"^glossary", r"^supplemental\s+(financial\s+)?(data|information)",
    r"^financial\s+statements", r"^report\s+of\s+independent", r"^forward[\-\s]looking\s+statements\.?$",
    r"^market\s+for\s+(the\s+)?registrant",
    # Citigroup (FY2020+) places these sections between RISK FACTORS and Managing Global Risk.
    r"^sustainability\s+and\s+(other\s+)?esg\s+matters", r"^human\s+capital\s+resources",
]
_END = re.compile("|".join(_END_PATTERNS), re.IGNORECASE)


def _norm_heading(text: str) -> str:
    t = text.replace("|", " ")
    t = re.sub(r"\s+", " ", t).strip().strip(".").strip()
    return t


def _looks_like_toc(text: str) -> bool:
    # ToC rows carry page numbers like "| 6-28" or end with digits.
    return bool(re.search(r"\|\s*\d+(\s*[\-–]\s*\d+)?\s*$", text)) or bool(re.search(r"\s\d{1,3}(\s*-\s*\d{1,3})?$", text))


@dataclass
class SectionResult:
    found: bool
    doc_index: int | None = None          # which document of the filing (0 = primary, 1.. = exhibits)
    start_block: int | None = None
    end_block: int | None = None
    start_text: str = ""
    end_text: str = ""
    n_chars: int = 0
    n_paragraphs: int = 0
    reason: str = ""
    run_in: bool = False
    candidates: list[dict] = field(default_factory=list)


def find_risk_factors(docs_blocks: list[list[Block]], min_chars: int = 5000,
                      min_paragraph_chars: int = 80) -> SectionResult:
    """Find Item 1A Risk Factors across the documents of one filing."""
    cands = []
    for di, blocks in enumerate(docs_blocks):
        for b in blocks:
            if _CONTINUED.search(b.text):
                continue
            run_in = bool(len(b.text) > 120 and not b.is_table and _RUN_IN.match(b.text))
            if len(b.text) > 120 and not run_in:
                continue
            h = _norm_heading(b.text)
            if not run_in and (not _START.match(h) or _looks_like_toc(b.text)):
                continue
            # find end
            end_idx, end_text = None, ""
            for e in blocks[b.idx + 1:]:
                if len(e.text) <= 120 and _END.search(_norm_heading(e.text)) and not _looks_like_toc(e.text):
                    end_idx, end_text = e.idx, e.text
                    break
            if end_idx is None:
                end_idx, end_text = len(blocks), "<end of document>"
            first = b.idx if run_in else b.idx + 1
            span = [x for x in blocks[first:end_idx] if not x.is_table]
            n_chars = sum(x.n_chars for x in span)
            n_par = sum(1 for x in span if x.n_chars >= min_paragraph_chars)
            cands.append({"doc_index": di, "start": b.idx, "end": end_idx, "run_in": run_in,
                          "start_text": b.text[:120] if not run_in else "Risk Factors (run-in heading)",
                          "end_text": end_text, "n_chars": n_chars, "n_paragraphs": n_par})
    good = [c for c in cands if c["n_chars"] >= min_chars]
    if not good:
        why = "no Risk Factors heading found" if not cands else (
            f"best candidate too short ({max(c['n_chars'] for c in cands)} chars < {min_chars})")
        return SectionResult(found=False, reason=why, candidates=cands)
    # Prefer spans that end at a recognised heading over spans that run to the end of a document.
    best = max(good, key=lambda c: (c["end_text"] != "<end of document>", c["n_chars"]))
    return SectionResult(found=True, doc_index=best["doc_index"], start_block=best["start"],
                         end_block=best["end"], start_text=best["start_text"], end_text=best["end_text"],
                         n_chars=best["n_chars"], n_paragraphs=best["n_paragraphs"],
                         reason="ok", run_in=best["run_in"], candidates=cands)


def section_units(blocks: list[Block], res: SectionResult, min_paragraph_chars: int = 80) -> list[dict]:
    """Return the narrative units of a found section with their governing risk-factor heading.

    Unit types: ``headline`` (bold risk-factor title sentence, >= 40 chars) and ``paragraph``.
    Short headings (< 40 chars, e.g. "Credit Risk") become the ``category`` context.
    """
    if not res.found:
        return []
    units, category, headline = [], "", ""
    first = res.start_block if res.run_in else res.start_block + 1
    # Repeated short lines (running page headers such as the company name) are page furniture.
    from collections import Counter
    short_counts = Counter(b.text for b in blocks[first: res.end_block] if len(b.text) < 80)
    furniture = {t for t, n in short_counts.items() if n >= 3}
    for b in blocks[first: res.end_block]:
        if b.is_table or _CONTINUED.search(b.text) or b.text in furniture:
            continue
        if res.run_in and b.idx == res.start_block:
            b = Block(idx=b.idx, text=_RUN_IN.sub("", b.text), is_table=False, is_bold=False,
                      n_chars=len(_RUN_IN.sub("", b.text)), flags=b.flags + ["run_in_heading_removed"])
        if b.is_heading_like and len(b.text) < 40:
            category = b.text
            continue
        if b.is_bold and len(b.text) >= 40 and len(b.text) <= 600:
            headline = b.text
            units.append({"block_idx": b.idx, "unit_type": "headline", "text": b.text,
                          "category": category, "headline": headline})
            continue
        if b.n_chars >= min_paragraph_chars:
            units.append({"block_idx": b.idx, "unit_type": "paragraph", "text": b.text,
                          "category": category, "headline": headline})
    return units
