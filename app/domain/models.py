"""Mô hình miền của SubStudio.

Chỉ dùng thư viện chuẩn: KHÔNG import Qt, sqlite3, ffmpeg hay faster-whisper.
Mọi mốc thời gian trong video là ``int`` mili-giây; thời điểm theo đồng hồ là ``int`` epoch mili-giây.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any


class RunStatus(StrEnum):
    """Trạng thái một lần nhận dạng."""

    RUNNING = "running"
    DONE = "done"
    CANCELLED = "cancelled"
    FAILED = "failed"


class CueSource(StrEnum):
    """Nguồn gốc của một cue phụ đề."""

    AI = "ai"
    MANUAL = "manual"
    IMPORTED = "imported"


class Severity(StrEnum):
    """Mức độ của một lỗi kiểm tra."""

    CRITICAL = "critical"
    WARNING = "warning"


@dataclass(frozen=True)
class SegmentationRules:
    """Quy tắc phân đoạn phụ đề. Giá trị mặc định theo CLAUDE.md."""

    max_chars_per_line: int = 42
    max_lines: int = 2
    min_duration_ms: int = 833
    max_duration_ms: int = 7000
    max_cps: float = 17.0
    min_gap_ms: int = 80
    pause_ms: int = 500

    def __post_init__(self) -> None:
        if self.max_chars_per_line <= 0:
            raise ValueError("max_chars_per_line phải > 0")
        if self.max_lines <= 0:
            raise ValueError("max_lines phải > 0")
        if self.min_duration_ms < 0 or self.min_gap_ms < 0 or self.pause_ms < 0:
            raise ValueError("min_duration_ms, min_gap_ms, pause_ms không được âm")
        if self.max_duration_ms <= self.min_duration_ms:
            raise ValueError("max_duration_ms phải lớn hơn min_duration_ms")
        if self.max_cps <= 0:
            raise ValueError("max_cps phải > 0")

    @property
    def max_chars_per_cue(self) -> int:
        """Số ký tự tối đa của cả cue (không tính ký tự xuống dòng)."""
        return self.max_chars_per_line * self.max_lines


@dataclass
class Project:
    """Một dự án phụ đề, gắn cố định với một video."""

    id: int | None
    name: str
    created_at: int
    updated_at: int
    rules: SegmentationRules = field(default_factory=SegmentationRules)
    schema_version: int = 1


@dataclass(frozen=True)
class MediaFile:
    """Thông tin tệp video/âm thanh do ffprobe đọc được."""

    path: Path
    file_size: int
    mtime: int  # epoch mili-giây
    duration_ms: int
    width: int | None
    height: int | None
    fps: float | None
    video_codec: str | None
    audio_codec: str | None
    has_audio: bool


@dataclass
class TranscriptionRun:
    """Một lần chạy nhận dạng giọng nói."""

    id: int | None
    engine: str
    model_name: str
    language: str | None  # None = tự động; sau khi chạy lưu ngôn ngữ nhận diện được
    params: dict[str, Any]
    status: RunStatus
    started_at: int
    finished_at: int | None = None
    elapsed_ms: int | None = None


def _check_span(start_ms: int, end_ms: int, what: str) -> None:
    if start_ms < 0:
        raise ValueError(f"{what}: start_ms âm ({start_ms})")
    if end_ms < start_ms:
        raise ValueError(f"{what}: end_ms ({end_ms}) nhỏ hơn start_ms ({start_ms})")


@dataclass(frozen=True)
class Word:
    """Một từ do AI nhận dạng. Bất biến: kết quả gốc của AI không bị sửa."""

    idx: int
    start_ms: int
    end_ms: int
    text: str
    probability: float

    def __post_init__(self) -> None:
        _check_span(self.start_ms, self.end_ms, "Word")


@dataclass(frozen=True)
class Segment:
    """Một đoạn do AI nhận dạng. Bất biến: kết quả gốc của AI không bị sửa."""

    idx: int
    start_ms: int
    end_ms: int
    text: str
    avg_logprob: float
    no_speech_prob: float
    compression_ratio: float
    words: list[Word] = field(default_factory=list)

    def __post_init__(self) -> None:
        _check_span(self.start_ms, self.end_ms, "Segment")


@dataclass
class Cue:
    """Một dòng phụ đề — đối tượng duy nhất người dùng được sửa.

    Không kiểm tra start/end trong hàm khởi tạo: cue sai thời gian là việc
    của ValidationService phát hiện và báo cho người dùng.
    """

    id: int | None
    start_ms: int
    end_ms: int
    text: str
    source: CueSource = CueSource.AI
    segment_id: int | None = None  # segment chứa từ ĐẦU TIÊN của cue
    needs_review: bool = False
    edited_at: int | None = None  # epoch ms lần người dùng sửa gần nhất; None = chưa sửa (Vòng 2, quyết định 3)

    @property
    def is_edited(self) -> bool:
        """Đã bị người dùng chỉnh (nội dung, giờ, tách/gộp…) — dùng để cảnh báo trước khi nhận dạng lại."""
        return self.source is CueSource.MANUAL or self.edited_at is not None

    @property
    def duration_ms(self) -> int:
        return self.end_ms - self.start_ms

    @property
    def lines(self) -> list[str]:
        return self.text.split("\n")

    @property
    def char_count(self) -> int:
        """Số ký tự hiển thị (không tính ký tự xuống dòng)."""
        return len(self.text.replace("\n", ""))

    @property
    def cps(self) -> float:
        """Số ký tự mỗi giây; 0.0 nếu thời lượng không dương."""
        if self.duration_ms <= 0:
            return 0.0
        return self.char_count * 1000 / self.duration_ms


@dataclass(frozen=True)
class ValidationIssue:
    """Một lỗi/cảnh báo kiểm tra trên một cue."""

    cue_id: int | None
    code: str
    severity: Severity
    message: str


@dataclass(frozen=True)
class ProjectSummary:
    """Thông tin rút gọn của một dự án cho thẻ "Dự án gần đây" (v1.1) — đọc mà không mở/nâng cấp dự án."""

    folder: Path
    name: str
    updated_at: int  # epoch ms
    video_name: str | None
    duration_ms: int | None
    cue_count: int


@dataclass(frozen=True)
class SubtitleStyle:
    """Kiểu "Default" của tệp ASS và của phụ đề in sẵn vào video (v1.1, A5/A6). Màu dạng ``#RRGGBB``.

    Cỡ chữ theo khung chuẩn 1920×1080 (``PlayResY = 1080``) — trình phát tự co giãn theo video thật."""

    font_name: str = "Arial"
    font_size: int = 60
    primary_color: str = "#FFFFFF"
    outline_color: str = "#000000"
    outline_width: float = 3.0
    bold: bool = False

    def __post_init__(self) -> None:
        if not self.font_name.strip():
            raise ValueError("font_name không được rỗng")
        if not 8 <= self.font_size <= 200:
            raise ValueError("font_size phải trong 8..200")
        if not 0 <= self.outline_width <= 10:
            raise ValueError("outline_width phải trong 0..10")
        for color in (self.primary_color, self.outline_color):
            if len(color) != 7 or color[0] != "#" or any(ch not in "0123456789abcdefABCDEF" for ch in color[1:]):
                raise ValueError(f"Màu không hợp lệ: {color!r}")
