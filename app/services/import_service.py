"""Nhập tệp phụ đề có sẵn SRT/VTT vào dự án (v1.1, A4 — FR-17).

Đọc + chuẩn hóa ở đây; việc THAY toàn bộ cue đi qua ``EditingService.plan_import`` → một bước hoàn tác, một giao dịch.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from app.domain.editing import normalize_cue_text
from app.domain.errors import AppError
from app.domain.models import Cue, CueSource
from app.infra.subtitles.reader import READERS, SubtitleParseError, read_subtitle_file

logger = logging.getLogger(__name__)

IMPORT_FILTER = "Phụ đề (*.srt *.vtt);;SubRip (*.srt);;WebVTT (*.vtt)"


class ImportService:
    def __init__(self, reader: Callable[[Path], list[Cue]] = read_subtitle_file) -> None:
        self._reader = reader

    def read(self, path: Path) -> list[Cue]:
        path = Path(path)
        if path.suffix.lower() not in READERS:
            raise AppError("Chỉ nhập được tệp phụ đề .srt hoặc .vtt.", detail=f"suffix={path.suffix!r}")
        try:
            raw = self._reader(path)
        except SubtitleParseError as exc:
            raise AppError(f"Tệp phụ đề bị lỗi, chưa nhập gì.\n{exc}", detail=f"{path}: line {exc.line}") from exc
        except OSError as exc:
            raise AppError(f"Không đọc được tệp: {path}", detail=repr(exc)) from exc
        cues = [Cue(None, c.start_ms, c.end_ms, normalize_cue_text(c.text), CueSource.IMPORTED) for c in raw]
        if not cues:
            raise AppError("Tệp không có dòng phụ đề nào.", detail=str(path))
        logger.info("Đọc %d dòng phụ đề từ %s", len(cues), path)
        return sorted(cues, key=lambda c: (c.start_ms, c.end_ms))
