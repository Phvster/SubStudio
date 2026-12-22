"""Worker chạy tác vụ dài trong QThread, báo về luồng giao diện bằng Signal."""

from __future__ import annotations

import logging
import threading
from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot

from app.domain.errors import AppError, OperationCancelled
from app.domain.models import SubtitleStyle
from app.services.project_service import ProjectContext
from app.services.transcription_service import TranscriptionService
from app.services.video_export_service import VideoExportService
from app.services.waveform_service import WaveformService

logger = logging.getLogger(__name__)


class TranscriptionWorker(QObject):
    """Gọi ``TranscriptionService.run`` ngoài luồng giao diện.

    Hủy: ``cancel()`` bật một ``threading.Event``; service kiểm tra cờ sau mỗi segment (và giữa các bước).
    """

    progress = Signal(object, str)  # (float 0..1 hoặc None = chế độ chờ, thông điệp)
    succeeded = Signal(object)  # TranscriptionResult
    failed = Signal(str, str)  # (thông điệp tiếng Việt, chi tiết kỹ thuật)
    cancelled = Signal()
    done = Signal()  # luôn phát cuối cùng, sau một trong ba tín hiệu trên

    def __init__(
        self, service: TranscriptionService, ctx: ProjectContext, model_name: str, language: str | None,
        vad_filter: bool = True,
    ) -> None:
        super().__init__()
        self._service = service
        self._ctx = ctx
        self._model_name = model_name
        self._language = language
        self._vad_filter = vad_filter
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    @property
    def cancel_requested(self) -> bool:
        return self._cancel.is_set()

    @Slot()
    def run(self) -> None:
        try:
            result = self._service.run(
                self._ctx,
                self._model_name,
                self._language,
                on_progress=self.progress.emit,  # Signal xuyên luồng: Qt tự xếp hàng sang luồng giao diện
                should_cancel=self._cancel.is_set,
                vad_filter=self._vad_filter,
            )
        except OperationCancelled:
            self.cancelled.emit()
        except AppError as exc:
            self.failed.emit(exc.user_message, exc.detail)
        except Exception as exc:  # lưới an toàn: không để worker chết im lặng
            logger.exception("Lỗi không mong muốn trong worker")
            self.failed.emit("Đã xảy ra lỗi không mong muốn khi tạo phụ đề.", repr(exc))
        else:
            self.succeeded.emit(result)
        finally:
            self.done.emit()


class DownloadWorker(QObject):
    """Tải mô hình lần đầu ngoài luồng giao diện (Vòng 3, E1). Cùng giao thức tín hiệu với ``TranscriptionWorker``."""

    progress = Signal(object, str)
    succeeded = Signal()
    failed = Signal(str, str)
    cancelled = Signal()
    done = Signal()

    def __init__(self, service: TranscriptionService, model_name: str) -> None:
        super().__init__()
        self._service = service
        self._model_name = model_name
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    @Slot()
    def run(self) -> None:
        try:
            self._service.download_model(self._model_name, on_progress=self.progress.emit, should_cancel=self._cancel.is_set)
        except OperationCancelled:
            self.cancelled.emit()
        except AppError as exc:
            self.failed.emit(exc.user_message, exc.detail)
        except Exception as exc:  # lưới an toàn
            logger.exception("Lỗi không mong muốn khi tải mô hình")
            self.failed.emit("Đã xảy ra lỗi không mong muốn khi tải mô hình.", repr(exc))
        else:
            self.succeeded.emit()
        finally:
            self.done.emit()


class VideoExportWorker(QObject):
    """Xuất video có phụ đề in sẵn ngoài luồng giao diện (v1.1, A6). Cùng giao thức tín hiệu với ``TranscriptionWorker``."""

    progress = Signal(object, str)
    succeeded = Signal(object)  # Path tệp MP4
    failed = Signal(str, str)
    cancelled = Signal()
    done = Signal()

    def __init__(self, service: VideoExportService, ctx: ProjectContext, dst: Path, style: SubtitleStyle) -> None:
        super().__init__()
        self._service = service
        self._ctx = ctx
        self._dst = dst
        self._style = style
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    @property
    def cancel_requested(self) -> bool:
        return self._cancel.is_set()

    @Slot()
    def run(self) -> None:
        try:
            out = self._service.export(self._ctx, self._dst, self._style, on_progress=self.progress.emit,
                                       should_cancel=self._cancel.is_set)  # fmt: skip
        except OperationCancelled:
            self.cancelled.emit()
        except AppError as exc:
            self.failed.emit(exc.user_message, exc.detail)
        except Exception as exc:  # lưới an toàn
            logger.exception("Lỗi không mong muốn khi xuất video")
            self.failed.emit("Đã xảy ra lỗi không mong muốn khi xuất video.", repr(exc))
        else:
            self.succeeded.emit(out)
        finally:
            self.done.emit()


class WaveformWorker(QObject):
    """Tính dạng sóng ngoài luồng giao diện (v1.1, B1). Không khóa việc sửa phụ đề."""

    loaded = Signal(object)  # Waveform
    failed = Signal(str, str)
    done = Signal()

    def __init__(self, service: WaveformService, ctx: ProjectContext) -> None:
        super().__init__()
        self._service = service
        self._ctx = ctx
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    @Slot()
    def run(self) -> None:
        try:
            wave = self._service.load(self._ctx, should_cancel=self._cancel.is_set)
        except OperationCancelled:
            pass
        except AppError as exc:
            self.failed.emit(exc.user_message, exc.detail)
        except Exception as exc:  # lưới an toàn
            logger.exception("Lỗi không mong muốn khi vẽ dạng sóng")
            self.failed.emit("Không vẽ được dạng sóng.", repr(exc))
        else:
            if not self._cancel.is_set():
                self.loaded.emit(wave)
        finally:
            self.done.emit()
