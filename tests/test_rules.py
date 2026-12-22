"""Kiểm tra quy tắc phụ đề nhập ở Cài đặt (v1.1, A2)."""

import re

import pytest

from app.domain.models import SegmentationRules
from app.domain.rules import NETFLIX_RULES, build_rules, rule_problems

OK = dict(max_chars_per_line=42, max_lines=2, min_duration_ms=833, max_duration_ms=7000, max_cps=17.0,
          min_gap_ms=80, pause_ms=500)  # fmt: skip


def test_netflix_defaults() -> None:
    assert NETFLIX_RULES == SegmentationRules(42, 2, 833, 7000, 17.0, 80, 500)
    assert rule_problems(**OK) == []


@pytest.mark.parametrize(
    ("change", "fragment"),
    [
        ({"max_chars_per_line": 0}, "ký tự tối đa mỗi dòng phải lớn hơn 0"),
        ({"max_lines": 0}, "Số dòng tối đa phải lớn hơn 0"),
        ({"min_duration_ms": -1}, "tối thiểu (ms) không được âm"),
        ({"min_gap_ms": -5}, "Khoảng cách tối thiểu"),
        ({"pause_ms": -1}, "nghỉ"),
        ({"max_duration_ms": 833}, "tối đa phải lớn hơn thời lượng tối thiểu"),
        ({"max_cps": 0.0}, "Tốc độ đọc tối đa"),
    ],
)
def test_each_check_constraint_has_vietnamese_message(change: dict, fragment: str) -> None:
    problems = rule_problems(**{**OK, **change})
    assert len(problems) == 1 and fragment in problems[0]
    with pytest.raises(ValueError, match=re.escape(fragment)):
        build_rules(**{**OK, **change})


def test_build_rules_returns_rules() -> None:
    assert build_rules(**{**OK, "max_cps": 15.5}).max_cps == 15.5
