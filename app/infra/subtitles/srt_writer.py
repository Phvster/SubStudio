"""Bộ ghi SubRip (.srt)."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from app.domain.models import Cue
from app.infra.subtitles.time_format import format_srt
from app.infra.subtitles.writer import prepare_cues, write_text_atomic


class SrtWriter:
    """Đánh số từ 1 theo thứ tự thời gian; mỗi khối: số, ``start --> end``, các dòng chữ, một dòng trống."""

    extension = ".srt"

    def render(self, cues: Sequence[Cue]) -> str:
        blocks = [
            f"{n}\n{format_srt(cue.start_ms)} --> {format_srt(cue.end_ms)}\n" + "\n".join(lines) + "\n"
            for n, (cue, lines) in enumerate(prepare_cues(cues), start=1)
        ]
        return "\n".join(blocks)

    def write(self, cues: Sequence[Cue], path: Path) -> None:
        write_text_atomic(path, self.render(cues))
