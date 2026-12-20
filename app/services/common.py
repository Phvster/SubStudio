"""Kiểu dùng chung của lớp dịch vụ (không phụ thuộc Qt)."""

from __future__ import annotations

import time
from collections.abc import Callable

# (tỷ lệ 0.0…1.0 hoặc None = chưa biết/chế độ chờ, thông điệp tiếng Việt cho thanh trạng thái)
ProgressCallback = Callable[[float | None, str], None]
FractionCallback = Callable[[float], None]  # chỉ tỷ lệ 0.0…1.0 (tiến trình của một bước)
CancelCheck = Callable[[], bool]
Clock = Callable[[], int]  # trả về epoch mili-giây


def epoch_ms() -> int:
    """Thời điểm hiện tại, epoch mili-giây (quyết định 7)."""
    return time.time_ns() // 1_000_000


def monotonic_ms() -> int:
    """Đồng hồ đơn điệu để đo thời gian chạy (không bị ảnh hưởng khi đổi giờ hệ thống)."""
    return time.perf_counter_ns() // 1_000_000
