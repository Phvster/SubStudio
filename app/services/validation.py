"""Kiểm tra lỗi phụ đề (FR-13) — logic thuần, không Qt, không CSDL.

Ánh xạ quy tắc nghiệp vụ ↔ mã lỗi:

=====  ================================================  ================================  ==================
BR     Quy tắc                                           Mã lỗi                            Mức
=====  ================================================  ================================  ==================
BR-01  start < end, nằm trong thời lượng video           START_GE_END, OUT_OF_RANGE        critical
BR-02  Không chồng lấn; khoảng cách ≥ ``min_gap_ms``     OVERLAP / GAP_TOO_SMALL           critical / warning
BR-03  Thời lượng 833–7000 ms                            TOO_SHORT, TOO_LONG               warning
BR-04  ≤ ``max_lines`` dòng, ≤ ``max_chars_per_line``    TOO_MANY_LINES, LINE_TOO_LONG     warning
BR-05  Tốc độ đọc ≤ ``max_cps``                          CPS_TOO_HIGH                      warning
BR-11  Dòng không rỗng                                   EMPTY_TEXT                        critical
BR-12  Dòng AI không chắc phải được xem                  NEEDS_REVIEW                      warning
=====  ================================================  ================================  ==================

BR-06…BR-10 không có mã lỗi: chương trình tự bảo đảm hoặc từ chối thao tác. Nguồn: docs/report/REQUIREMENTS.md.

Lỗi critical chặn xuất tệp; warning chỉ hỏi "Vẫn xuất?" (CLAUDE.md, Vòng 3 quyết định 2–3).
OVERLAP và GAP_TOO_SMALL gắn vào dòng ĐỨNG TRƯỚC (dòng cần kéo kết thúc lại) — đó cũng là dòng lệnh "Sửa chồng lấn" sửa.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from app.domain.models import Cue, SegmentationRules, Severity, ValidationIssue

START_GE_END = "START_GE_END"
OUT_OF_RANGE = "OUT_OF_RANGE"
OVERLAP = "OVERLAP"
EMPTY_TEXT = "EMPTY_TEXT"
TOO_SHORT = "TOO_SHORT"
TOO_LONG = "TOO_LONG"
LINE_TOO_LONG = "LINE_TOO_LONG"
TOO_MANY_LINES = "TOO_MANY_LINES"
CPS_TOO_HIGH = "CPS_TOO_HIGH"
GAP_TOO_SMALL = "GAP_TOO_SMALL"
NEEDS_REVIEW = "NEEDS_REVIEW"

SEVERITY: dict[str, Severity] = {
    START_GE_END: Severity.CRITICAL,
    OUT_OF_RANGE: Severity.CRITICAL,
    OVERLAP: Severity.CRITICAL,
    EMPTY_TEXT: Severity.CRITICAL,
    TOO_SHORT: Severity.WARNING,
    TOO_LONG: Severity.WARNING,
    LINE_TOO_LONG: Severity.WARNING,
    TOO_MANY_LINES: Severity.WARNING,
    CPS_TOO_HIGH: Severity.WARNING,
    GAP_TOO_SMALL: Severity.WARNING,
    NEEDS_REVIEW: Severity.WARNING,
}
ALL_CODES: tuple[str, ...] = tuple(SEVERITY)

# Tên ngắn tiếng Việt cho từng mã (bảng lỗi, hộp thoại "Vẫn xuất?").
CODE_LABELS: dict[str, str] = {
    START_GE_END: "Bắt đầu ≥ kết thúc",
    OUT_OF_RANGE: "Ngoài thời lượng video",
    OVERLAP: "Chồng lấn dòng sau",
    EMPTY_TEXT: "Không có nội dung",
    TOO_SHORT: "Quá ngắn",
    TOO_LONG: "Quá dài",
    LINE_TOO_LONG: "Dòng chữ quá dài",
    TOO_MANY_LINES: "Quá nhiều dòng chữ",
    CPS_TOO_HIGH: "Đọc quá nhanh (CPS)",
    GAP_TOO_SMALL: "Quá sát dòng sau",
    NEEDS_REVIEW: "Cần xem lại",
}


def _decimal(value: float, spec: str) -> str:
    """Số thập phân kiểu Việt Nam (dấu phẩy), khớp cột CPS của bảng."""
    return format(value, spec).replace(".", ",")


def _sec(ms: int) -> str:
    return _decimal(ms / 1000, ".2f") + " s"


def _issue(cue: Cue, code: str, message: str) -> ValidationIssue:
    return ValidationIssue(cue.id, code, SEVERITY[code], message)


def ordered_cues(cues: Iterable[Cue]) -> list[Cue]:
    """Thứ tự hiển thị (STT): theo start_ms, rồi end_ms, rồi id — giống bảng phụ đề."""
    return sorted(cues, key=lambda c: (c.start_ms, c.end_ms, c.id or 0))


def validate(
    cues: Sequence[Cue], rules: SegmentationRules, media_duration_ms: int | None = None
) -> list[ValidationIssue]:
    """Kiểm tra mọi cue; trả lỗi theo thứ tự dòng, trong mỗi dòng critical trước.

    ``media_duration_ms=None`` (chưa biết thời lượng) → bỏ qua phần "vượt quá cuối video" của OUT_OF_RANGE.
    """
    ordered = ordered_cues(cues)
    issues: list[ValidationIssue] = []
    for i, cue in enumerate(ordered):
        found: list[ValidationIssue] = []
        timing_ok = cue.end_ms > cue.start_ms
        if not timing_ok:
            found.append(_issue(cue, START_GE_END, f"Bắt đầu ({_sec(cue.start_ms)}) không nhỏ hơn kết thúc ({_sec(cue.end_ms)})."))
        if cue.start_ms < 0:
            found.append(_issue(cue, OUT_OF_RANGE, "Bắt đầu trước 00:00:00,000."))
        elif media_duration_ms is not None and cue.end_ms > media_duration_ms:
            found.append(_issue(cue, OUT_OF_RANGE,
                                f"Kết thúc ({_sec(cue.end_ms)}) sau khi video hết ({_sec(media_duration_ms)})."))  # fmt: skip
        if not cue.text.strip():
            found.append(_issue(cue, EMPTY_TEXT, "Dòng không có nội dung."))
        if i + 1 < len(ordered):
            nxt = ordered[i + 1]
            gap = nxt.start_ms - cue.end_ms
            if gap < 0:
                found.append(_issue(cue, OVERLAP, f"Kết thúc sau khi dòng {i + 2} bắt đầu {abs(gap)} ms."))
            elif timing_ok and gap < rules.min_gap_ms:
                found.append(_issue(cue, GAP_TOO_SMALL,
                                    f"Cách dòng {i + 2} chỉ {gap} ms (tối thiểu {rules.min_gap_ms} ms)."))  # fmt: skip
        if timing_ok:
            if cue.duration_ms < rules.min_duration_ms:
                found.append(_issue(cue, TOO_SHORT,
                                    f"Hiện {_sec(cue.duration_ms)} (tối thiểu {_sec(rules.min_duration_ms)})."))  # fmt: skip
            elif cue.duration_ms > rules.max_duration_ms:
                found.append(_issue(cue, TOO_LONG,
                                    f"Hiện {_sec(cue.duration_ms)} (tối đa {_sec(rules.max_duration_ms)})."))  # fmt: skip
        lines = cue.lines
        longest = max((len(line) for line in lines), default=0)
        if longest > rules.max_chars_per_line:
            found.append(_issue(cue, LINE_TOO_LONG, f"Dòng chữ dài {longest} ký tự (tối đa {rules.max_chars_per_line})."))
        if len(lines) > rules.max_lines:
            found.append(_issue(cue, TOO_MANY_LINES, f"Có {len(lines)} dòng chữ (tối đa {rules.max_lines})."))
        if timing_ok and cue.cps > rules.max_cps:
            found.append(_issue(cue, CPS_TOO_HIGH, f"{_decimal(cue.cps, '.1f')} ký tự/giây (tối đa {_decimal(rules.max_cps, 'g')})."))
        if cue.needs_review:
            found.append(_issue(cue, NEEDS_REVIEW, "AI không chắc một số từ — nên nghe lại."))
        found.sort(key=lambda it: it.severity is not Severity.CRITICAL)  # ổn định: critical lên trước
        issues.extend(found)
    return issues


@dataclass(frozen=True)
class ValidationSummary:
    critical: int
    warning: int
    by_code: dict[str, int]

    @property
    def total(self) -> int:
        return self.critical + self.warning


def summarize(issues: Iterable[ValidationIssue]) -> ValidationSummary:
    items = list(issues)
    counts = Counter(it.code for it in items)
    return ValidationSummary(
        critical=sum(1 for it in items if it.severity is Severity.CRITICAL),
        warning=sum(1 for it in items if it.severity is Severity.WARNING),
        by_code={code: counts[code] for code in ALL_CODES if counts[code]},
    )


def issues_by_cue(issues: Iterable[ValidationIssue]) -> dict[int | None, list[ValidationIssue]]:
    result: dict[int | None, list[ValidationIssue]] = {}
    for it in issues:
        result.setdefault(it.cue_id, []).append(it)
    return result


def next_issue_row(issue_rows: Sequence[int], current: int, forward: bool = True) -> int | None:
    """F8 / Shift+F8: dòng có lỗi kế tiếp / trước dòng ``current`` (vòng lại đầu/cuối). ``current=-1`` = chưa chọn."""
    rows = sorted(set(issue_rows))
    if not rows:
        return None
    if forward:
        return next((r for r in rows if r > current), rows[0])
    return next((r for r in reversed(rows) if r < current), rows[-1]) if current >= 0 else rows[-1]


class ValidationService:
    """Lớp dịch vụ bọc ``validate`` (tên khớp báo cáo); không giữ trạng thái."""

    def check(self, cues: Sequence[Cue], rules: SegmentationRules, media_duration_ms: int | None) -> list[ValidationIssue]:
        return validate(cues, rules, media_duration_ms)
