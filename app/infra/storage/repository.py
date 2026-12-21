"""Giao diện kho lưu trữ dự án (lớp dịch vụ chỉ phụ thuộc vào Protocol này)."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from app.domain.models import Cue, MediaFile, Project, RunStatus, Segment, TranscriptionRun, Word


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

    def relink_media(self, path: Path, file_size: int, mtime: int, now_ms: int) -> None:
        """Liên kết lại video đã di chuyển/đổi tên (Vòng 3, C1): đổi path/file_size/mtime + updated_at, MỘT giao dịch."""
        ...

    def get_vocabulary(self) -> list[str]:
        """Từ điển dự án theo thứ tự người dùng nhập."""
        ...

    def set_vocabulary(self, terms: Sequence[str]) -> None:
        """Thay toàn bộ từ điển trong một giao dịch (``terms`` đã chuẩn hóa)."""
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

    def apply_cue_changes(
        self, delete_ids: Sequence[int], upserts: Sequence[Cue], log: tuple[int, str, str] | None = None
    ) -> list[Cue]:
        """Một giao dịch: xóa ``delete_ids``, ghi ``upserts`` (giữ id nếu có), ghi ``edit_log``. Trả về cue đã có id."""
        ...

    def get_cue_words(self, cue: Cue) -> list[tuple[int, Word]]:
        """Từ AI ``(segment_id, Word)`` của lần chạy sinh ra cue, nằm trong khoảng thời gian của cue."""
        ...

    def list_edit_log(self) -> list[tuple[int, str, str, int]]: ...

    def close(self) -> None: ...
