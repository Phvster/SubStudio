"""Đỉnh biên độ của ``cache/audio.wav`` để vẽ dải dạng sóng (v1.1, B1). Đọc theo khối → bộ nhớ không phụ thuộc độ dài."""

from __future__ import annotations

import wave
from collections.abc import Callable
from pathlib import Path

import numpy as np

from app.domain.errors import AppError, OperationCancelled

_CHUNK_SECONDS = 30


def peaks_of(samples: np.ndarray, samples_per_bucket: int) -> np.ndarray:
    """Giá trị tuyệt đối lớn nhất của mỗi nhóm ``samples_per_bucket`` mẫu (nhóm cuối có thể thiếu), trong [0, 1]."""
    if samples.size == 0:
        return np.zeros(0, dtype=np.float32)
    n = -(-samples.size // samples_per_bucket)
    padded = np.zeros(n * samples_per_bucket, dtype=np.float32)
    padded[: samples.size] = np.abs(samples)
    return padded.reshape(n, samples_per_bucket).max(axis=1)


def read_peaks(path: Path, ms_per_bucket: int = 10, should_cancel: Callable[[], bool] | None = None) -> np.ndarray:
    """WAV PCM 16-bit (mono hoặc nhiều kênh) → mảng float32 đỉnh mỗi ``ms_per_bucket`` ms."""
    try:
        with wave.open(str(path), "rb") as w:
            rate, channels, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
            if width != 2:
                raise AppError("Tệp âm thanh trung gian không đúng định dạng.", detail=f"sampwidth={width}")
            per_bucket = max(1, rate * ms_per_bucket // 1000)
            chunk_frames = per_bucket * max(1, (rate * _CHUNK_SECONDS) // per_bucket)  # bội số của một nhóm
            parts: list[np.ndarray] = []
            while True:
                if should_cancel is not None and should_cancel():
                    raise OperationCancelled()
                data = w.readframes(chunk_frames)
                if not data:
                    break
                samples = np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0
                if channels > 1:
                    samples = np.abs(samples.reshape(-1, channels)).max(axis=1)
                parts.append(peaks_of(samples, per_bucket))
    except (wave.Error, EOFError, OSError) as exc:
        raise AppError("Không đọc được âm thanh để vẽ dạng sóng.", detail=repr(exc)) from exc
    return np.concatenate(parts) if parts else np.zeros(0, dtype=np.float32)
