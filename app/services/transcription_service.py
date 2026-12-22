"""Điều phối một lần tạo phụ đề: kiểm tra video → tách âm thanh (cache) → nạp mô hình → nhận dạng → phân đoạn → lưu.

Chạy được trong luồng worker: chỉ dùng callback thuần Python, không import Qt.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from app.domain.errors import AppError, OperationCancelled
from app.domain.models import Cue, RunStatus, Segment, TranscriptionRun
from app.domain.vocabulary import HintMode, build_hints
from app.infra.asr.base import IAsrEngine
from app.infra.asr.base import default_model_for as default_model_for  # cho UI (không gọi infra)
from app.services.common import CancelCheck, Clock, ProgressCallback, epoch_ms, monotonic_ms
from app.services.media_service import MediaService
from app.services.project_service import ProjectContext
from app.services.segmentation import ICompoundDetector, build_cues

logger = logging.getLogger(__name__)

# Tỷ trọng các bước trên thanh tiến trình chung.
_EXTRACT_SHARE = 0.05


@dataclass
class TranscriptionResult:
    run: TranscriptionRun
    cues: list[Cue]
    segment_count: int
    timings_ms: dict[str, int] = field(default_factory=dict)  # extract, load, asr, segmentation, save


class TranscriptionService:
    def __init__(
        self,
        media: MediaService,
        engine: IAsrEngine,
        clock: Clock = epoch_ms,
        timer: Clock = monotonic_ms,
        compounds: ICompoundDetector | None = None,
    ) -> None:
        self._media = media
        self._engine = engine
        self._compounds = compounds  # Vòng 3, Phần D: tránh ngắt dòng giữa từ ghép (None = tắt)
        self._clock = clock
        self._timer = timer

    def is_model_downloaded(self, model_name: str) -> bool:
        return self._engine.is_downloaded(model_name)

    def download_model(
        self, model_name: str, on_progress: ProgressCallback | None = None, should_cancel: CancelCheck | None = None
    ) -> None:
        """Tải mô hình lần đầu, báo tiến trình "Đang tải mô hình X: a/b MB" (Vòng 3, E1)."""
        report = on_progress or (lambda fraction, message: None)
        report(None, f"Đang kết nối để tải mô hình {model_name}…")

        def on_bytes(done: int, total: int) -> None:
            mb = 1024 * 1024
            fraction = done / total if total else None
            report(fraction, f"Đang tải mô hình {model_name}: {done / mb:.0f}/{total / mb:.0f} MB")

        self._engine.download(model_name, on_bytes, should_cancel)
        logger.info("Đã tải mô hình %s", model_name)

    def run(
        self,
        ctx: ProjectContext,
        model_name: str,
        language: str | None,
        on_progress: ProgressCallback | None = None,
        should_cancel: CancelCheck | None = None,
        hint_mode: HintMode = HintMode.BOTH,
        vad_filter: bool = True,
    ) -> TranscriptionResult:
        """Tạo phụ đề cho video của dự án. ``language=None`` = tự nhận diện.

        Từ điển dự án (nếu có) được truyền cho bộ nhận dạng theo ``hint_mode`` và ghi vào ``run.params``.

        Thành công: run ``done``, segment/word thêm mới, cue được thay toàn bộ — trong MỘT giao dịch.
        Hủy (``OperationCancelled``) hoặc lỗi (``AppError``): ghi run ``cancelled``/``failed``, dữ liệu cũ giữ nguyên,
        rồi ném lại ngoại lệ cho lớp trên.
        """
        report = on_progress or (lambda fraction, message: None)
        cancelled = should_cancel or (lambda: False)
        media = self._media.require_media(ctx)  # trước khi ghi run: video thiếu thì không có gì để ghi

        run = self._engine_run_record(model_name, language)
        run.params["vad_filter"] = vad_filter
        ctx.repo.start_run(run)
        t_start = self._timer()
        timings: dict[str, int] = {}
        try:
            # 1. Tách âm thanh (hoặc dùng cache).
            report(0.0, "Đang tách âm thanh…")
            t = self._timer()
            audio = self._media.ensure_audio(
                ctx,
                on_progress=lambda f: report(f * _EXTRACT_SHARE, "Đang tách âm thanh…"),
                should_cancel=cancelled,
            )
            timings["extract"] = self._timer() - t
            if cancelled():
                raise OperationCancelled()

            # 2. Nạp mô hình: không hủy được, không biết tiến trình → chế độ chờ (quyết định 9).
            report(None, f"Đang nạp mô hình {model_name}…")
            t = self._timer()
            self._engine.load(model_name)
            timings["load"] = self._timer() - t
            if cancelled():
                raise OperationCancelled()

            # 3. Nhận dạng.
            report(_EXTRACT_SHARE, "Đang nhận dạng giọng nói…")
            count = 0

            def on_segment(_seg: Segment, fraction: float) -> None:
                nonlocal count
                count += 1
                report(_EXTRACT_SHARE + (1 - _EXTRACT_SHARE) * fraction, f"Đang nhận dạng… ({count} đoạn)")

            t = self._timer()
            hints = build_hints(ctx.repo.get_vocabulary(), hint_mode)
            if hints.dropped_terms:
                logger.warning("Từ điển quá dài, bỏ %d mục cuối: %s", len(hints.dropped_terms), hints.dropped_terms)
            segments, info = self._engine.transcribe(
                audio, language, on_segment=on_segment, should_cancel=cancelled, model_name=model_name,
                initial_prompt=hints.initial_prompt, hotwords=hints.hotwords, vad_filter=vad_filter,
            )  # fmt: skip
            timings["asr"] = self._timer() - t
            if cancelled():
                raise OperationCancelled()

            # 4. Phân đoạn (segment_id = Segment.idx; kho đổi sang id CSDL khi lưu).
            t = self._timer()
            cues = build_cues(segments, ctx.project.rules, media_duration_ms=media.duration_ms, compounds=self._compounds)
            timings["segmentation"] = self._timer() - t

            # 5. Lưu trong một giao dịch.
            report(1.0, "Đang lưu kết quả…")
            run.language = info.language
            run.params = {**info.params, "vad_filter": vad_filter, "language_requested": language,
                          "language_probability": info.language_probability,
                          "vocabulary_mode": str(hint_mode), "vocabulary_terms": list(hints.used_terms)}  # fmt: skip
            run.finished_at = self._clock()
            run.elapsed_ms = self._timer() - t_start
            t = self._timer()
            saved = ctx.repo.complete_run(run, segments, cues)
            timings["save"] = self._timer() - t
        except OperationCancelled:
            self._finish(ctx, run, RunStatus.CANCELLED, t_start)
            logger.info("Run %s đã bị hủy", run.id)
            raise
        except AppError as exc:
            self._finish(ctx, run, RunStatus.FAILED, t_start)
            logger.error("Run %s thất bại: %s | %s", run.id, exc.user_message, exc.detail)
            raise
        except Exception as exc:
            self._finish(ctx, run, RunStatus.FAILED, t_start)
            logger.exception("Run %s lỗi không mong muốn", run.id)
            raise AppError("Đã xảy ra lỗi không mong muốn khi tạo phụ đề.", detail=repr(exc)) from exc

        ctx.repo.touch(self._clock())
        logger.info("Run %s xong: %d segment, %d cue, %s", run.id, len(segments), len(saved), timings)
        return TranscriptionResult(run=run, cues=saved, segment_count=len(segments), timings_ms=timings)

    def _engine_run_record(self, model_name: str, language: str | None) -> TranscriptionRun:
        return TranscriptionRun(
            id=None, engine=self._engine.name, model_name=model_name, language=language,
            params={**self._engine.params(), "language_requested": language}, status=RunStatus.RUNNING, started_at=self._clock(),
        )  # fmt: skip

    def _finish(self, ctx: ProjectContext, run: TranscriptionRun, status: RunStatus, t_start: int) -> None:
        run.finished_at = self._clock()
        run.elapsed_ms = self._timer() - t_start
        try:
            ctx.repo.finish_run(run, status)
        except Exception:  # không để lỗi ghi log che mất lỗi gốc
            logger.exception("Không ghi được trạng thái %s cho run %s", status, run.id)
