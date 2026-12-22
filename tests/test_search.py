"""Tìm và thay thế (v1.1, A3 — FR-18): logic thuần + "Thay tất cả" là MỘT thay đổi."""

import unicodedata

from app.domain.models import Cue, CueSource
from app.domain.search import (
    SearchOptions,
    TextMatch,
    find_matches,
    next_match_index,
    replace_all_in_text,
    replace_at,
)
from app.services.editing_service import EditingService

CUES = [
    Cue(1, 0, 1000, "Hamada quật Sekihara xuống sàn", CueSource.AI),
    Cue(2, 1000, 2000, "hamada tung thêm 8 đòn\nlúc Sekihara nằm sàn", CueSource.AI, needs_review=True),
    Cue(3, 2000, 3000, "Đội bàn thắng, an toàn", CueSource.AI),
]


def test_case_insensitive_by_default_and_case_sensitive_option() -> None:
    assert [m.cue_id for m in find_matches(CUES, "HAMADA", SearchOptions())] == [1, 2]
    assert [m.cue_id for m in find_matches(CUES, "Hamada", SearchOptions(case_sensitive=True))] == [1]
    assert find_matches(CUES, "đội", SearchOptions()) == [TextMatch(3, 0, 3)]  # chữ có dấu: Đ ↔ đ


def test_whole_word() -> None:
    assert len(find_matches(CUES, "sàn", SearchOptions())) == 2
    assert len(find_matches(CUES, "seki", SearchOptions())) == 2
    assert find_matches(CUES, "seki", SearchOptions(whole_word=True)) == []
    assert find_matches(CUES, "an", SearchOptions(whole_word=True)) == [TextMatch(3, 15, 17)]


def test_match_on_nfc_even_if_query_is_decomposed() -> None:
    nfd = unicodedata.normalize("NFD", "quật")
    assert nfd != "quật"
    assert find_matches(CUES, nfd, SearchOptions()) == [TextMatch(1, 7, 11)]


def test_empty_query_and_literal_replacement() -> None:
    assert find_matches(CUES, "", SearchOptions()) == []
    assert replace_all_in_text("a.b a.b", ".", r"\1", SearchOptions()) == (r"a\1b a\1b", 2)  # không phải regex
    assert replace_all_in_text("abc", "", "x", SearchOptions()) == ("abc", 0)
    assert replace_at("Hamada quật", 7, 11, "đánh") == "Hamada đánh"


def test_next_match_index_wraps() -> None:
    assert next_match_index(0, None, True) is None
    assert next_match_index(3, None, True) == 0 and next_match_index(3, None, False) == 2
    assert next_match_index(3, 2, True) == 0 and next_match_index(3, 0, False) == 2


def test_plan_replace_all_is_one_change_marking_manual() -> None:
    svc = EditingService(clock=lambda: 42)
    change, n = svc.plan_replace_all(CUES, "sekihara", "Sekihara Yuki", SearchOptions())
    assert n == 2 and change is not None
    assert change.label == "Thay tất cả (2 chỗ)"
    assert [c.id for c in change.before] == [1, 2] and [c.id for c in change.after] == [1, 2]
    assert change.after[1].text == "hamada tung thêm 8 đòn\nlúc Sekihara Yuki nằm sàn"  # giữ xuống dòng
    assert all(c.source is CueSource.MANUAL and c.edited_at == 42 and not c.needs_review for c in change.after)
    assert svc.plan_replace_all(CUES, "không có", "x", SearchOptions()) == (None, 0)
