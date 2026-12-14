"""Convert EDGAR HTML filings into an ordered list of text blocks.

Design goals
* Robust to malformed HTML (lxml's forgiving HTML parser).
* Preserve document order and coarse structure: each leaf block element (p, div, li, tr,
  headings) becomes one block; table rows are flagged so numeric tables can be excluded from
  narrative comparison but kept for numeric matching.
* Remove content that is not part of the human-readable filing: scripts, styles, hidden
  inline-XBRL headers (``ix:header``) and ``display:none`` elements.
* Never execute or follow anything in the document (it is untrusted data).

The output is deliberately simple (a list of ``Block`` records) so every later step can point
back to an exact block index in an exact source document (evidence traceability).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from lxml import etree
from lxml import html as lxml_html

BLOCK_TAGS = {
    "p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "table", "br",
    "section", "article", "center", "blockquote", "pre", "dt", "dd", "title", "hr", "body",
    "font_block",
}
CELL_TAGS = {"td", "th"}
DROP_TAGS = {"script", "style", "noscript", "head", "ix:header", "xbrli:context", "xbrli:unit"}

_TABLE_MARK = "\ue000"  # private-use code points: XML-safe markers
_BOLD_MARK = "\ue001"
_WS = re.compile(r"[ \t\r\f\v\u00a0\u2000-\u200b\u202f\u205f\u3000]+")
_TERMINAL = re.compile(r"[\.\:\;\?\!\"”\)\]]\s*$")
_PAGE_NUM = re.compile(r"^(page\s*)?[\-–—]?\s*\d{1,3}\s*[\-–—]?$", re.IGNORECASE)


@dataclass
class Block:
    idx: int
    text: str
    is_table: bool = False
    is_bold: bool = False
    n_chars: int = 0
    flags: list[str] = field(default_factory=list)

    @property
    def is_heading_like(self) -> bool:
        t = self.text
        if self.is_table or len(t) > 220:
            return False
        if self.is_bold:
            return True
        letters = [c for c in t if c.isalpha()]
        if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8 and len(t) < 160:
            return True
        return bool(re.match(r"^\s*(item|part)\s+[0-9ivx]+[a-z]?\b", t, re.IGNORECASE)) and len(t) < 160


def _is_bold(el) -> bool:
    if el.tag in ("b", "strong"):
        return True
    style = (el.get("style") or "").lower().replace(" ", "")
    return "font-weight:bold" in style or "font-weight:700" in style or "font-weight:600" in style


def _hidden(el) -> bool:
    style = (el.get("style") or "").lower().replace(" ", "")
    return "display:none" in style


def normalise_text(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("–", "-").replace("—", "-").replace("•", " ").replace("●", " ")
    return _WS.sub(" ", s).strip()


def parse_html_blocks(raw: bytes, merge_split_paragraphs: bool = True) -> list[Block]:
    """Parse raw HTML bytes into ordered text blocks."""
    if not raw or not raw.strip():
        return []
    try:
        root = lxml_html.document_fromstring(raw)
    except (etree.ParserError, ValueError):
        # Some EDGAR .txt/.htm files declare an encoding lxml rejects; decode leniently.
        root = lxml_html.document_fromstring(raw.decode("utf-8", errors="replace"))

    # 1. Drop non-content and hidden elements.
    to_drop = [el for el in root.iter() if isinstance(el.tag, str) and (el.tag.lower() in DROP_TAGS or _hidden(el))]
    for el in to_drop:
        parent = el.getparent()
        if parent is not None:
            tail = el.tail
            prev = el.getprevious()
            parent.remove(el)
            if tail:  # keep, in document order, the text that followed the removed element
                if prev is not None:
                    prev.tail = (prev.tail or "") + tail
                else:
                    parent.text = (parent.text or "") + tail
    # Remove comments / processing instructions.
    for el in root.iter():
        if not isinstance(el.tag, str):
            el.text = None

    # 2a. Source-code line breaks are not paragraph breaks in HTML: collapse them to spaces so
    #     that only the structural markers inserted below can split blocks.
    for el in root.iter():
        if not isinstance(el.tag, str):
            continue
        if el.tag.lower() == "pre":
            continue
        if el.text and ("\n" in el.text or "\r" in el.text):
            el.text = el.text.replace("\r", " ").replace("\n", " ")
        if el.tail and ("\n" in el.tail or "\r" in el.tail):
            el.tail = el.tail.replace("\r", " ").replace("\n", " ")

    # 2. Mark every element that sits inside a table: block tags there (div/p inside td) must not
    #    split a table row into many pseudo-paragraphs. (Attributes are used rather than a Python
    #    set because lxml element proxies are not stable hash keys.)
    for table in root.iter("table"):
        for el in table.iter():
            if isinstance(el.tag, str) and el is not table:
                el.set("data-silence-intable", "1")

    # 3. Insert structural markers.
    for el in root.iter():
        if not isinstance(el.tag, str):
            continue
        tag = el.tag.lower()
        inside_table = el.get("data-silence-intable") == "1"
        if tag == "tr":
            el.text = "\n" + _TABLE_MARK + (el.text or "")
            el.tail = "\n" + (el.tail or "")
        elif tag in CELL_TAGS:
            el.tail = " | " + (el.tail or "")
        elif tag in BLOCK_TAGS and not inside_table:
            el.text = "\n" + (_BOLD_MARK if _is_bold(el) else "") + (el.text or "")
            el.tail = "\n" + (el.tail or "")
        elif tag in BLOCK_TAGS and inside_table:
            el.tail = " " + (el.tail or "")
        elif _is_bold(el) and el.text:
            el.text = _BOLD_MARK + el.text

    text = root.text_content()
    blocks: list[Block] = []
    for line in text.split("\n"):
        is_table = _TABLE_MARK in line
        stripped = line.replace(_TABLE_MARK, "")
        bold = stripped.lstrip(" \t\u00a0|").startswith(_BOLD_MARK)
        clean = normalise_text(stripped.replace(_BOLD_MARK, ""))
        flags: list[str] = []
        if is_table:
            clean = re.sub(r"(\s*\|\s*)+", " | ", clean).strip(" |")
            # Layout tables: some filers put narrative paragraphs (e.g. bulleted risk text) in
            # single-cell tables. Long, mostly alphabetic rows are treated as narrative.
            digits = sum(ch.isdigit() for ch in clean)
            if len(clean) > 200 and digits / max(len(clean), 1) < 0.08:
                is_table = False
                clean = clean.replace(" | ", " ")
                flags.append("layout_table_text")
        if not clean or _PAGE_NUM.match(clean):
            continue
        blocks.append(Block(idx=len(blocks), text=clean, is_table=is_table, is_bold=bold,
                            n_chars=len(clean), flags=flags))

    if merge_split_paragraphs:
        blocks = _merge_split(blocks)
    return blocks


def _merge_split(blocks: list[Block]) -> list[Block]:
    """Merge a paragraph broken across a page boundary.

    Rule: block A (narrative, not heading) lacks terminal punctuation and the next narrative block
    B starts with a lowercase letter -> A and B are one paragraph. Page furniture between them
    (short repeated headers) is skipped only if it is <= 2 blocks of <= 80 characters.
    """
    out: list[Block] = []
    i = 0
    while i < len(blocks):
        cur = blocks[i]
        j = i + 1
        while (not cur.is_table and len(cur.text) > 60 and not _TERMINAL.search(cur.text) and j < len(blocks)):
            k = j
            skipped = 0
            while k < len(blocks) and skipped < 2 and len(blocks[k].text) <= 80 and not blocks[k].text[:1].islower():
                k += 1
                skipped += 1
            if k < len(blocks) and not blocks[k].is_table and blocks[k].text[:1].islower():
                cur = Block(idx=cur.idx, text=cur.text + " " + blocks[k].text, is_table=False,
                            is_bold=cur.is_bold, flags=cur.flags + ["merged_page_split"])
                j = k + 1
            else:
                break
        cur.n_chars = len(cur.text)
        out.append(cur)
        i = j
    for n, b in enumerate(out):
        b.idx = n
    return out


_SENT_SPLIT = re.compile(
    r"(?<=[\.\?\!])[\"\')\]]*\s+(?=[A-Z\(\"“])"
)
_ABBREV = re.compile(r"\b(?:U\.S|U\.K|E\.U|Inc|Corp|Co|Ltd|No|Nos|vs|e\.g|i\.e|etc|Mr|Ms|Dr|St|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|N\.A|L\.P|L\.L\.C|S\.A|Fed|approx|Rev|Sec|Ch|Art|para|Prof)\.$")


def split_sentences(text: str, min_chars: int = 25) -> list[str]:
    """Rule-based sentence splitter tuned for SEC prose (handles U.S., Inc., N.A., etc.).

    Fragments shorter than ``min_chars`` are merged into the previous sentence.
    """
    parts = _SENT_SPLIT.split(text)
    sents: list[str] = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if sents and (_ABBREV.search(sents[-1]) or len(p) < min_chars or len(sents[-1]) < min_chars):
            sents[-1] = sents[-1] + " " + p
        else:
            sents.append(p)
    return sents
