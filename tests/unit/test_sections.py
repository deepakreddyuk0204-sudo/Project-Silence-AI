"""Unit tests for Risk Factors section extraction (SYNTHETIC blocks)."""
from silence_ai.preprocessing.html_parser import Block
from silence_ai.preprocessing.sections import find_risk_factors, section_units

LONG = "We face significant risk from changes in interest rates that could reduce our net interest income. " * 8


def mk(texts, bold=()):
    return [Block(idx=i, text=t, is_bold=(i in bold), n_chars=len(t)) for i, t in enumerate(texts)]


def test_toc_entry_skipped_and_real_section_found():
    blocks = mk(["Item 1A. | Risk Factors | 12", "Item 1B. | Unresolved Staff Comments | 30",
                 "Item 1A. Risk Factors", "Market Risk", "Changes in interest rates could hurt us.", LONG, LONG,
                 LONG, LONG, LONG, LONG, LONG, "Item 1B. Unresolved Staff Comments", "None."], bold={2, 3, 4})
    r = find_risk_factors([blocks], min_chars=3000)
    assert r.found and r.start_block == 2 and r.end_block == 12
    units = section_units(blocks, r)
    assert units[0]["unit_type"] == "paragraph" or units[0]["unit_type"] == "headline"
    assert all(u["category"] == "Market Risk" for u in units)


def test_run_in_heading():
    blocks = mk(["Intro text that is long enough to be a paragraph for our purposes here.",
                 "Risk Factors An investment in the Company involves risk, including the possibility that value falls. " + LONG,
                 LONG, LONG, LONG, LONG, "Executive Officers"])
    r = find_risk_factors([blocks], min_chars=3000)
    assert r.found and r.run_in
    units = section_units(blocks, r)
    assert units[0]["text"].startswith("An investment in the Company")


def test_missing_section_is_extraction_failure_not_omission():
    blocks = mk(["Item 7. Management's Discussion", LONG])
    r = find_risk_factors([blocks], min_chars=3000)
    assert not r.found and "no Risk Factors heading" in r.reason
    assert section_units(blocks, r) == []


def test_exhibit_13_document_used_when_10k_only_cross_references():
    tenk = mk(["Item 1A. | Risk Factors", "Information in response to this Item 1A can be found in the Annual Report.",
               "Item 1B. | Unresolved Staff Comments"])
    ex13 = mk(["Risk Factors", LONG, LONG, LONG, LONG, LONG, "Controls and Procedures"])
    r = find_risk_factors([tenk, ex13], min_chars=3000)
    assert r.found and r.doc_index == 1
