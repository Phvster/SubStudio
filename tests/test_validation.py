"""ValidationService (Vòng 3, B1) + hai lệnh sửa nhanh "Nới thời gian" / "Sửa chồng lấn" (B2, phần thuần)."""

from __future__ import annotations

import random

import pytest

from app.domain import editing
from app.domain.models import Cue, CueSource, SegmentationRules, Severity
from app.services import validation as v
from app.services.editing_service import EditingService

RULES = SegmentationRules()
OK_TEXT = "Một dòng phụ đề bình thường"  # 27 ký tự → cần ≥ 1 589 ms để CPS ≤ 17


def cue(i: int, start: int, end: int, text: str = OK_TEXT, **kw) -> Cue:
    return Cue(i, start, end, text, **kw)


def codes(cues, duration: int | None = 60_000) -> list[tuple[int | None, str]]:
    return [(it.cue_id, it.code) for it in v.validate(cues, RULES, duration)]


def test_clean_cues_have_no_issues() -> None:
    assert codes([cue(1, 0, 2000), cue(2, 2080, 4000)]) == []


def test_start_ge_end_is_critical() -> None:
    issues = v.validate([cue(1, 3000, 3000), cue(2, 5000, 4000)], RULES, 60_000)
    assert [(i.cue_id, i.code, i.severity) for i in issues] == [
        (1, v.START_GE_END, Severity.CRITICAL), (2, v.START_GE_END, Severity.CRITICAL)]  # fmt: skip


def test_out_of_range_before_zero_and_after_video_end() -> None:
    assert codes([cue(1, -10, 2000)]) == [(1, v.OUT_OF_RANGE)]
    assert codes([cue(1, 58_000, 60_500)]) == [(1, v.OUT_OF_RANGE)]
    assert codes([cue(1, 58_000, 60_000)]) == []  # kết thúc đúng lúc video hết: hợp lệ
    assert codes([cue(1, 58_000, 60_500)], duration=None) == []  # chưa biết thời lượng → không kiểm cuối


def test_overlap_is_reported_on_earlier_cue() -> None:
    issues = v.validate([cue(2, 1500, 3500), cue(1, 0, 2000)], RULES, 60_000)  # thứ tự đầu vào lộn xộn
    assert [(i.cue_id, i.code, i.severity) for i in issues] == [(1, v.OVERLAP, Severity.CRITICAL)]
    assert "dòng 2" in issues[0].message and "500 ms" in issues[0].message


def test_overlap_with_nested_cue() -> None:
    assert (1, v.OVERLAP) in codes([cue(1, 0, 6000), cue(2, 1000, 3000), cue(3, 6100, 8000)])


def test_empty_text_is_critical() -> None:
    assert codes([cue(1, 0, 2000, "  \n ")]) == [(1, v.EMPTY_TEXT)]


def test_too_short_and_too_long() -> None:
    assert codes([cue(1, 0, 832, "Ừ")]) == [(1, v.TOO_SHORT)]
    assert codes([cue(1, 0, 833, "Ừ")]) == []
    assert codes([cue(1, 0, 7001)]) == [(1, v.TOO_LONG)]
    assert codes([cue(1, 0, 7000)]) == []


def test_line_too_long() -> None:
    assert codes([cue(1, 0, 6000, "a" * 43)]) == [(1, v.LINE_TOO_LONG)]
    assert codes([cue(1, 0, 6000, "a" * 42 + "\n" + "b" * 42)]) == []


def test_too_many_lines() -> None:
    assert codes([cue(1, 0, 6000, "một\nhai\nba")]) == [(1, v.TOO_MANY_LINES)]


def test_cps_too_high_is_warning_only() -> None:
    issues = v.validate([cue(1, 0, 1000)], RULES, 60_000)  # 27 ký tự / 1 s
    assert [(i.code, i.severity) for i in issues] == [(v.CPS_TOO_HIGH, Severity.WARNING)]
    assert "27,0" in issues[0].message and "." not in issues[0].message.rstrip(".")


def test_gap_too_small() -> None:
    assert codes([cue(1, 0, 2000), cue(2, 2079, 4000)]) == [(1, v.GAP_TOO_SMALL)]
    assert codes([cue(1, 0, 2000), cue(2, 2000, 4000)]) == [(1, v.GAP_TOO_SMALL)]  # sát nhau (0 ms)


def test_needs_review() -> None:
    assert codes([cue(1, 0, 2000, needs_review=True)]) == [(1, v.NEEDS_REVIEW)]


