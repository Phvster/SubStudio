"""Giao diện kho lưu trữ dự án (lớp dịch vụ chỉ phụ thuộc vào Protocol này)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from app.domain.models import Cue, MediaFile, Project, RunStatus, Segment, TranscriptionRun


class IProjectRepository(Protocol):
    """Kho dữ liệu của MỘT dự án đang mở."""

    def get_project(self) -> Project: ...

    def update_project(self, project: Project) -> None: ...

    def touch(self, now_ms: int) -> None:
        """Cập nhật ``project.updated_at``."""
        ...

    def get_media(self) -> MediaFile | None: ...

    def set_media(self, media: MediaFile) -> None:
        """Gắn video cho dự án. Dự án đã có video → AppError (không cho thay video)."""
        ...

    def start_run(self, run: TranscriptionRun) -> TranscriptionRun:
        """Ghi ngay một dòng run trạng thái ``running``; trả về run có ``id``."""
        ...

    def complete_run(self, run: TranscriptionRun, segments: Sequence[Segment], cues: Sequence[Cue]) -> list[Cue]:
        """Trong MỘT giao dịch: cập nhật run thành ``done``, thêm segment/word, thay toàn bộ cue.

        ``Cue.segment_id`` đầu vào là ``Segment.idx`` của lần chạy này; kho tự đổi sang id trong CSDL.
        Lỗi bất kỳ → không thay đổi gì. Trả về các cue đã lưu (có id).
        """
        ...

    def finish_run(self, run: TranscriptionRun, status: RunStatus) -> None:
        """Kết thúc run không thành công (``cancelled``/``failed``): chỉ cập nhật dòng run."""
        ...

    def list_runs(self) -> list[TranscriptionRun]: ...

    def get_segments(self, run_id: int) -> list[Segment]: ...

    def list_cues(self) -> list[Cue]: ...

    def close(self) -> None: ...
