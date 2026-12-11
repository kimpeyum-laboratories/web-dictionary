import pytest

from shared.text import normalize_text


@pytest.mark.unit
def test_normalize_text_strips_diaeresis_and_accents():
    assert normalize_text("rüpü") == "rupu"
    assert normalize_text("RÜPÜ") == "rupu"
    assert normalize_text("mapudungún") == "mapudungun"


@pytest.mark.unit
def test_normalize_text_preserves_enye():
    assert normalize_text("ñuke") == "ñuke"
    assert normalize_text("ÑUKE") == "ñuke"
    assert normalize_text("ñi rüpü") == "ñi rupu"


@pytest.mark.unit
def test_normalize_text_trims_whitespace_and_handles_empty():
    assert normalize_text("  rüpü  ") == "rupu"
    assert normalize_text("") == ""
    assert normalize_text("   ") == ""
