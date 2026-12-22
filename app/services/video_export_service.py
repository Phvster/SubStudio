"""Xuất video có phụ đề in sẵn — hardsub MP4 (v1.1, A6 — FR-22, mở rộng của UC08 "Xuất phụ đề").

Phụ đề của dự án → tệp ASS tạm (cùng ``AssWriter`` và kiểu "Default" của A5) → ffmpeg + libass in vào hình. Chạy nền,
báo tiến trình, hủy được; ghi ``.part`` rồi mới đổi tên (ở bộ điều hợp ffmpeg).
"""

from __future__ import annotations

import logging
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from app.domain.errors import AppError
from app.domain.models import SubtitleStyle
from app.infra.media.ffmpeg_adapter import FfmpegAdapter
from app.infra.subtitles.ass_writer import AssWriter
from app.services.export_service import safe_filename
from app.services.project_service import ProjectContext

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[float | None, str], None]
CancelCheck = Callable[[], bool]


class IHardsubRenderer(Protocol):
    def burn_subtitles(
        self,
        src: Path,
        subtitle: Path,
        dst: Path,
        on_progress: Callable[[float], None] | None = None,
        should_cancel: CancelCheck | None = None,
        duration_ms: int | None = None,
    ) -> None: ...


class VideoExportService:
    def __init__(self, renderer: IHardsubRenderer | None = None) -> None:
        self._renderer = renderer or FfmpegAdapter()

    def default_path(self, ctx: ProjectContext) -> Path:
        media = ctx.repo.get_media()
        stem = media.path.stem if media else ctx.project.name
        return ctx.exports_dir / f"{safe_filename(stem)}_phu-de.mp4"

    def export(
        self,
        ctx: ProjectContext,
        dst: Path,
        style: SubtitleStyle | None = None,
        on_progress: ProgressCallback | None = None,
        should_cancel: CancelCheck | None = None,
    ) -> Path:
        report = on_progress or (lambda fraction, message: None)
        media = ctx.repo.get_media()
        if media is None or not media.path.is_file():
            raise AppError("Không tìm thấy video gốc của dự án. Hãy liên kết lại video trước khi xuất.",
                           detail=f"media={media}")  # fmt: skip
        if not media.width or not media.height:
            raise AppError("Tệp gốc không có hình ảnh nên không xuất được video có phụ đề.", detail="width/height trống")
        cues = ctx.repo.list_cues()
        if not cues:
            raise AppError("Dự án chưa có phụ đề để in vào video.", detail="list_cues() rỗng")
        dst = Path(dst)
        if dst.suffix.lower() != ".mp4":
            dst = dst.with_suffix(".mp4")
        if dst.resolve() == media.path.resolve():
            raise AppError("Không được ghi đè lên video gốc. Hãy chọn tên tệp khác.", detail=str(dst))
        report(0.0, "Đang chuẩn bị phụ đề…")
        with tempfile.TemporaryDirectory(prefix="substudio_ass_") as tmp:
            ass = Path(tmp) / "subs.ass"
            AssWriter(style).write(cues, ass)
            self._renderer.burn_subtitles(
                media.path, ass, dst,
                on_progress=lambda f: report(f, f"Đang xuất video có phụ đề… {round(f * 100)}%"),
                should_cancel=should_cancel, duration_ms=media.duration_ms,
            )  # fmt: skip
        logger.info("Đã xuất video có phụ đề (%d dòng): %s", len(cues), dst)
        return dst
