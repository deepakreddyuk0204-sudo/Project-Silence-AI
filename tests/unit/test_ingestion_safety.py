"""Unit tests for input validation and path safety in ingestion."""
from pathlib import Path

import pytest

from silence_ai.ingestion.filings import cik10, validate_accession
from silence_ai.ingestion.sec_client import url_to_cache_path


def test_cache_path_rejects_non_sec_and_traversal(tmp_path: Path):
    with pytest.raises(ValueError):
        url_to_cache_path("https://evil.example.com/x.htm", tmp_path)
    with pytest.raises(ValueError):
        url_to_cache_path("http://www.sec.gov/Archives/x.htm", tmp_path)
    with pytest.raises(ValueError):
        url_to_cache_path("https://www.sec.gov/Archives/../../etc/passwd", tmp_path)
    p = url_to_cache_path("https://www.sec.gov/Archives/edgar/data/19617/0000019617-24-000225-index.htm", tmp_path)
    assert str(p).startswith(str(tmp_path))


def test_cik_and_accession_validation():
    assert cik10(19617) == "0000019617"
    with pytest.raises(ValueError):
        cik10("abc")
    assert validate_accession("0000019617-24-000225")
    with pytest.raises(ValueError):
        validate_accession("../../x")
