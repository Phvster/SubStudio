"""Định dạng hiển thị trên giao diện (thuần Python, test được không cần Qt).

Không dùng ``infra/subtitles/time_format`` vì UI không gọi trực tiếp infra; đây là định dạng HIỂN THỊ
(dấu phẩy thập phân kiểu Việt), khác định dạng tệp phụ đề.
"""

from __future__ import annotations

import re
from datetime import datetime

from app.domain.models import MediaFile, ProjectSummary

LANGUAGE_CHOICES: list[tuple[str, str | None]] = [
    ("Tự động", None),
    ("Tiếng Việt", "vi"),
    ("Tiếng Anh", "en"),
]

MODEL_CHOICES: list[tuple[str, str, int]] = [
    # (tên, mô tả, dung lượng MB khi tải)
    ("tiny", "nhanh nhất, kém chính xác", 75),
    ("base", "nhanh, chính xác vừa", 142),
    ("small", "cân bằng — khuyên dùng cho tiếng Anh", 464),
    ("medium", "chậm (~2,5× small)", 1500),
    ("large-v3-turbo", "chính xác nhất — khuyên dùng cho tiếng Việt", 1600),
]


CLOCK_SAMPLE = "00:00:00,000"  # chuỗi mẫu để tính độ rộng cột thời gian


def format_clock(ms: int) -> str:
    """3723004 → ``"01:02:03,004"`` (cùng kiểu SRT, dấu phẩy thập phân kiểu Việt)."""
    ms = max(int(ms), 0)
    h, rest = divmod(ms, 3_600_000)
    m, rest = divmod(rest, 60_000)
    s, mmm = divmod(rest, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{mmm:03d}"


_CLOCK_RE = re.compile(r"^\s*(?:(\d+):)?(\d{1,2}):(\d{1,2})(?:[,.](\d{1,3}))?\s*$")


def parse_clock(text: str) -> int | None:
    """``"00:01:02,345"`` → 62345. Chấp nhận dấu phẩy hoặc chấm, bỏ được giờ (``"1:02,5"`` = 62500 ms).
    Sai định dạng (phút/giây ≥ 60…) → ``None``."""
    m = _CLOCK_RE.match(text)
    if m is None:
        return None
    h, mi, se, frac = m.groups()
    if int(mi) >= 60 or int(se) >= 60:
        return None
    ms = int((frac or "0").ljust(3, "0"))
    return ((int(h or 0) * 60 + int(mi)) * 60 + int(se)) * 1000 + ms


def format_seconds(ms: int) -> str:
    """2200 → ``"2,20 s"``."""
    return f"{ms / 1000:.2f}".replace(".", ",") + " s"


def format_decimal(value: float, digits: int = 1) -> str:
    """13.42 → ``"13,4"``."""
    return f"{value:.{digits}f}".replace(".", ",")


def format_media_duration(ms: int) -> str:
    """41317 → ``"0:41"``; 3723004 → ``"1:02:03"``."""
    total = max(int(ms), 0) // 1000
    h, rest = divmod(total, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def media_summary(media: MediaFile) -> str:
    """``"vietnamese.mkv — 0:41 · 1920×1080 · 60 fps · h264 / aac"``."""
    parts = [format_media_duration(media.duration_ms)]
    if media.width and media.height:
        parts.append(f"{media.width}×{media.height}")
    if media.fps:
        parts.append(f"{format_decimal(media.fps, 2).rstrip('0').rstrip(',')} fps")
    codecs = " / ".join(c for c in (media.video_codec, media.audio_codec or "không có âm thanh") if c)
    parts.append(codecs)
    return f"{media.path.name} — " + " · ".join(parts)


def model_label(name: str, description: str, size_mb: int, downloaded: bool) -> str:
    status = "đã có trên máy" if downloaded else f"chưa tải — cần Internet, ~{size_mb} MB"
    return f"{name} — {description} ({status})"


def format_date(epoch_ms: int) -> str:
    """Thời điểm theo giờ máy: ``"22/12/2026 14:05"``."""
    return datetime.fromtimestamp(epoch_ms / 1000).strftime("%d/%m/%Y %H:%M")


def recent_card_lines(summary: ProjectSummary) -> tuple[str, str, str]:
    """(tên, "video — thời lượng · n phụ đề", "Sửa lần cuối: …") cho thẻ dự án gần đây."""
    if summary.video_name:
        video = f"{summary.video_name} — {format_media_duration(summary.duration_ms or 0)}"
    else:
        video = "Chưa có video"
    cues = f"{summary.cue_count} phụ đề" if summary.cue_count else "chưa có phụ đề"
    return summary.name, f"{video} · {cues}", f"Sửa lần cuối: {format_date(summary.updated_at)}"
