"""CueTimeline (Vòng 2, C2) — thuần Python."""

import random

import pytest

from app.domain.models import Cue
from app.services.timeline import CueTimeline

CUES = [Cue(3, 5_000, 7_000, "ba"), Cue(1, 1_000, 2_000, "một"), Cue(2, 2_000, 4_000, "hai")]


@pytest.fixture
def tl() -> CueTimeline:
    return CueTimeline(CUES)


def test_sorted_by_start(tl: CueTimeline) -> None:
    assert [c.text for c in tl.cues] == ["một", "hai", "ba"] and len(tl) == 3


@pytest.mark.parametrize(
    ("ms", "expected"),
    [
        (0, None),  # trước cue đầu
        (999, None),
        (1_000, 0),  # đúng start → hiện
        (1_999, 0),
        (2_000, 1),  # end của cue 0 = start của cue 1 → chỉ cue 1 (end loại trừ)
        (3_999, 1),
        (4_000, None),  # khoảng trống giữa hai cue
        (4_999, None),
        (5_000, 2),
        (6_999, 2),
        (7_000, None),  # đúng end của cue cuối → đã tắt
        (10**9, None),  # sau cue cuối
    ],
)
def test_index_at(tl: CueTimeline, ms: int, expected: int | None) -> None:
    assert tl.index_at(ms) == expected


def test_empty_timeline() -> None:
    assert CueTimeline().index_at(1_000) is None


def test_overlap_still_shows_covering_cue() -> None:
    # Cue dài 0–10 s chứa một cue ngắn 2–3 s (chồng lấn do người dùng sửa — Vòng 2 chỉ cảnh báo).
    tl = CueTimeline([Cue(1, 0, 10_000, "dài"), Cue(2, 2_000, 3_000, "ngắn")])
    assert tl.cue(tl.index_at(2_500)).text == "ngắn"  # bắt đầu muộn hơn thắng
    assert tl.cue(tl.index_at(5_000)).text == "dài"  # cue ngắn đã tắt → lùi về cue dài vẫn đang hiện


def test_overlap_long_cue_containing_two_short_cues() -> None:
    tl = CueTimeline([Cue(1, 0, 10_000, "dài"), Cue(2, 1_000, 2_000, "B"), Cue(3, 3_000, 4_000, "C")])
    assert [tl.cue(tl.index_at(ms)).text for ms in (500, 1_500, 2_500, 3_500, 5_000)] == ["dài", "B", "dài", "C", "dài"]
    assert tl.index_at(10_000) is None


def _linear(tl: CueTimeline, ms: int) -> int | None:
    """Tham chiếu: cue bắt đầu muộn nhất còn đang hiện."""
    return max((i for i, c in enumerate(tl.cues) if c.start_ms <= ms < c.end_ms), default=None)


def test_index_at_matches_linear_scan_with_random_overlaps() -> None:
    rng = random.Random(11)
    cues = []
    for i in range(200):
        s = rng.randint(0, 60_000)
        cues.append(Cue(i + 1, s, s + rng.randint(1, 8_000), str(i)))
    tl = CueTimeline(cues)
    for ms in range(0, 70_000, 53):
        assert tl.index_at(ms) == _linear(tl, ms)


def test_index_at_matches_linear_scan() -> None:
    rng = random.Random(7)
    t, cues = 0, []
    for i in range(300):
        t += rng.randint(0, 800)
        d = rng.randint(1, 3_000)
        cues.append(Cue(i + 1, t, t + d, str(i)))
        t += d
    tl = CueTimeline(cues)
    for ms in range(0, t + 1_000, 37):
        assert tl.index_at(ms) == _linear(tl, ms)


def test_index_of_id(tl: CueTimeline) -> None:
    assert tl.index_of_id(3) == 2 and tl.index_of_id(99) is None


def test_loop_target() -> None:
    cue = Cue(1, 1_000, 2_000, "x")
    assert CueTimeline.loop_target(1_500, cue) is None
    assert CueTimeline.loop_target(1_999, cue) is None
    assert CueTimeline.loop_target(2_000, cue) == 1_000
    assert CueTimeline.loop_target(2_050, cue) == 1_000


def test_set_cues_replaces(tl: CueTimeline) -> None:
    tl.set_cues([Cue(9, 0, 500, "mới")])
    assert tl.index_at(100) == 0 and tl.index_at(1_500) is None
