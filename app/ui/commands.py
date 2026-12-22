"""Các lệnh hoàn tác được (QUndoCommand) — Vòng 2, C3.

Lệnh chỉ giữ ``CueChange`` (ảnh chụp trước/sau) và gọi hàm áp dụng của ``EditController`` (→ ``EditingService.apply``,
một giao dịch SQLite). Lần làm ĐẦU TIÊN đã được thực hiện trước khi ``push`` (để lỗi CSDL không để lại lệnh hỏng trong
lịch sử), nên ``redo()`` bỏ qua lần gọi đầu mà ``QUndoStack.push`` tự gọi.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtGui import QUndoCommand

from app.services.editing_service import Action, CueChange

Applier = Callable[[CueChange, Action], CueChange]

NUDGE_MERGE_ID = 1001  # các lần chỉnh ±100 ms liên tiếp trên cùng một dòng gộp thành một bước hoàn tác


class CueCommand(QUndoCommand):
    def __init__(self, applier: Applier, applied: CueChange) -> None:
        super().__init__(applied.label)
        self._apply = applier
        self.change = applied
        self._skip_first_redo = True

    def redo(self) -> None:
        if self._skip_first_redo:
            self._skip_first_redo = False
            return
        self.change = self._apply(self.change, Action.REDO)

    def undo(self) -> None:
        self._apply(self.change, Action.UNDO)


class EditTextCommand(CueCommand):
    pass


class ChangeTimingCommand(CueCommand):
    def __init__(self, applier: Applier, applied: CueChange, mergeable: bool = False) -> None:
        super().__init__(applier, applied)
        self._mergeable = mergeable

    def id(self) -> int:
        return NUDGE_MERGE_ID if self._mergeable else -1

    def mergeWith(self, other: QUndoCommand) -> bool:  # noqa: N802 (tên của Qt)
        if not isinstance(other, ChangeTimingCommand) or not (self._mergeable and other._mergeable):
            return False
        mine, theirs = self.change.after, other.change.after
        if len(mine) != 1 or len(theirs) != 1 or mine[0].id != theirs[0].id:
            return False
        self.change = CueChange(self.change.label, self.change.before, other.change.after)
        return True


class SplitCueCommand(CueCommand):
    pass


class MergeCuesCommand(CueCommand):
    pass


class InsertCueCommand(CueCommand):
    pass


class DeleteCueCommand(CueCommand):
    pass


class ShiftTimingCommand(CueCommand):
    pass


class MarkReviewedCommand(CueCommand):
    pass


class ExtendTimingCommand(CueCommand):
    """"Nới thời gian" (Vòng 3, B2)."""


class FixOverlapsCommand(CueCommand):
    """"Sửa chồng lấn" (Vòng 3, B2)."""


class ReplaceAllCommand(CueCommand):
    """"Thay tất cả" (v1.1, A3): mọi dòng bị thay trong MỘT bước hoàn tác."""


class ImportCuesCommand(CueCommand):
    """"Nhập phụ đề" SRT/VTT (v1.1, A4): thay toàn bộ cue trong MỘT bước hoàn tác."""
