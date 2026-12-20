"""Bộ đọc SRT tối thiểu (dùng cho test ghi-rồi-đọc; Vòng sau dùng cho "nhập phụ đề")."""

from __future__ import annotations

import re
from pathlib import Path

from app.domain.models import Cue, CueSource
from app.infra.subtitles.time_format import parse_srt_time

_TIMING = re.compile(r"^\s*(\S+)\s*-->\s*(\S+)")
_BLANK_LINES = re.compile(r"\n(?:[ \t]*\n)+")  # một hoặc nhiều dòng trống liên tiếp


def parse_srt(text: str) -> list[Cue]:
    """Đọc nội dung SRT. Chấp nhận BOM, CRLF, thiếu số thứ tự. Khối hỏng → ValueError (kèm số khối)."""
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []
    cues: list[Cue] = []
    for n, block in enumerate(_BLANK_LINES.split(text), start=1):
        lines = [line for line in block.split("\n")]
        if lines and lines[0].strip().isdigit() and len(lines) > 1:
            lines = lines[1:]
        match = _TIMING.match(lines[0]) if lines else None
        if match is None:
            raise ValueError(f"Khối phụ đề thứ {n} không có dòng thời gian hợp lệ")
        start, end = parse_srt_time(match.group(1)), parse_srt_time(match.group(2))
        body = "\n".join(line.strip() for line in lines[1:] if line.strip())
        cues.append(Cue(id=None, start_ms=start, end_ms=end, text=body, source=CueSource.IMPORTED))
    return cues


def read_srt(path: Path) -> list[Cue]:
    return parse_srt(Path(path).read_text(encoding="utf-8-sig"))