def test_critical_listed_before_warning_within_a_cue() -> None:
    issues = v.validate([cue(1, 0, 500, "x" * 50, needs_review=True), cue(2, 400, 3000)], RULES, 60_000)
    sev = [i.severity for i in issues if i.cue_id == 1]
    assert sev[0] is Severity.CRITICAL and set(sev[1:]) == {Severity.WARNING}


def test_every_code_has_severity_and_label() -> None:
    assert set(v.ALL_CODES) == set(v.CODE_LABELS) and len(v.ALL_CODES) == 11
    assert {c for c in v.ALL_CODES if v.SEVERITY[c] is Severity.CRITICAL} == {
        v.START_GE_END, v.OUT_OF_RANGE, v.OVERLAP, v.EMPTY_TEXT}  # fmt: skip


def test_summary_counts_by_code() -> None:
    issues = v.validate([cue(1, 0, 1000), cue(2, 900, 3000, "")], RULES, 60_000)
    s = v.summarize(issues)
    assert (s.critical, s.warning, s.total) == (2, 1, 3)
    assert s.by_code == {v.OVERLAP: 1, v.EMPTY_TEXT: 1, v.CPS_TOO_HIGH: 1}
    assert set(v.issues_by_cue(issues)) == {1, 2}


def _brute(cues: list[Cue], rules: SegmentationRules, duration: int) -> set[tuple[int | None, str]]:
    """Cài đặt đối chứng viết thẳng theo định nghĩa (so sánh với validate trên dữ liệu ngẫu nhiên)."""
    out: set[tuple[int | None, str]] = set()
    order = sorted(cues, key=lambda c: (c.start_ms, c.end_ms, c.id or 0))
    for k, c in enumerate(order):
        ok = c.end_ms > c.start_ms
        if not ok:
            out.add((c.id, v.START_GE_END))
        if c.start_ms < 0 or c.end_ms > duration:
            out.add((c.id, v.OUT_OF_RANGE))
        if not c.text.strip():
            out.add((c.id, v.EMPTY_TEXT))
        if k + 1 < len(order):
            gap = order[k + 1].start_ms - c.end_ms
            if gap < 0:
                out.add((c.id, v.OVERLAP))
            elif ok and gap < rules.min_gap_ms:
                out.add((c.id, v.GAP_TOO_SMALL))
        if ok and (c.end_ms - c.start_ms) < rules.min_duration_ms:
            out.add((c.id, v.TOO_SHORT))
        if ok and (c.end_ms - c.start_ms) > rules.max_duration_ms:
            out.add((c.id, v.TOO_LONG))
        if any(len(line) > rules.max_chars_per_line for line in c.text.split("\n")):
            out.add((c.id, v.LINE_TOO_LONG))
        if c.text.count("\n") + 1 > rules.max_lines:
            out.add((c.id, v.TOO_MANY_LINES))
        if ok and len(c.text.replace("\n", "")) * 1000 / (c.end_ms - c.start_ms) > rules.max_cps:
            out.add((c.id, v.CPS_TOO_HIGH))
        if c.needs_review:
            out.add((c.id, v.NEEDS_REVIEW))
    return out


@pytest.mark.parametrize("seed", [1, 7, 42, 2024, 31337])
def test_random_large_table_matches_reference(seed: int) -> None:
    rng = random.Random(seed)
    words = ["sự", "cố", "Hamada", "quật", "xuống", "sàn", "", "khẩn", "cấp", "a" * 30]
    cues: list[Cue] = []
    t = -200
    for i in range(1, 501):
        start = t + rng.randint(-1500, 2500)
        end = start + rng.randint(-300, 9000)
        text = "\n".join(" ".join(rng.choice(words) for _ in range(rng.randint(0, 6))) for _ in range(rng.randint(1, 3)))
        cues.append(Cue(i, start, end, text, needs_review=rng.random() < 0.2))
        t = max(t, start) + rng.randint(0, 3000)
    duration = t
    got = v.validate(cues, RULES, duration)
    assert {(i.cue_id, i.code) for i in got} == _brute(cues, RULES, duration)
    assert len(got) == len({(i.cue_id, i.code) for i in got})  # mỗi (dòng, mã) chỉ một lần
    assert all(i.severity is v.SEVERITY[i.code] for i in got)


# ------------------------------------------------------------ Nới thời gian


def test_extend_for_cps_reaches_max_cps_when_room() -> None:
    a, b = cue(1, 0, 1000), cue(2, 5000, 7000)  # 27 ký tự cần 1 589 ms
    [new] = editing.extend_for_cps([a, b], None, RULES, now_ms=99)
    assert (new.end_ms, new.edited_at, new.source) == (1589, 99, CueSource.AI)
    assert new.cps <= RULES.max_cps
    assert codes([new, b]) == []


