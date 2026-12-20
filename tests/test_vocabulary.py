"""Từ điển dự án — logic thuần (Vòng 2, A3)."""

import unicodedata

import pytest

from app.domain.vocabulary import MAX_HINT_CHARS, MAX_TERM_CHARS, HintMode, build_hints, format_terms, parse_terms

DICT = "Rizin, Sekihara, Hamada, Akira Shibata, Chiba"


def test_parse_comma_list() -> None:
    assert parse_terms(DICT) == ["Rizin", "Sekihara", "Hamada", "Akira Shibata", "Chiba"]


def test_parse_lines_semicolons_and_spaces() -> None:
    raw = "  Rizin \n\nSekihara;Hamada\r\n  Akira   Shibata  ,, Chiba. \t"
    assert parse_terms(raw) == ["Rizin", "Sekihara", "Hamada", "Akira Shibata", "Chiba"]


def test_parse_dedupes_case_insensitively_keeps_first() -> None:
    assert parse_terms("Rizin, RIZIN, rizin, Chiba") == ["Rizin", "Chiba"]


def test_parse_normalizes_nfc() -> None:
    decomposed = unicodedata.normalize("NFD", "Phẫu thuật")
    assert parse_terms(decomposed) == ["Phẫu thuật"]
    assert parse_terms([decomposed, "Phẫu thuật"]) == ["Phẫu thuật"]  # cùng một mục sau NFC


def test_parse_iterable_of_lines() -> None:
    assert parse_terms(["Rizin, Chiba", "Hamada"]) == ["Rizin", "Chiba", "Hamada"]


def test_parse_empty() -> None:
    assert parse_terms("") == [] and parse_terms(" ,\n; ") == []


def test_parse_rejects_pasted_paragraph() -> None:
    with pytest.raises(ValueError, match="quá dài"):
        parse_terms("x" * (MAX_TERM_CHARS + 1))


def test_format_round_trip() -> None:
    terms = parse_terms(DICT)
    assert parse_terms(format_terms(terms)) == terms


@pytest.mark.parametrize(
    ("mode", "prompt", "hot"),
    [
        (HintMode.BOTH, "Rizin, Chiba.", "Rizin, Chiba"),
        (HintMode.PROMPT, "Rizin, Chiba.", None),
        (HintMode.HOTWORDS, None, "Rizin, Chiba"),
        (HintMode.NONE, None, None),
    ],
)
def test_build_hints_modes(mode: HintMode, prompt: str | None, hot: str | None) -> None:
    hints = build_hints(["Rizin", "Chiba"], mode)
    assert (hints.initial_prompt, hints.hotwords) == (prompt, hot)


def test_build_hints_empty_vocabulary() -> None:
    hints = build_hints([], HintMode.BOTH)
    assert hints.initial_prompt is None and hints.hotwords is None and hints.used_terms == ()


def test_build_hints_truncates_whole_terms() -> None:
    terms = [f"Tên{i:03d}" for i in range(200)]  # 6 ký tự + ", " → ~8 ký tự/mục
    hints = build_hints(terms)
    assert hints.hotwords is not None and len(hints.hotwords) <= MAX_HINT_CHARS
    assert list(hints.used_terms) + list(hints.dropped_terms) == terms
    assert hints.dropped_terms and hints.hotwords.split(", ") == list(hints.used_terms)
