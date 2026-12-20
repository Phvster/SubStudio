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

SUPPORTED_MODELS: tuple[str, ...] = ("tiny", "base", "small", "medium")
DEFAULT_MODEL = "small"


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
    ) -> tuple[list[Segment], AsrInfo]:
        """Nhận dạng toàn bộ tệp. ``language=None`` = tự nhận diện.

        Kiểm tra ``should_cancel`` sau mỗi segment; nếu hủy thì ném ``OperationCancelled``.
        """
        ...
