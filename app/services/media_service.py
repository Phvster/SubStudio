"""Nhập video vào dự án và chuẩn bị tệp âm thanh (có cache)."""

from __future__ import annotations

import logging
from enum import StrEnum
from pathlib import Path
from typing import Protocol

from app.domain.errors import AppError
from app.domain.models import MediaFile
from app.services.common import CancelCheck, Clock, FractionCallback, epoch_ms
from app.services.project_service import ProjectContext

logger = logging.getLogger(__name__)

NO_AUDIO_MSG = "Video này không có âm thanh nên không thể tạo phụ đề."
_WAV_HEADER_BYTES = 44
RELINK_TOLERANCE_MS = 100  # video chọn lại phải lệch thời lượng ≤ 100 ms so với video gốc (Vòng 3, C1)


class MediaStatus(StrEnum):
    NONE = "none"  # dự án cũ chưa có video
    OK = "ok"
    MISSING = "missing"  # không còn ở đường dẫn cũ
    CHANGED = "changed"  # còn đó nhưng khác file_size/mtime


def relink_problem(original: MediaFile, candidate: MediaFile, tolerance_ms: int = RELINK_TOLERANCE_MS) -> str | None:
    """Lý do (tiếng Việt) khiến ``candidate`` không thể thay cho video gốc; ``None`` = khớp."""
    if not candidate.has_audio:
        return NO_AUDIO_MSG
    diff = abs(candidate.duration_ms - original.duration_ms)
    if diff > tolerance_ms:
        def sec(ms: int) -> str:
            return f"{ms / 1000:.2f}".replace(".", ",") + " s"

        return (f"Video đã chọn dài {sec(candidate.duration_ms)}, video gốc dài {sec(original.duration_ms)} "
                f"(lệch {sec(diff)}, cho phép tối đa {tolerance_ms} ms). Có thể đây không phải cùng một video.")  # fmt: skip
    return None


class IProbe(Protocol):
    def probe(self, path: Path) -> MediaFile: ...


class IAudioExtractor(Protocol):
    def extract_audio(
        self,
        src: Path,
        dst: Path,
        on_progress: FractionCallback | None = None,
        should_cancel: CancelCheck | None = None,
        duration_ms: int | None = None,
    ) -> None: ...


