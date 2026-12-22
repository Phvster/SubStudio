"""Xuất phụ đề của dự án ra tệp SRT/VTT/ASS (ASS từ v1.1, A5)."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

from app.domain.errors import AppError
from app.domain.models import SubtitleStyle
from app.infra.subtitles.ass_writer import AssWriter
from app.infra.subtitles.srt_writer import SrtWriter
from app.infra.subtitles.vtt_writer import VttWriter
from app.infra.subtitles.writer import ISubtitleWriter
from app.services.project_service import ProjectContext

logger = logging.getLogger(__name__)

_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def safe_filename(name: str, fallback: str = "phu_de") -> str:
    """Tên tệp hợp lệ trên Windows; giữ nguyên dấu tiếng Việt và khoảng trắng."""
    cleaned = _INVALID_FILENAME_CHARS.sub("_", name).strip().rstrip(". ")
    if not cleaned or cleaned.upper() in _WINDOWS_RESERVED:
        return fallback
    return cleaned[:120]


class ExportService:
    def __init__(self, writers: Mapping[str, ISubtitleWriter] | None = None) -> None:
        default: dict[str, ISubtitleWriter] = {"srt": SrtWriter(), "vtt": VttWriter(), "ass": AssWriter()}
        self._writers: dict[str, ISubtitleWriter] = dict(writers or default)

    @property
    def formats(self) -> list[str]:
        return list(self._writers)

    def default_path(self, ctx: ProjectContext, fmt: str) -> Path:
        """``<dự án>/exports/<tên video>.<định dạng>`` (không có video thì dùng tên dự án)."""
        media = ctx.repo.get_media()
        stem = media.path.stem if media else ctx.project.name
        return ctx.exports_dir / f"{safe_filename(stem)}{self._writer(fmt).extension}"

    def backup_path(self, ctx: ProjectContext, fmt: str, now: datetime) -> Path:
        """Bản lưu trước khi nhận dạng lại: ``exports/<tên>_truoc-nhan-dang-lai_<YYYYmmdd-HHMMSS>.srt`` (C4)."""
        default = self.default_path(ctx, fmt)
        return default.with_name(f"{default.stem}_truoc-nhan-dang-lai_{now:%Y%m%d-%H%M%S}{default.suffix}")

    def export(self, ctx: ProjectContext, fmt: str, dst: Path | None = None, style: SubtitleStyle | None = None) -> Path:
        """``style``: kiểu Default của tệp ASS (bỏ qua với SRT/VTT)."""
        writer = self._writer(fmt)
        if style is not None and isinstance(writer, AssWriter):
            writer = AssWriter(style)
        cues = ctx.repo.list_cues()
        if not cues:
            raise AppError("Dự án chưa có phụ đề để xuất. Hãy tạo phụ đề trước.", detail="list_cues() rỗng")
        path = Path(dst) if dst is not None else self.default_path(ctx, fmt)
        try:
            writer.write(cues, path)
        except OSError as exc:
            raise AppError(f"Không ghi được tệp phụ đề: {path}. Hãy kiểm tra quyền ghi và dung lượng ổ đĩa.",
                           detail=repr(exc)) from exc  # fmt: skip
        logger.info("Đã xuất %d cue ra %s", len(cues), path)
        return path

    def _writer(self, fmt: str) -> ISubtitleWriter:
        try:
            return self._writers[fmt.lower().lstrip(".")]
        except KeyError:
            raise AppError(f"Định dạng '{fmt}' chưa được hỗ trợ.", detail=f"hỗ trợ: {self.formats}") from None
