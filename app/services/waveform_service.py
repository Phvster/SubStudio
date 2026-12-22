"""Dạng sóng âm thanh cho dải dưới video (v1.1, B1): tách âm thanh nếu chưa có cache, rồi tính đỉnh — chạy nền."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from app.infra.media.waveform import read_peaks
from app.services.media_service import MediaService
from app.services.project_service import ProjectContext

logger = logging.getLogger(__name__)

MS_PER_BUCKET = 10


@dataclass(frozen=True)
class Waveform:
    peaks: np.ndarray  # float32, đỉnh mỗi ``ms_per_bucket`` ms, trong [0, 1]
    ms_per_bucket: int

    @property
    def duration_ms(self) -> int:
        return int(self.peaks.size * self.ms_per_bucket)

    def max_between(self, start_ms: int, end_ms: int) -> float:
        a = max(0, start_ms // self.ms_per_bucket)
        b = min(self.peaks.size, max(a + 1, -(-end_ms // self.ms_per_bucket)))
        return float(self.peaks[a:b].max()) if b > a else 0.0


class WaveformService:
    def __init__(self, media: MediaService) -> None:
        self._media = media

    def load(self, ctx: ProjectContext, should_cancel: Callable[[], bool] | None = None) -> Waveform:
        audio = self._media.ensure_audio(ctx, should_cancel=should_cancel)  # có cache thì không gọi ffmpeg
        peaks = read_peaks(audio, MS_PER_BUCKET, should_cancel)
        logger.info("Dạng sóng: %d nhóm × %d ms", peaks.size, MS_PER_BUCKET)
        return Waveform(peaks, MS_PER_BUCKET)
