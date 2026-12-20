"""Đổi mốc thời gian (int mili-giây) sang chuỗi của các định dạng phụ đề và ngược lại.

SRT ``HH:MM:SS,mmm`` · VTT ``HH:MM:SS.mmm`` · ASS ``H:MM:SS.cc`` (làm tròn về phần trăm giây).
Giờ không bị giới hạn ở 2 chữ số: 100 giờ → ``100:00:00,000``.
"""

from __future__ import annotations

import re

_MS_PER_SECOND = 1000
_MS_PER_MINUTE = 60 * _MS_PER_SECOND
_MS_PER_HOUR = 60 * _MS_PER_MINUTE

_SRT_TIME = re.compile(r"^\s*(\d+):([0-5]\d):([0-5]\d)[,.](\d{1,3})\s*$")


def _check_ms(ms: int) -> None:
    # bool là lớp con của int nhưng không phải mốc thời gian hợp lệ.
    if isinstance(ms, bool) or not isinstance(ms, int):
        raise TypeError(f"Mốc thời gian phải là int mili-giây, nhận {type(ms).__name__}")
    if ms < 0:
        raise ValueError(f"Mốc thời gian không được âm: {ms}")


def _split(ms: int) -> tuple[int, int, int, int]:
    hours, rest = divmod(ms, _MS_PER_HOUR)
    minutes, rest = divmod(rest, _MS_PER_MINUTE)
    seconds, millis = divmod(rest, _MS_PER_SECOND)
    return hours, minutes, seconds, millis


def format_srt(ms: int) -> str:
    """3723004 → ``"01:02:03,004"``."""
    _check_ms(ms)
    h, m, s, mmm = _split(ms)
    return f"{h:02d}:{m:02d}:{s:02d},{mmm:03d}"


def format_vtt(ms: int) -> str:
    """3723004 → ``"01:02:03.004"``."""
    _check_ms(ms)
    h, m, s, mmm = _split(ms)
    return f"{h:02d}:{m:02d}:{s:02d}.{mmm:03d}"


def format_ass(ms: int) -> str:
    """3723004 → ``"1:02:03.00"``. Làm tròn nửa lên về phần trăm giây (5 ms → 0.01 s)."""
    _check_ms(ms)
    centis = (ms + 5) // 10  # số học nguyên, tránh sai số float và làm tròn kiểu ngân hàng
    h, m, s, cc = _split(centis * 10)
    return f"{h:d}:{m:02d}:{s:02d}.{cc // 10:02d}"


def parse_srt_time(s: str) -> int:
    """``"01:02:03,004"`` → 3723004.

    Chấp nhận thêm dấu ``.`` thay ``,`` và phần lẻ 1–2 chữ số (``,5`` = 500 ms)
    vì nhiều tệp SRT ngoài thực tế không đúng chuẩn.
    """
    match = _SRT_TIME.match(s)
    if match is None:
        raise ValueError(f"Mốc thời gian SRT không hợp lệ: {s!r}")
    h, m, sec, frac = match.groups()
    millis = int(frac.ljust(3, "0"))
    return int(h) * _MS_PER_HOUR + int(m) * _MS_PER_MINUTE + int(sec) * _MS_PER_SECOND + millis
