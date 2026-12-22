"""Giao diện (Protocol) của bộ nhận dạng giọng nói."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from app.domain.models import Segment

# Gọi sau mỗi segment: (segment vừa nhận dạng, tỷ lệ tiến trình 0.0 … 1.0).
SegmentCallback = Callable[[Segment, float], None]
CancelCheck = Callable[[], bool]

# Hiện trong giao diện. large-v3-turbo thêm ở Vòng 2 (quyết định 9, số đo trong docs/devlog.md).
SUPPORTED_MODELS: tuple[str, ...] = ("tiny", "base", "small", "medium", "large-v3-turbo")
# Engine còn nạp được (dùng cho thí nghiệm / scripts/measure.py); đã kiểm tra trong faster_whisper/utils.py 1.2.1.
KNOWN_MODELS: tuple[str, ...] = (*SUPPORTED_MODELS, "large-v3")
DEFAULT_MODEL = "small"
# Mặc định theo ngôn ngữ (Vòng 2): tiếng Việt WER small 18,9% → turbo 10,2%, RTF 0,45 ≤ 1.
DEFAULT_MODEL_BY_LANGUAGE: dict[str, str] = {"vi": "large-v3-turbo"}


def default_model_for(language: str | None) -> str:
    """Mô hình mặc định cho ngôn ngữ (``None`` = tự động → ``DEFAULT_MODEL``)."""
    return DEFAULT_MODEL_BY_LANGUAGE.get(language or "", DEFAULT_MODEL)


@dataclass(frozen=True)
class AsrInfo:
    """Thông tin của một lần nhận dạng, dùng để điền TranscriptionRun."""

    engine: str
    model_name: str
    language: str | None  # ngôn ngữ thực tế (nhận diện được nếu đầu vào là None)
    language_probability: float | None
    duration_ms: int  # thời lượng âm thanh
    params: dict[str, Any] = field(default_factory=dict)


class IAsrEngine(Protocol):
    """Bộ nhận dạng. Lớp dịch vụ chỉ phụ thuộc vào Protocol này, không phụ thuộc faster-whisper."""

    name: str

    def params(self) -> dict[str, Any]:
        """Tham số cố định của bộ nhận dạng, lưu vào ``TranscriptionRun.params``."""
        ...

    def is_downloaded(self, model_name: str) -> bool:
        """Mô hình đã có trên máy chưa (chưa có → lần chạy đầu cần Internet)."""
        ...

    def download(
        self,
        model_name: str,
        on_progress: Callable[[int, int], None] | None = None,
        should_cancel: CancelCheck | None = None,
    ) -> None:
        """Tải mô hình (ngoại lệ mạng duy nhất); báo (byte đã tải, tổng byte); hủy → OperationCancelled."""
        ...

    def load(self, model_name: str) -> None:
        """Nạp mô hình (có thể tải về ở lần đầu). Chạy lâu và KHÔNG hủy được."""
        ...

    def transcribe(
        self,
        audio_path: Path,
        language: str | None,
        on_segment: SegmentCallback | None = None,
        should_cancel: CancelCheck | None = None,
        *,
        model_name: str = DEFAULT_MODEL,
        initial_prompt: str | None = None,
        hotwords: str | None = None,
        vad_filter: bool = True,
    ) -> tuple[list[Segment], AsrInfo]:
        """Nhận dạng toàn bộ tệp. ``language=None`` = tự nhận diện. ``vad_filter``: lọc đoạn không có tiếng nói (mặc định bật).

        Kiểm tra ``should_cancel`` sau mỗi segment; nếu hủy thì ném ``OperationCancelled``.
        """
        ...
