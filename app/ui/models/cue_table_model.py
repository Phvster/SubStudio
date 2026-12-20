"""Mô hình bảng phụ đề (chỉ xem ở Vòng 1)."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPersistentModelIndex, Qt
from PySide6.QtGui import QBrush, QColor

from app.domain.models import Cue
from app.ui.formatting import format_clock, format_decimal, format_seconds

COLUMNS = ["STT", "Bắt đầu", "Kết thúc", "Thời lượng", "CPS", "Nội dung"]
COL_INDEX, COL_START, COL_END, COL_DURATION, COL_CPS, COL_TEXT = range(len(COLUMNS))

REVIEW_BACKGROUND = QColor(255, 243, 205)  # vàng nhạt
REVIEW_TOOLTIP = "AI không chắc chắn ở đoạn này (có từ xác suất < 0,5) — nên nghe lại."

AnyIndex = QModelIndex | QPersistentModelIndex


class CueTableModel(QAbstractTableModel):
    def __init__(self) -> None:
        super().__init__()
        self._cues: list[Cue] = []

    def set_cues(self, cues: Sequence[Cue]) -> None:
        self.beginResetModel()
        self._cues = sorted(cues, key=lambda c: (c.start_ms, c.id or 0))  # STT theo start_ms (quyết định 8)
        self.endResetModel()

    def cue_at(self, row: int) -> Cue:
        return self._cues[row]

    def rowCount(self, parent: AnyIndex = QModelIndex()) -> int:  # noqa: N802 (tên của Qt)
        return 0 if parent.isValid() else len(self._cues)

    def columnCount(self, parent: AnyIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(COLUMNS)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole) -> object:  # noqa: N802
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return COLUMNS[section]
        return None

    def data(self, index: AnyIndex, role: int = Qt.ItemDataRole.DisplayRole) -> object:
        if not index.isValid() or not 0 <= index.row() < len(self._cues):
            return None
        cue, col = self._cues[index.row()], index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            return {
                COL_INDEX: str(index.row() + 1),
                COL_START: format_clock(cue.start_ms),
                COL_END: format_clock(cue.end_ms),
                COL_DURATION: format_seconds(cue.duration_ms),
                COL_CPS: format_decimal(cue.cps),
                COL_TEXT: cue.text,
            }[col]
        if role == Qt.ItemDataRole.TextAlignmentRole:
            if col == COL_TEXT:
                return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        if role == Qt.ItemDataRole.BackgroundRole and cue.needs_review:
            return QBrush(REVIEW_BACKGROUND)
        if role == Qt.ItemDataRole.ToolTipRole and cue.needs_review:
            return REVIEW_TOOLTIP
        return None

    def flags(self, index: AnyIndex) -> Qt.ItemFlag:
        # Chỉ xem: chọn được, không sửa được (sửa ở Vòng 2).
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable if index.isValid() else Qt.ItemFlag.NoItemFlags
