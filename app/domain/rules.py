"""Kiểm tra quy tắc phụ đề người dùng nhập ở Cài đặt (v1.1, A2) — cùng điều kiện với ràng buộc CHECK của bảng ``project``.

Trả thông báo tiếng Việt thay vì ném ``ValueError`` như ``SegmentationRules.__post_init__`` (dành cho lập trình viên).
"""

from __future__ import annotations

from app.domain.models import SegmentationRules

# Mặc định theo hướng dẫn phụ đề của Netflix (42 ký tự/dòng, 2 dòng, 5/6 s … 7 s, 17 ký tự/giây) — cũng là mặc định
# của ứng dụng (CLAUDE.md).
NETFLIX_RULES = SegmentationRules()

RULE_LABELS = {
    "max_chars_per_line": "Số ký tự tối đa mỗi dòng",
    "max_lines": "Số dòng tối đa",
    "min_duration_ms": "Thời lượng tối thiểu (ms)",
    "max_duration_ms": "Thời lượng tối đa (ms)",
    "max_cps": "Tốc độ đọc tối đa (ký tự/giây)",
    "min_gap_ms": "Khoảng cách tối thiểu giữa hai dòng (ms)",
    "pause_ms": "Ngắt dòng khi người nói nghỉ từ (ms)",
}


def rule_problems(
    max_chars_per_line: int, max_lines: int, min_duration_ms: int, max_duration_ms: int, max_cps: float,
    min_gap_ms: int, pause_ms: int,
) -> list[str]:  # fmt: skip
    problems: list[str] = []
    if max_chars_per_line <= 0:
        problems.append(f"{RULE_LABELS['max_chars_per_line']} phải lớn hơn 0.")
    if max_lines <= 0:
        problems.append(f"{RULE_LABELS['max_lines']} phải lớn hơn 0.")
    for key, value in (("min_duration_ms", min_duration_ms), ("min_gap_ms", min_gap_ms), ("pause_ms", pause_ms)):
        if value < 0:
            problems.append(f"{RULE_LABELS[key]} không được âm.")
    if max_duration_ms <= min_duration_ms:
        problems.append("Thời lượng tối đa phải lớn hơn thời lượng tối thiểu.")
    if max_cps <= 0:
        problems.append(f"{RULE_LABELS['max_cps']} phải lớn hơn 0.")
    return problems


def build_rules(**values: float) -> SegmentationRules:
    """Tạo quy tắc từ giá trị đã nhập; sai → ``ValueError`` với thông báo tiếng Việt (nối các lỗi)."""
    ints = {k: int(v) for k, v in values.items() if k != "max_cps"}
    cps = float(values["max_cps"])
    problems = rule_problems(max_cps=cps, **ints)  # type: ignore[arg-type]
    if problems:
        raise ValueError(" ".join(problems))
    return SegmentationRules(max_cps=cps, **ints)  # type: ignore[arg-type]
