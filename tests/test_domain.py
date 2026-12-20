import unicodedata

import pytest

from app.domain.errors import AppError
from app.domain.models import (
    Cue,
    CueSource,
    RunStatus,
    Segment,
    SegmentationRules,
    Severity,
    Word,
)
from app.domain.text import normalize_text


def test_rules_defaults_match_claude_md() -> None:
    r = SegmentationRules()
    assert (r.max_chars_per_line, r.max_lines, r.min_duration_ms, r.max_duration_ms) == (42, 2, 833, 7000)
    assert (r.max_cps, r.min_gap_ms, r.pause_ms) == (17.0, 80, 500)
    assert r.max_chars_per_cue == 84


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_chars_per_line": 0},
        {"max_lines": 0},
        {"min_duration_ms": -1},
        {"min_gap_ms": -1},
        {"pause_ms": -1},
        {"max_duration_ms": 833},  # không lớn hơn min_duration_ms
        {"max_cps": 0},
    ],
)
def test_rules_invalid(kwargs) -> None:
    with pytest.raises(ValueError):
        SegmentationRules(**kwargs)


def test_enum_values_are_storage_strings() -> None:
    assert [s.value for s in RunStatus] == ["running", "done", "cancelled", "failed"]
    assert [s.value for s in CueSource] == ["ai", "manual", "imported"]
    assert [s.value for s in Severity] == ["critical", "warning"]
    assert RunStatus("done") is RunStatus.DONE


def test_normalize_text_nfc() -> None:
    decomposed = unicodedata.normalize("NFD", "Tiếng Việt")
    assert decomposed != "Tiếng Việt"
    assert normalize_text(decomposed) == unicodedata.normalize("NFC", "Tiếng Việt")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("  xin   chào  ", "xin chào"),
        ("a\t\tb\nc", "a b c"),
        ("\u00a0trước\u00a0sau ", "trước sau"),  # khoảng trắng không ngắt
        ("", ""),
        ("   ", ""),
    ],
)
def test_normalize_text_whitespace(raw: str, expected: str) -> None:
    assert normalize_text(raw) == expected


def test_word_and_segment_reject_bad_span() -> None:
    with pytest.raises(ValueError):
        Word(idx=0, start_ms=-1, end_ms=10, text="a", probability=0.9)
    with pytest.raises(ValueError):
        Segment(0, 500, 400, "x", -0.2, 0.01, 1.2)
    Word(idx=0, start_ms=100, end_ms=100, text="a", probability=0.9)  # thời lượng 0 được phép


def test_ai_results_are_immutable() -> None:
    w = Word(0, 0, 100, "a", 0.9)
    with pytest.raises(AttributeError):
        w.text = "b"  # type: ignore[misc]


def test_cue_derived_values() -> None:
    cue = Cue(id=1, start_ms=1000, end_ms=3000, text="Xin chào\ncác bạn")
    assert cue.duration_ms == 2000
    assert cue.lines == ["Xin chào", "các bạn"]
    assert cue.char_count == 15
    assert cue.cps == pytest.approx(7.5)
    assert cue.source is CueSource.AI and cue.needs_review is False


def test_cue_cps_non_positive_duration() -> None:
    assert Cue(id=None, start_ms=1000, end_ms=1000, text="abc").cps == 0.0
    assert Cue(id=None, start_ms=1000, end_ms=900, text="abc").cps == 0.0


def test_app_error_keeps_user_message_and_detail() -> None:
    err = AppError("Không đọc được tệp video.", "ffprobe exit 1")
    assert err.user_message == "Không đọc được tệp video."
    assert err.detail == "ffprobe exit 1"
    assert "ffprobe exit 1" in str(err)
