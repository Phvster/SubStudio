"""Điều phối biên tập ở lớp giao diện: QUndoStack + gọi EditingService (Vòng 2, C3).

Mỗi thao tác: lập ``CueChange`` → áp dụng NGAY (một giao dịch) → nếu thành công mới đẩy lệnh vào ``QUndoStack``.
Sau mỗi lần làm/hoàn tác/làm lại phát ``cuesChanged(focus_cue_id)`` để cửa sổ nạp lại bảng và chọn đúng dòng.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QUndoStack

from app.domain.errors import AppError
from app.domain.models import Cue, SegmentationRules
from app.domain.search import SearchOptions
from app.services.editing_service import Action, CueChange, EditingService
from app.services.project_service import ProjectContext
from app.ui.commands import (
    ChangeTimingCommand,
    CueCommand,
    DeleteCueCommand,
    EditTextCommand,
    ExtendTimingCommand,
    FixOverlapsCommand,
    ImportCuesCommand,
    InsertCueCommand,
    MarkReviewedCommand,
    MergeCuesCommand,
    ReplaceAllCommand,
    ShiftTimingCommand,
    SplitCueCommand,
)

logger = logging.getLogger(__name__)

ErrorHandler = Callable[[str, str], None]


class EditController(QObject):
    cuesChanged = Signal(object)  # noqa: N815 — id cue cần chọn sau thay đổi, hoặc None

    def __init__(
        self,
        service: Callable[[], EditingService],
        context: Callable[[], ProjectContext | None],
        on_error: ErrorHandler,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._context = context
        self._on_error = on_error
        self.stack = QUndoStack(self)
        self.stack.setUndoLimit(500)

    def clear(self) -> None:
        """Mở dự án khác / nhận dạng lại: lịch sử hoàn tác không còn ý nghĩa (quyết định 7 Vòng 2)."""
        self.stack.clear()

    # ------------------------------------------------------------ thao tác

    def edit_text(self, cue: Cue, text: str, label: str = "Sửa nội dung") -> bool:
        return self._run(lambda svc, ctx: svc.plan_edit_text(cue, text, label), EditTextCommand)

    def import_cues(self, current: Sequence[Cue], imported: Sequence[Cue], source_name: str) -> bool:
        return self._run(lambda svc, ctx: svc.plan_import(current, imported, source_name), ImportCuesCommand)

    def replace_all(self, cues: Sequence[Cue], query: str, replacement: str, options: SearchOptions) -> int:
        """Trả về số chỗ đã thay (0 = không thay gì, không tạo bước hoàn tác)."""
        count: list[int] = []

        def plan(svc: EditingService, _ctx: ProjectContext) -> CueChange | None:
            change, n = svc.plan_replace_all(cues, query, replacement, options)
            count.append(n if change is not None else 0)
            return change

        return count[0] if self._run(plan, ReplaceAllCommand) and count else 0

    def set_timing(self, cue: Cue, start_ms: int, end_ms: int, nudge: bool = False) -> bool:
        label = "Chỉnh thời gian ±" if nudge else "Sửa thời gian"
        return self._run(
            lambda svc, ctx: svc.plan_timing(cue, start_ms, end_ms, label),
            lambda applier, change: ChangeTimingCommand(applier, change, mergeable=nudge),
        )

    def split(self, cue: Cue, char_pos: int) -> bool:
        return self._run(lambda svc, ctx: svc.plan_split(ctx, cue, char_pos), SplitCueCommand)

    def merge(self, first: Cue, second: Cue) -> bool:
        return self._run(lambda svc, ctx: svc.plan_merge(ctx, first, second), MergeCuesCommand)

    def insert_at(self, cues: Sequence[Cue], at_ms: int, media_end_ms: int | None) -> bool:
        return self._run(lambda svc, ctx: svc.plan_insert(cues, at_ms, media_end_ms), InsertCueCommand)

    def delete(self, cue: Cue) -> bool:
        return self._run(lambda svc, ctx: svc.plan_delete(cue), DeleteCueCommand)

    def shift(self, cues: Sequence[Cue], delta_ms: int) -> bool:
        return self._run(lambda svc, ctx: svc.plan_shift(cues, delta_ms), ShiftTimingCommand)

    def mark_reviewed(self, cue: Cue) -> bool:
        return self._run(lambda svc, ctx: svc.plan_mark_reviewed(cue), MarkReviewedCommand)

    def extend_for_cps(self, cues: Sequence[Cue], rules: SegmentationRules, target_ids: set[int] | None,
                       media_end_ms: int | None) -> bool:  # fmt: skip
        return self._run(lambda svc, ctx: svc.plan_extend_for_cps(cues, rules, target_ids, media_end_ms),
                         ExtendTimingCommand)  # fmt: skip

    def fix_overlaps(self, cues: Sequence[Cue], rules: SegmentationRules) -> bool:
        return self._run(lambda svc, ctx: svc.plan_fix_overlaps(cues, rules), FixOverlapsCommand)

    # ------------------------------------------------------------ nội bộ

    def _run(
        self,
        plan: Callable[[EditingService, ProjectContext], CueChange | None],
        make_command: Callable[[Callable[[CueChange, Action], CueChange], CueChange], CueCommand],
    ) -> bool:
        ctx = self._context()
        if ctx is None:
            return False
        svc = self._service()
        try:
            change = plan(svc, ctx)
            if change is None:
                return False
            applied = svc.apply(ctx, change, Action.DO)
        except AppError as exc:
            self._on_error(exc.user_message, exc.detail or "")
            return False
        self.stack.push(make_command(self._apply, applied))  # redo() đầu tiên bị bỏ qua (đã áp dụng ở trên)
        self.cuesChanged.emit(self._focus(applied, Action.DO))
        return True

    def _apply(self, change: CueChange, action: Action) -> CueChange:
        """Hàm áp dụng cho lệnh khi hoàn tác/làm lại."""
        ctx = self._context()
        if ctx is None:
            return change
        try:
            result = self._service().apply(ctx, change, action)
        except AppError as exc:
            # Giao dịch đã ROLLBACK: CSDL vẫn ở trạng thái trước lần này, nhưng chỉ số của QUndoStack đã dịch đi →
            # xóa lịch sử (sau khi Qt xong lượt hiện tại) cho khỏi lệch, rồi nạp lại bảng từ CSDL.
            logger.error("Hoàn tác/làm lại thất bại: %s", exc.detail)
            self._on_error(exc.user_message, exc.detail or "")
            QTimer.singleShot(0, self.stack.clear)
            self.cuesChanged.emit(None)
            return change
        self.cuesChanged.emit(self._focus(result, action))
        return result

    @staticmethod
    def _focus(change: CueChange, action: Action) -> int | None:
        cue = change.focus_before if action is Action.UNDO else change.focus_after
        return cue.id if cue is not None else None
