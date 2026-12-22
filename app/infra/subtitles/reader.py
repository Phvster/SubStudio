"""Đọc tệp phụ đề có sẵn theo phần mở rộng (v1.1, A4 — FR-17)."""

from __future__ import annotations

import logging
from pathlib import Path

from app.domain.models import Cue
from app.infra.subtitles.srt_parser import SubtitleParseError, parse_srt
from app.infra.subtitles.vtt_parser import parse_vtt

logger = logging.getLogger(__name__)

READERS = {".srt": parse_srt, ".vtt": parse_vtt}


def decode_subtitle_bytes(data: bytes) -> str:
    """UTF-8 (có/không BOM); không phải UTF-8 → thử bảng mã tiếng Việt cũ của Windows (cp1258)."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        logger.info("Tệp phụ đề không phải UTF-8, đọc bằng cp1258")
        return data.decode("cp1258", errors="replace")


def read_subtitle_file(path: Path) -> list[Cue]:
    """``OSError`` nếu không đọc được tệp; ``SubtitleParseError`` nếu nội dung hỏng; ``KeyError`` nếu sai định dạng."""
    path = Path(path)
    parse = READERS[path.suffix.lower()]
    return parse(decode_subtitle_bytes(path.read_bytes()))


__all__ = ["READERS", "SubtitleParseError", "decode_subtitle_bytes", "read_subtitle_file"]
