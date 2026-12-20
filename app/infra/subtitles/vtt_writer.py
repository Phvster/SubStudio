"""Bộ ghi WebVTT (.vtt)."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from app.domain.models import Cue
from app.infra.subtitles.time_format import format_vtt
from app.infra.subtitles.writer import prepare_cues, write_text_atomic


def escape_vtt(text: str) -> str:
    """WebVTT coi ``&`` và ``<`` là đánh dấu; ``-->`` trong nội dung làm hỏng cue."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class VttWriter:
    """Tiêu đề ``WEBVTT``, rồi các cue có định danh số thứ tự."""

    extension = ".vtt"

    def render(self, cues: Sequence[Cue]) -> str:
        blocks = ["WEBVTT\n"]
        for n, (cue, lines) in enumerate(prepare_cues(cues), start=1):
            body = "\n".join(escape_vtt(line) for line in lines)
            blocks.append(f"{n}\n{format_vtt(cue.start_ms)} --> {format_vtt(cue.end_ms)}\n{body}\n")
        return "\n".join(blocks)

    def write(self, cues: Sequence[Cue], path: Path) -> None:
        write_text_atomic(path, self.render(cues))
