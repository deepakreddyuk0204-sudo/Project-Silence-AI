"""Unit tests for the HTML -> blocks parser (SYNTHETIC fixtures)."""
from silence_ai.preprocessing.html_parser import parse_html_blocks, split_sentences

SYNTH = b"""<html><head><style>p{}</style></head><body>
<div style="display:none"><ix:header>hidden xbrl header text</ix:header></div>
<p><b>Item 1A. Risk Factors</b></p>
<p>Our business is subject to many risks that could adversely affect results and the
value of our securities in a material way that</p>
<p>continues on the next page after a page break.</p>
<table><tr><td><p>Net income</p></td><td>$</td><td>1,234</td></tr>
<tr><td>Total assets</td><td>99,999</td></tr></table>
<p>Second paragraph. It has two sentences.</p>
<script>alert('x')</script>
</body></html>"""


def test_hidden_and_script_removed():
    texts = [b.text for b in parse_html_blocks(SYNTH)]
    assert not any("hidden xbrl" in t for t in texts)
    assert not any("alert" in t for t in texts)


def test_source_newlines_do_not_split_paragraphs_and_page_split_merged():
    blocks = parse_html_blocks(SYNTH)
    merged = [b for b in blocks if "continues on the next page" in b.text]
    assert len(merged) == 1
    assert merged[0].text.startswith("Our business is subject")
    assert "merged_page_split" in merged[0].flags


def test_table_rows_flagged_and_kept_whole():
    blocks = parse_html_blocks(SYNTH)
    rows = [b for b in blocks if b.is_table]
    assert len(rows) == 2
    assert "Net income" in rows[0].text and "1,234" in rows[0].text


def test_bold_heading_detected():
    blocks = parse_html_blocks(SYNTH)
    h = [b for b in blocks if b.text == "Item 1A. Risk Factors"][0]
    assert h.is_bold and h.is_heading_like


def test_empty_and_malformed_inputs():
    assert parse_html_blocks(b"") == []
    assert parse_html_blocks(b"   ") == []
    out = parse_html_blocks(b"<p>Unclosed <b>tags <div>and broken <table><tr><td>cells")
    assert isinstance(out, list) and len(out) >= 1


def test_sentence_splitter_handles_abbreviations():
    s = split_sentences("The U.S. economy slowed in 2023. JPMorgan Chase Bank, N.A. is a subsidiary. Interest rates rose sharply during the year.")
    assert len(s) == 3
    assert s[0].startswith("The U.S. economy")
