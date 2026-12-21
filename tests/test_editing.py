"""Logic sửa cue thuần (Vòng 2, C3)."""

import unicodedata

import pytest

from app.domain.editing import (
    EditError,
    change_timing,
    edit_text,
    find_overlaps,
    mark_reviewed,
    merge_cues,
    new_cue_at,
    normalize_cue_text,
    shift_cues,
    split_cue,
)
from app.domain.models import Cue, CueSource, Word

NOW = 1_800_000_000_000
AI = Cue(7, 1_000, 3_000, "Sekihara được đưa khỏi\nvô đài bằng cáng", CueSource.AI, 11, True)


def _words(text: str, start: int, step: int, seg_id: int = 11) -> list[tuple[int, Word]]:
    return [(seg_id, Word(i, start + i * step, start + (i + 1) * step, w, 0.9)) for i, w in enumerate(text.split())]


# ---------- sửa nội dung / giờ / đánh dấu đã xem ----------


def test_edit_text_marks_manual_and_clears_review() -> None:
    edited = edit_text(AI, "  Sekihara được   đưa khỏi \n\n võ đài bằng cáng ", NOW)
    assert edited.text == "Sekihara được đưa khỏi\nvõ đài bằng cáng"
    assert (edited.source, edited.needs_review, edited.edited_at) == (CueSource.MANUAL, False, NOW)
    assert (edited.id, edited.start_ms, edited.end_ms, edited.segment_id) == (7, 1_000, 3_000, 11)
    assert AI.text.startswith("Sekihara") and AI.source is CueSource.AI  # đầu vào không bị sửa


def test_normalize_cue_text_nfc() -> None:
    assert normalize_cue_text(unicodedata.normalize("NFD", "võ đài")) == "võ đài"
    assert normalize_cue_text("a\r\nb\rc") == "a\nb\nc"


def test_change_timing_keeps_source() -> None:
    moved = change_timing(AI, 1_100, 2_900, NOW)
    assert (moved.start_ms, moved.end_ms, moved.source, moved.needs_review, moved.edited_at) == (
        1_100, 2_900, CueSource.AI, True, NOW,
    )  # fmt: skip
    assert moved.is_edited and not AI.is_edited


@pytest.mark.parametrize(("start", "end"), [(-1, 500), (2_000, 2_000), (2_000, 1_000)])
def test_change_timing_rejects_invalid(start: int, end: int) -> None:
    with pytest.raises(EditError):
        change_timing(AI, start, end, NOW)


def test_mark_reviewed_is_not_an_edit() -> None:
    reviewed = mark_reviewed(AI)
    assert not reviewed.needs_review and reviewed.edited_at is None and reviewed.source is CueSource.AI


# ---------- tách ----------


def test_split_uses_word_timestamps() -> None:
    cue = Cue(1, 1_000, 2_000, "và được phẫu thuật khẩn cấp", CueSource.AI, 11)
    words = _words("và được phẫu thuật khẩn cấp", 1_000, 150, seg_id=11)
    pos = cue.text.index("khẩn")
    a, b = split_cue(cue, pos, NOW, words)
    assert (a.text, b.text) == ("và được phẫu thuật", "khẩn cấp")
    assert a.end_ms == b.start_ms == 1_600  # start của "khẩn" (từ thứ 5)
    assert (a.id, b.id, a.source, b.source) == (1, None, CueSource.AI, CueSource.AI)
    assert a.edited_at == b.edited_at == NOW and (a.start_ms, b.end_ms) == (1_000, 2_000)


def test_split_second_half_takes_segment_of_its_first_word() -> None:
    cue = Cue(1, 0, 1_000, "câu một. câu hai", CueSource.AI, 11)
    words = _words("câu một.", 0, 200, seg_id=11) + [(12, Word(0, 500, 700, "câu", 0.9)), (12, Word(1, 700, 900, "hai", 0.9))]
    a, b = split_cue(cue, cue.text.index("câu hai"), NOW, words)
    assert (a.segment_id, b.segment_id, b.start_ms) == (11, 12, 500)


def test_split_inside_a_word_counts_it_for_second_half() -> None:
    cue = Cue(1, 0, 600, "một hai ba", CueSource.AI, 11)
    words = _words("một hai ba", 0, 200)
    a, b = split_cue(cue, cue.text.index("ai"), NOW, words)  # "một h|ai ba"
    assert (a.text, b.text, b.start_ms) == ("một h", "ai ba", 200)


