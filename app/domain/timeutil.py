"""Tiện ích thời gian thuần Python."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation


def seconds_to_ms(seconds: float | str) -> int:
    """Đổi giây (float của faster-whisper hoặc chuỗi của ffprobe) sang int mili-giây, làm tròn nửa lên.

    Dùng Decimal qua ``str()`` để 1.0005 → 1001 (float nhân 1000 cho 1000.4999… → 1000).
    """
    if isinstance(seconds, bool):
        raise TypeError("seconds không được là bool")
    try:
        value = Decimal(str(seconds).strip())
    except InvalidOperation as exc:
        raise ValueError(f"Giá trị giây không hợp lệ: {seconds!r}") from exc
    if not value.is_finite():
        raise ValueError(f"Giá trị giây không hữu hạn: {seconds!r}")
    if value < 0:
        raise ValueError(f"Giá trị giây không được âm: {seconds!r}")
    return int((value * 1000).quantize(Decimal(1), rounding=ROUND_HALF_UP))
