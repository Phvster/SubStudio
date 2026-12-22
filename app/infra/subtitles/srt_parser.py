"""Bộ đọc SRT (Vòng 1 dùng cho test ghi-rồi-đọc; v1.1 A4 dùng cho "Nhập phụ đề" — FR-17)."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from app.domain.models import Cue, CueSource
from app.infra.subtitles.time_format import parse_srt_time

_TIMING = re.compile(r"^\s*(\S+)\s*-->\s*(\S+)")


class SubtitleParseError(ValueError):
    """Tệp phụ đề hỏng; ``line`` = số dòng (từ 1) đầu tiên bị lỗi; thông điệp tiếng Việt."""

    def __init__(self, line: int, message: str) -> None:
        super().__init__(f"Dòng {line}: {message}")
        self.line = line


def normalize_newlines(text: str) -> str:
    return text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")


def iter_blocks(text: str) -> Iterator[tuple[int, list[str]]]:
    """Các khối ngăn bởi dòng trống: (số dòng bắt đầu, các dòng). Dòng chỉ có khoảng trắng coi là dòng trống."""
    block: list[str] = []
    start = 0
    for n, line in enumerate(text.split("\n"), start=1):
        if line.strip():
            if not block:
                start = n
            block.append(line)
        elif block:
            yield start, block
            block = []
    if block:
        yield start, block


def parse_srt(text: str) -> list[Cue]:
    """Đọc nội dung SRT. Chấp nhận BOM, CRLF, thiếu số thứ tự. Khối hỏng → ``SubtitleParseError`` (số khối, số dòng)."""
    cues: list[Cue] = []
    for n, (line_no, lines) in enumerate(iter_blocks(normalize_newlines(text)), start=1):
        timing_line = line_no
        if lines[0].strip().isdigit() and len(lines) > 1:
            lines = lines[1:]
            timing_line += 1
        match = _TIMING.match(lines[0])
        if match is None:
            raise SubtitleParseError(timing_line, f"khối phụ đề thứ {n} không có dòng thời gian hợp lệ "
                                                  "(dạng 00:00:01,000 --> 00:00:02,500).")  # fmt: skip
        try:
            start, end = parse_srt_time(match.group(1)), parse_srt_time(match.group(2))
        except ValueError:
            raise SubtitleParseError(timing_line, f"mốc thời gian không hợp lệ ở khối phụ đề thứ {n}: "
                                                  f"“{lines[0].strip()}”.") from None  # fmt: skip
        if end <= start:  # cùng ràng buộc CHECK (end_ms > start_ms) của bảng cue
            raise SubtitleParseError(timing_line, f"thời điểm kết thúc phải sau thời điểm bắt đầu: “{lines[0].strip()}”.")
        body = "\n".join(line.strip() for line in lines[1:] if line.strip())
        cues.append(Cue(id=None, start_ms=start, end_ms=end, text=body, source=CueSource.IMPORTED))
    return cues


def read_srt(path: Path) -> list[Cue]:
    return parse_srt(Path(path).read_text(encoding="utf-8-sig"))