def test_split_falls_back_to_char_ratio_when_text_edited() -> None:
    cue = Cue(1, 0, 1_000, "aaaa bbbbbbbbbbbb", CueSource.MANUAL)  # 4 : 12 ký tự (không tính dấu cách)
    a, b = split_cue(cue, 5, NOW, _words("x y z", 0, 100))  # số từ không khớp → theo tỷ lệ ký tự
    assert a.end_ms == b.start_ms == 250
    assert b.source is CueSource.MANUAL


@pytest.mark.parametrize("pos", [0, len(AI.text), 1_000])
def test_split_at_edges_rejected(pos: int) -> None:
    with pytest.raises(EditError, match="Đặt con trỏ"):
        split_cue(AI, pos, NOW)


def test_split_keeps_halves_non_empty_duration() -> None:
    cue = Cue(1, 0, 2, "a b")
    a, b = split_cue(cue, 2, NOW)
    assert a.duration_ms >= 1 and b.duration_ms >= 1


def test_split_leaves_min_gap_between_halves() -> None:
    cue = Cue(1, 0, 1_000, "aaaa bbbbbbbbbbbb", CueSource.MANUAL)  # mốc chia 250 ms
    a, b = split_cue(cue, 5, NOW, min_gap_ms=80)
    assert (a.start_ms, a.end_ms, b.start_ms, b.end_ms) == (0, 170, 250, 1_000)
    a, b = split_cue(cue, 5, NOW, min_gap_ms=250)  # nửa đầu không đủ chỗ → giữ sát, thời lượng vẫn dương
    assert a.end_ms == b.start_ms == 250


# ---------- gộp ----------


def test_merge_two_ai_cues() -> None:
    first = Cue(1, 0, 1_000, "Theo Rizin,\nanh mất", CueSource.AI, 11, False)
    second = Cue(2, 1_080, 2_000, "ý thức.", CueSource.AI, 12, True)
    merged = merge_cues(second, first, NOW)  # thứ tự đầu vào không quan trọng
    assert (merged.id, merged.start_ms, merged.end_ms, merged.text) == (1, 0, 2_000, "Theo Rizin, anh mất ý thức.")
    assert (merged.source, merged.needs_review, merged.segment_id, merged.edited_at) == (CueSource.AI, True, 11, NOW)


def test_merge_with_manual_is_manual_and_accepts_wrapped_text() -> None:
    merged = merge_cues(Cue(1, 0, 1_000, "a"), Cue(2, 1_000, 2_000, "b", CueSource.MANUAL), NOW, text="a\nb")
    assert merged.source is CueSource.MANUAL and merged.text == "a\nb"


# ---------- thêm dòng ----------


def test_new_cue_at_default_and_clamped() -> None:
    cue = new_cue_at(5_000, NOW)
    assert (cue.id, cue.start_ms, cue.end_ms, cue.text, cue.source, cue.edited_at) == (
        None, 5_000, 7_000, "", CueSource.MANUAL, NOW,
    )  # fmt: skip
    assert new_cue_at(5_000, NOW, next_start_ms=6_000).end_ms == 6_000
    assert new_cue_at(40_000, NOW, media_end_ms=41_317).end_ms == 41_317


def test_new_cue_at_no_room() -> None:
    with pytest.raises(EditError, match="Không đủ chỗ"):
        new_cue_at(5_000, NOW, next_start_ms=5_100)


# ---------- dịch mốc ----------


def test_shift_cues() -> None:
    cues = [Cue(1, 500, 1_000, "a"), Cue(2, 2_000, 3_000, "b")]
    shifted = shift_cues(cues, -500, NOW)
    assert [(c.start_ms, c.end_ms, c.edited_at) for c in shifted] == [(0, 500, NOW), (1_500, 2_500, NOW)]
    assert cues[0].start_ms == 500
    with pytest.raises(EditError, match="trước 00:00:00,000"):
        shift_cues(cues, -501, NOW)
    assert shift_cues(cues, 0, NOW) == cues


def test_find_overlaps() -> None:
    a, b, c = Cue(1, 0, 1_000, "a"), Cue(2, 900, 2_000, "b"), Cue(3, 2_000, 3_000, "c")
    assert find_overlaps([c, b, a]) == [(a, b)]
