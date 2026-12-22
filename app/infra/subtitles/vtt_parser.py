"""Bộ đọc WebVTT (v1.1, A4 — FR-17). Bỏ qua khối NOTE/STYLE/REGION, định danh cue, thiết lập vị trí sau mốc giờ,
thẻ định dạng (``<b>``, ``<c.x>``, ``<00:00:01.000>``…); giải mã ``&amp; &lt; &gt; &nbsp;``."""

from __future__ import annotations

import re

from app.domain.models import Cue, CueSource
from app.infra.subtitles.srt_parser import SubtitleParseError, iter_blocks, normalize_newlines

_TIMING = re.compile(r"^\s*(\S+)\s+-->\s+(\S+)")
_TIME = re.compile(r"^(?:(\d+):)?([0-5]\d):([0-5]\d)\.(\d{3})$")
_TAG = re.compile(r"<[^>]*>")
_ENTITIES = {"&lt;": "<", "&gt;": ">", "&nbsp;": " ", "&lrm;": "", "&rlm;": "", "&amp;": "&"}


def parse_vtt_time(s: str) -> int:
    """``"01:02:03.004"`` hoặc ``"02:03.004"`` → mili-giây."""
    match = _TIME.match(s.strip())
    if match is None:
        raise ValueError(f"Mốc thời gian WebVTT không hợp lệ: {s!r}")
    h, m, sec, ms = match.groups()
    return ((int(h or 0) * 60 + int(m)) * 60 + int(sec)) * 1000 + int(ms)


def _clean(line: str) -> str:
    line = _TAG.sub("", line)
    for entity, char in _ENTITIES.items():  # &amp; cuối cùng → "&amp;lt;" ra "&lt;" đúng như người viết
        line = line.replace(entity, char)
    return line.strip()


def parse_vtt(text: str) -> list[Cue]:
    blocks = list(iter_blocks(normalize_newlines(text)))
    if not blocks or not re.match(r"^WEBVTT(?:[ \t].*)?$", blocks[0][1][0].strip()):
        line = blocks[0][0] if blocks else 1
        raise SubtitleParseError(line, "tệp WebVTT phải bắt đầu bằng dòng “WEBVTT”.")
    cues: list[Cue] = []
    for line_no, lines in blocks[1:]:
        head = lines[0].strip()
        if head.startswith(("NOTE", "STYLE", "REGION")):
            continue
        timing_line = line_no
        if "-->" not in head and len(lines) > 1:  # dòng định danh cue
            lines = lines[1:]
            timing_line += 1
        match = _TIMING.match(lines[0])
        if match is None:
            raise SubtitleParseError(timing_line, "không có dòng thời gian hợp lệ (dạng 00:00:01.000 --> 00:00:02.500).")
        try:
            start, end = parse_vtt_time(match.group(1)), parse_vtt_time(match.group(2))
        except ValueError:
            raise SubtitleParseError(timing_line, f"mốc thời gian không hợp lệ: “{lines[0].strip()}”.") from None
        if end <= start:  # cùng ràng buộc CHECK (end_ms > start_ms) của bảng cue
            raise SubtitleParseError(timing_line, f"thời điểm kết thúc phải sau thời điểm bắt đầu: “{lines[0].strip()}”.")
        body = "\n".join(t for t in (_clean(line) for line in lines[1:]) if t)
        cues.append(Cue(id=None, start_ms=start, end_ms=end, text=body, source=CueSource.IMPORTED))
    return cues
