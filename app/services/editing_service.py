"""Dịch vụ biên tập phụ đề (Vòng 2, C3).

Mỗi thao tác được mô tả bằng một ``CueChange`` = ảnh chụp các cue TRƯỚC và SAU. Làm (do/redo) = xóa các cue chỉ có ở
"trước", ghi các cue "sau"; hoàn tác = điều ngược lại. Mỗi lần áp dụng là MỘT giao dịch SQLite (kèm một dòng
``edit_log``) → đóng ứng dụng bất kỳ lúc nào cũng không mất hay hỏng dữ liệu. Segment/word của AI không bao giờ bị chạm.

Lớp này không biết Qt: các ``QUndoCommand`` ở lớp giao diện chỉ giữ ``CueChange`` và gọi ``apply``.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import TypeVar

from app.domain import editing, search
from app.domain.editing import EditError
from app.domain.errors import AppError
from app.domain.models import Cue, CueSource, SegmentationRules
from app.services.common import Clock, epoch_ms
from app.services.project_service import ProjectContext
from app.services.segmentation import ICompoundDetector, wrap_lines

logger = logging.getLogger(__name__)

T = TypeVar("T")


class Action(StrEnum):
    DO = "do"
    UNDO = "undo"
    REDO = "redo"


@dataclass(frozen=True)
class CueChange:
    label: str
    before: tuple[Cue, ...]
    after: tuple[Cue, ...]
    focus_index: int = 0  # cue nào trong ``after`` được chọn sau khi làm (vd. nửa sau khi tách)

    @property
    def focus_after(self) -> Cue | None:
        return self.after[self.focus_index] if self.after else None

    @property
    def focus_before(self) -> Cue | None:
        return self.before[0] if self.before else None


def _rewrap(text: str, rules: SegmentationRules, compounds: ICompoundDetector | None = None) -> str:
    return "\n".join(wrap_lines(text.split(), rules.max_chars_per_line, rules.max_lines, compounds))


class EditingService:
    def __init__(self, clock: Clock = epoch_ms, compounds: ICompoundDetector | None = None) -> None:
        self._clock = clock
        self._compounds = compounds  # tách/gộp ngắt dòng lại: tránh cắt đôi từ ghép (Vòng 3, Phần D)

    # ------------------------------------------------------------ áp dụng

    def apply(self, ctx: ProjectContext, change: CueChange, action: Action) -> CueChange:
        """Làm (``DO``/``REDO``) hoặc hoàn tác (``UNDO``) trong một giao dịch. Trả về ``change`` với các cue "sau" đã
        có id (lần làm đầu tiên cấp id cho cue mới; các lần làm lại dùng lại đúng id đó)."""
        if action is Action.UNDO:
            removed, written = change.after, change.before
        else:
            removed, written = change.before, change.after
        keep = {c.id for c in written if c.id is not None}
        delete_ids = [c.id for c in removed if c.id is not None and c.id not in keep]
        try:
            saved = ctx.repo.apply_cue_changes(delete_ids, written, (self._clock(), action.value, change.label))
        except Exception as exc:
            logger.exception("Lưu thao tác biên tập thất bại (%s, %s)", change.label, action)
            raise AppError("Không lưu được thay đổi vào dự án. Thay đổi chưa được áp dụng.", detail=repr(exc)) from exc
        if action is Action.UNDO:
            return change
        return replace(change, after=tuple(saved))

    # ------------------------------------------------------------ lập thay đổi (chưa lưu)

    def plan_edit_text(self, cue: Cue, text: str, label: str = "Sửa nội dung") -> CueChange | None:
        edited = editing.edit_text(cue, text, self._clock())
        if edited.text == cue.text:
            return None  # chữ không đổi → không tính là sửa, không tạo bước hoàn tác rỗng
        return CueChange(label, (cue,), (edited,))

    def plan_replace_all(
        self, cues: Sequence[Cue], query: str, replacement: str, options: search.SearchOptions
    ) -> tuple[CueChange | None, int]:
        """"Thay tất cả" (v1.1, A3) = MỘT thay đổi (một bước hoàn tác). Trả về (thay đổi, số chỗ đã thay).

        Như sửa tay: dòng bị thay chuyển ``source=manual``, tắt cờ ⚠ (quyết định 3, 4 Vòng 2)."""
        now = self._clock()
        before: list[Cue] = []
        after: list[Cue] = []
        total = 0
        for cue in cues:
            new_text, n = search.replace_all_in_text(cue.text, query, replacement, options)
            if n == 0:
                continue
            edited = editing.edit_text(cue, new_text, now)
            total += n
            if edited.text != cue.text:
                before.append(cue)
                after.append(edited)
        if not after:
            return None, total
        return CueChange(f"Thay tất cả ({total} chỗ)", tuple(before), tuple(after)), total

    def plan_timing(self, cue: Cue, start_ms: int, end_ms: int, label: str = "Sửa thời gian") -> CueChange | None:
        if (start_ms, end_ms) == (cue.start_ms, cue.end_ms):
            return None
        moved = self._checked(lambda: editing.change_timing(cue, start_ms, end_ms, self._clock()))
        return CueChange(label, (cue,), (moved,))

    def plan_mark_reviewed(self, cue: Cue) -> CueChange | None:
        if not cue.needs_review:
            return None
        return CueChange("Đánh dấu đã xem", (cue,), (editing.mark_reviewed(cue),))

    def plan_split(self, ctx: ProjectContext, cue: Cue, char_pos: int) -> CueChange:
        rules = ctx.project.rules
        # Chữ chưa bị người dùng sửa (source=ai) → đối chiếu được với từ AI để lấy mốc chia chính xác.
        words = ctx.repo.get_cue_words(cue) if cue.source is CueSource.AI else []
        a, b = self._checked(lambda: editing.split_cue(cue, char_pos, self._clock(), words, rules.min_gap_ms))
        a, b = replace(a, text=_rewrap(a.text, rules, self._compounds)), replace(b, text=_rewrap(b.text, rules, self._compounds))
        return CueChange("Tách dòng", (cue,), (a, b), focus_index=1)

    def plan_merge(self, ctx: ProjectContext, first: Cue, second: Cue) -> CueChange:
        if second.start_ms < first.start_ms:
            first, second = second, first
        text = _rewrap(f"{editing.flatten(first.text)} {editing.flatten(second.text)}", ctx.project.rules, self._compounds)
        merged = editing.merge_cues(first, second, self._clock(), text=text)
        return CueChange("Gộp dòng", (first, second), (merged,))

    def plan_insert(self, cues: Sequence[Cue], at_ms: int, media_end_ms: int | None = None) -> CueChange:
        if any(c.start_ms <= at_ms < c.end_ms for c in cues):
            raise AppError("Vị trí phát đang nằm trong một dòng có sẵn. Hãy tua tới khoảng trống giữa hai dòng.",
                           detail=f"at_ms={at_ms}")  # fmt: skip
        next_start = min((c.start_ms for c in cues if c.start_ms > at_ms), default=None)
        cue = self._checked(lambda: editing.new_cue_at(at_ms, self._clock(), next_start, media_end_ms))
        return CueChange("Thêm dòng", (), (cue,))

    def plan_import(self, current: Sequence[Cue], imported: Sequence[Cue], source_name: str) -> CueChange:
        """Nhập phụ đề (v1.1, A4): thay TOÀN BỘ cue hiện có bằng cue nhập (``source=imported``) — một bước hoàn tác.
        Segment/word của AI vẫn giữ (quy ước 3)."""
        return CueChange(f"Nhập {len(imported)} dòng từ {source_name}", tuple(current), tuple(imported))

    def plan_delete(self, cue: Cue) -> CueChange:
        return CueChange("Xóa dòng", (cue,), ())

    def plan_shift(self, cues: Sequence[Cue], delta_ms: int) -> CueChange | None:
        if not cues or delta_ms == 0:
            return None
        shifted = self._checked(lambda: editing.shift_cues(cues, delta_ms, self._clock()))
        sign = "+" if delta_ms > 0 else "−"
        return CueChange(f"Dịch {len(cues)} dòng {sign}{abs(delta_ms)} ms", tuple(cues), tuple(shifted))

    def plan_extend_for_cps(
        self,
        cues: Sequence[Cue],
        rules: SegmentationRules,
        target_ids: set[int] | None = None,
        media_end_ms: int | None = None,
    ) -> CueChange | None:
        """"Nới thời gian" (Vòng 3, B2). ``target_ids=None`` → mọi dòng CPS_TOO_HIGH. None nếu không dòng nào nới được."""
        changed = editing.extend_for_cps(cues, target_ids, rules, self._clock(), media_end_ms)
        if not changed:
            return None
        by_id = {c.id: c for c in cues}
        return CueChange(f"Nới thời gian {len(changed)} dòng", tuple(by_id[c.id] for c in changed), tuple(changed))

    def plan_fix_overlaps(self, cues: Sequence[Cue], rules: SegmentationRules) -> CueChange | None:
        """"Sửa chồng lấn" (Vòng 3, B2). None nếu không có chồng lấn sửa được."""
        changed = editing.fix_overlaps(cues, rules, self._clock())
        if not changed:
            return None
        by_id = {c.id: c for c in cues}
        return CueChange(f"Sửa chồng lấn {len(changed)} dòng", tuple(by_id[c.id] for c in changed), tuple(changed))

    # ------------------------------------------------------------ nội bộ

    @staticmethod
    def _checked(make: Callable[[], T]) -> T:
        """Đổi ``EditError`` (thông báo tiếng Việt) thành ``AppError`` để giao diện hiện như mọi lỗi khác."""
        try:
            return make()
        except EditError as exc:
            raise AppError(str(exc), detail=f"EditError: {exc}") from exc


# ------------------------------------------------------------ thống kê thời gian sửa (số liệu mục 5.5.2)


@dataclass(frozen=True)
class EditStats:
    actions: int  # số lần "do" (không tính hoàn tác/làm lại)
    undos: int
    redos: int
    first_ms: int | None
    last_ms: int | None
    active_ms: int  # tổng thời gian làm việc, bỏ các quãng nghỉ > idle_gap_ms
    by_command: dict[str, int]

    @property
    def span_ms(self) -> int:
        return (self.last_ms - self.first_ms) if self.first_ms is not None and self.last_ms is not None else 0


def summarize_edit_log(entries: Sequence[tuple[int, str, str, int]], idle_gap_ms: int = 120_000) -> EditStats:
    """Tóm tắt ``edit_log`` ``(at_ms, action, command, cue_count)``. Khoảng giữa hai thao tác liên tiếp lớn hơn
    ``idle_gap_ms`` (mặc định 2 phút) coi là nghỉ, không tính vào thời gian làm việc."""
    times = sorted(e[0] for e in entries)
    active = sum(b - a for a, b in zip(times, times[1:]) if b - a <= idle_gap_ms)
    by_command: dict[str, int] = {}
    for _, action, command, _ in entries:
        if action == Action.DO.value:
            key = command.split(" ")[0] if command.startswith("Dịch ") else command
            by_command[key] = by_command.get(key, 0) + 1
    count = {a: sum(1 for e in entries if e[1] == a.value) for a in Action}
    return EditStats(count[Action.DO], count[Action.UNDO], count[Action.REDO], times[0] if times else None,
                     times[-1] if times else None, active, by_command)  # fmt: skip
