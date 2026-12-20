"""Giao diện bộ ghi phụ đề và tiện ích dùng chung."""

from __future__ import annotations

import logging
import os
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from app.domain.models import Cue

logger = logging.getLogger(__name__)


class ISubtitleWriter(Protocol):
    """Bộ ghi một định dạng phụ đề."""

    extension: str  # ví dụ ".srt"

    def render(self, cues: Sequence[Cue]) -> str:
        """Tạo nội dung tệp (chuỗi Unicode)."""
        ...

    def write(self, cues: Sequence[Cue], path: Path) -> None:
        """Ghi tệp UTF-8."""
        ...


def prepare_cues(cues: Sequence[Cue]) -> list[tuple[Cue, list[str]]]:
    """Sắp theo thời gian bắt đầu, bỏ cue rỗng, bỏ dòng trống bên trong (dòng trống kết thúc khối trong SRT/VTT)."""
    out: list[tuple[Cue, list[str]]] = []
    for cue in sorted(cues, key=lambda c: (c.start_ms, c.end_ms)):
        lines = [line.strip() for line in cue.text.replace("\r", "").split("\n") if line.strip()]
        if not lines:
            logger.warning("Bỏ qua cue rỗng id=%s tại %d ms", cue.id, cue.start_ms)
            continue
        out.append((cue, lines))
    return out


def write_text_atomic(path: Path, content: str) -> None:
    """Ghi UTF-8 (không BOM, xuống dòng LF) vào tệp tạm rồi đổi tên — không để lại tệp ghi dở."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