class MediaService:
    def __init__(self, probe: IProbe, extractor: IAudioExtractor, clock: Clock = epoch_ms) -> None:
        self._probe = probe
        self._extractor = extractor
        self._clock = clock

    def probe(self, path: Path) -> MediaFile:
        return self._probe.probe(Path(path))

    def probe_for_import(self, path: Path) -> MediaFile:
        """Đọc thông tin video và kiểm tra có âm thanh — gọi TRƯỚC khi tạo thư mục dự án (B2)."""
        path = Path(path)
        if not path.is_file():
            raise AppError(f"Không tìm thấy tệp video: {path}", detail="không phải tệp")
        media = self._probe.probe(path)
        if not media.has_audio:
            raise AppError(NO_AUDIO_MSG, detail=f"{media.path}: không có luồng âm thanh")
        return media

    def import_media(self, ctx: ProjectContext, path: Path) -> MediaFile:
        """Gắn video cho dự án CŨ chưa có video (dự án tạo ở Vòng 1). Dự án mới gắn video ngay khi tạo."""
        if ctx.repo.get_media() is not None:
            raise AppError("Dự án này đã có video. Muốn dùng video khác, hãy tạo dự án mới.",
                           detail="media_file đã tồn tại")  # fmt: skip
        media = self.probe_for_import(path)
        ctx.repo.set_media(media)
        ctx.repo.touch(self._clock())
        logger.info("Đã nhập video %s (%d ms)", media.path, media.duration_ms)
        return media

    def require_media(self, ctx: ProjectContext) -> MediaFile:
        """Video của dự án, kiểm tra tệp gốc vẫn còn và chưa bị thay đổi."""
        media = ctx.repo.get_media()
        if media is None:
            raise AppError("Dự án chưa có video. Hãy nhập video trước.", detail="media_file trống")
        if not media.has_audio:
            raise AppError(NO_AUDIO_MSG, detail="has_audio=False")
        try:
            stat = media.path.stat()
        except OSError as exc:
            raise AppError(f"Không tìm thấy video gốc: {media.path}. Video có thể đã bị di chuyển hoặc xóa.",
                           detail=repr(exc)) from exc  # fmt: skip
        if stat.st_size != media.file_size or stat.st_mtime_ns // 1_000_000 != media.mtime:
            raise AppError("Video gốc đã bị thay đổi kể từ khi nhập vào dự án.",
                           detail=f"size {media.file_size}->{stat.st_size}, mtime {media.mtime}->"
                                  f"{stat.st_mtime_ns // 1_000_000}")  # fmt: skip
        return media

    def media_status(self, ctx: ProjectContext) -> MediaStatus:
        media = ctx.repo.get_media()
        if media is None:
            return MediaStatus.NONE
        try:
            stat = media.path.stat()
        except OSError:
            return MediaStatus.MISSING
        if not media.path.is_file():
            return MediaStatus.MISSING
        if stat.st_size != media.file_size or stat.st_mtime_ns // 1_000_000 != media.mtime:
            return MediaStatus.CHANGED
        return MediaStatus.OK

    def relink_media(self, ctx: ProjectContext, path: Path) -> MediaFile:
        """Liên kết lại video đã di chuyển/đổi tên (FR-03). Phải có âm thanh và lệch thời lượng ≤ 100 ms.

        Khớp → cập nhật path/file_size/mtime trong MỘT giao dịch; tệp khác kích thước → xóa cache ``audio.wav`` (tách lại
        ở lần nhận dạng sau). Không khớp → AppError nêu lý do, dự án giữ nguyên.
        """
        original = ctx.repo.get_media()
        if original is None:
            raise AppError("Dự án chưa có video để liên kết lại.", detail="media_file trống")
        path = Path(path)
        if not path.is_file():
            raise AppError(f"Không tìm thấy tệp video: {path}", detail="không phải tệp")
        candidate = self._probe.probe(path)
        problem = relink_problem(original, candidate)
        if problem:
            raise AppError(problem, detail=f"relink {original.path} -> {candidate.path}: "
                                           f"{original.duration_ms} vs {candidate.duration_ms} ms")  # fmt: skip
        if candidate.file_size != original.file_size and ctx.audio_path.exists():
            ctx.audio_path.unlink()  # trước khi ghi CSDL: nếu ghi lỗi thì chỉ mất cache (tự tách lại), không sai lệch
            logger.info("Video liên kết lại khác kích thước → xóa cache âm thanh")
        ctx.repo.relink_media(candidate.path, candidate.file_size, candidate.mtime, self._clock())
        logger.info("Đã liên kết lại video %s → %s", original.path, candidate.path)
        return ctx.repo.get_media() or candidate

    def has_cached_audio(self, ctx: ProjectContext) -> bool:
        p = ctx.audio_path
        return p.is_file() and p.stat().st_size > _WAV_HEADER_BYTES

    def ensure_audio(
        self,
        ctx: ProjectContext,
        on_progress: FractionCallback | None = None,
        should_cancel: CancelCheck | None = None,
    ) -> Path:
        """Trả về ``cache/audio.wav``; chỉ gọi ffmpeg khi chưa có cache.

        Cache luôn hợp lệ vì video của dự án cố định và ``require_media`` đã kiểm tra kích thước/mtime.
        """
        media = self.require_media(ctx)
        if self.has_cached_audio(ctx):
            logger.info("Dùng lại âm thanh đã tách: %s", ctx.audio_path)
            return ctx.audio_path
        self._extractor.extract_audio(
            media.path, ctx.audio_path, on_progress=on_progress, should_cancel=should_cancel,
            duration_ms=media.duration_ms,
        )  # fmt: skip
        return ctx.audio_path