def test_extend_for_cps_keeps_min_gap_and_max_duration_and_video_end() -> None:
    a, b = cue(1, 0, 1000), cue(2, 1200, 3200)
    [new] = editing.extend_for_cps([a, b], None, RULES, 1)
    assert new.end_ms == 1200 - RULES.min_gap_ms  # chỉ nới được tới khoảng trống
    long_text = cue(3, 0, 6000, "x" * 40 + "\n" + "y" * 40)  # 80 ký tự cần 4 706 ms… đã đủ; thử 160 ký tự
    dense = cue(4, 0, 6000, "x" * 160)
    [d] = editing.extend_for_cps([dense], None, RULES, 1)
    assert d.end_ms == RULES.max_duration_ms
    [e] = editing.extend_for_cps([cue(5, 0, 1000)], None, RULES, 1, media_end_ms=1300)
    assert e.end_ms == 1300
    assert editing.extend_for_cps([long_text], None, RULES, 1) == []


def test_extend_for_cps_never_shortens_and_respects_targets() -> None:
    a, b = cue(1, 0, 1000), cue(2, 1050, 3000)  # khoảng trống đã < min_gap → không nới được
    assert editing.extend_for_cps([a, b], None, RULES, 1) == []
    c1, c2 = cue(1, 0, 1000), cue(2, 5000, 6000)
    changed = editing.extend_for_cps([c1, c2], {2}, RULES, 1)
    assert [c.id for c in changed] == [2]


def test_extend_reduces_cps_warnings_on_realistic_data() -> None:
    cues = [cue(i, i * 3000, i * 3000 + 1200) for i in range(10)]  # 27 ký tự / 1,2 s → 22,5 CPS
    before = v.summarize(v.validate(cues, RULES, 60_000)).by_code.get(v.CPS_TOO_HIGH, 0)
    changed = {c.id: c for c in editing.extend_for_cps(cues, None, RULES, 1)}
    after_cues = [changed.get(c.id, c) for c in cues]
    after = v.summarize(v.validate(after_cues, RULES, 60_000)).by_code.get(v.CPS_TOO_HIGH, 0)
    assert (before, after) == (10, 0)


# ------------------------------------------------------------ Sửa chồng lấn


def test_fix_overlaps_pulls_end_back_with_min_gap() -> None:
    a, b = cue(1, 0, 3000), cue(2, 2500, 5000)
    [new] = editing.fix_overlaps([b, a], RULES, 7)
    assert (new.id, new.end_ms, new.edited_at) == (1, 2500 - RULES.min_gap_ms, 7)
    assert v.OVERLAP not in {c for _, c in codes([new, b])}


def test_fix_overlaps_without_room_for_gap_and_impossible_case() -> None:
    [new] = editing.fix_overlaps([cue(1, 1000, 3000), cue(2, 1050, 4000)], RULES, 1)
    assert new.end_ms == 1050  # không đủ chỗ cho min_gap → cắt sát
    assert editing.fix_overlaps([cue(1, 1000, 3000), cue(2, 1000, 4000)], RULES, 1) == []  # cùng lúc bắt đầu


def test_service_planners_build_undoable_changes() -> None:
    svc = EditingService(clock=lambda: 5)
    a, b = cue(1, 0, 3000), cue(2, 2500, 5000)
    change = svc.plan_fix_overlaps([a, b], RULES)
    assert change is not None and change.before == (a,) and change.after[0].end_ms == 2420
    assert "chồng lấn" in change.label
    assert svc.plan_fix_overlaps([cue(1, 0, 1000)], RULES) is None
    ext = svc.plan_extend_for_cps([cue(1, 0, 1000), cue(2, 4000, 6000)], RULES)
    assert ext is not None and ext.after[0].end_ms == 1589 and "Nới" in ext.label
    assert svc.plan_extend_for_cps([cue(1, 0, 3000)], RULES) is None


def test_next_issue_row_wraps_around() -> None:
    rows = [2, 5, 9]
    assert v.next_issue_row(rows, -1) == 2 and v.next_issue_row(rows, 2) == 5 and v.next_issue_row(rows, 9) == 2
    assert v.next_issue_row(rows, 5, forward=False) == 2 and v.next_issue_row(rows, 2, forward=False) == 9
    assert v.next_issue_row(rows, -1, forward=False) == 9 and v.next_issue_row([], 0) is None
