"""Mô hình bảng phụ đề."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPersistentModelIndex, Qt
from PySide6.QtGui import QBrush, QColor

from app.domain.models import Cue, Severity, ValidationIssue
from app.services.validation import CODE_LABELS
from app.ui.formatting import CLOCK_SAMPLE, format_clock, format_decimal, format_seconds
from app.ui.theme import LIGHT, Theme

COLUMNS = ["STT", "⚠", "Bắt đầu", "Kết thúc", "Thời lượng", "CPS", "Nội dung"]
COL_INDEX, COL_REVIEW, COL_START, COL_END, COL_DURATION, COL_CPS, COL_TEXT = range(len(COLUMNS))
# Chuỗi mẫu rộng nhất của mỗi cột (để đặt độ rộng theo fontMetrics, không bị cắt "00:00:01…").
COLUMN_SAMPLES = {COL_INDEX: "9999", COL_REVIEW: "⚠", COL_START: CLOCK_SAMPLE, COL_END: CLOCK_SAMPLE,
                  COL_DURATION: "99,99 s", COL_CPS: "99,9"}  # fmt: skip

# Màu theo chủ đề (v1.1, app/ui/theme.py); các hằng dưới đây là giá trị của chủ đề Sáng (mặc định, dùng trong test).
# Ô ✖/⚠ có nền + chữ CỐ ĐỊNH ở cả hai chủ đề; dòng "cần xem lại" và chữ CPS đỏ đổi theo chủ đề để đủ tương phản.
REVIEW_BACKGROUND = QColor(LIGHT.review_bg)
REVIEW_FOREGROUND = QColor(LIGHT.review_fg)
CPS_HIGH_FOREGROUND = QColor(LIGHT.danger)
REVIEW_MARK = "⚠"
CRITICAL_MARK = "✖"
CRITICAL_BACKGROUND = QColor(LIGHT.critical_bg)
CRITICAL_FOREGROUND = QColor(LIGHT.critical_fg)
WARNING_BACKGROUND = QColor(LIGHT.warning_bg)
WARNING_FOREGROUND = QColor(LIGHT.warning_fg)
ISSUES_HEADER_TOOLTIP = "Kiểm tra phụ đề: ✖ đỏ = lỗi nghiêm trọng (chặn xuất) · ⚠ vàng = cảnh báo"
REVIEW_TOOLTIP = "AI không chắc chắn ở đoạn này (có từ xác suất < 0,5) — nên nghe lại."

AnyIndex = QModelIndex | QPersistentModelIndex
_RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_CENTER = int(Qt.AlignmentFlag.AlignCenter)


class CueTableModel(QAbstractTableModel):
    def __init__(self) -> None:
        super().__init__()
        self._cues: list[Cue] = []
        self._max_cps = 17.0
        self._issues: dict[int | None, list[ValidationIssue]] = {}
        self._theme = LIGHT

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        if self._cues:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self._cues) - 1, len(COLUMNS) - 1))

    def set_cues(self, cues: Sequence[Cue], max_cps: float | None = None) -> None:
        self.beginResetModel()
        self._cues = sorted(cues, key=lambda c: (c.start_ms, c.id or 0))  # STT theo start_ms
        if max_cps is not None:
            self._max_cps = max_cps
        self.endResetModel()

    def set_issues(self, issues: Mapping[int | None, Sequence[ValidationIssue]]) -> None:
        """Kết quả kiểm tra theo id cue (chỉ vẽ lại cột ⚠, không đặt lại mô hình → giữ dòng đang chọn)."""
        self._issues = {k: list(v) for k, v in issues.items()}
        if self._cues:
            self.dataChanged.emit(self.index(0, COL_REVIEW), self.index(len(self._cues) - 1, COL_REVIEW))

    def issues_of(self, row: int) -> list[ValidationIssue]:
        return self._issues.get(self._cues[row].id, [])

    def severity_of(self, row: int) -> Severity | None:
        issues = self.issues_of(row)
        if any(i.severity is Severity.CRITICAL for i in issues):
            return Severity.CRITICAL
        if issues or self._cues[row].needs_review:
            return Severity.WARNING
        return None

    @property
    def max_cps(self) -> float:
        return self._max_cps

    def cue_at(self, row: int) -> Cue:
        return self._cues[row]

    def cues(self) -> list[Cue]:
        return list(self._cues)

    def row_of_id(self, cue_id: int | None) -> int | None:
        if cue_id is None:
            return None
        return next((i for i, c in enumerate(self._cues) if c.id == cue_id), None)

    def rowCount(self, parent: AnyIndex = QModelIndex()) -> int:  # noqa: N802 (tên của Qt)
        return 0 if parent.isValid() else len(self._cues)

    def columnCount(self, parent: AnyIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(COLUMNS)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole) -> object:  # noqa: N802
        if orientation != Qt.Orientation.Horizontal:
            return None
        if role == Qt.ItemDataRole.DisplayRole:
            return COLUMNS[section]
        if role == Qt.ItemDataRole.ToolTipRole and section == COL_REVIEW:
            return ISSUES_HEADER_TOOLTIP
        if role == Qt.ItemDataRole.ToolTipRole and section == COL_CPS:
            return f"Ký tự mỗi giây — đỏ khi > {format_decimal(self._max_cps)}"
        return None

    def data(self, index: AnyIndex, role: int = Qt.ItemDataRole.DisplayRole) -> object:
        if not index.isValid() or not 0 <= index.row() < len(self._cues):
            return None
        cue, col = self._cues[index.row()], index.column()
        cps_high = cue.cps > self._max_cps
        if col == COL_REVIEW and role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.BackgroundRole,
                                          Qt.ItemDataRole.ForegroundRole, Qt.ItemDataRole.ToolTipRole):  # fmt: skip
            return self._issue_cell(index.row(), role)
        if role == Qt.ItemDataRole.DisplayRole:
            return {
                COL_INDEX: str(index.row() + 1),
                COL_REVIEW: REVIEW_MARK if cue.needs_review else "",
                COL_START: format_clock(cue.start_ms),
                COL_END: format_clock(cue.end_ms),
                COL_DURATION: format_seconds(cue.duration_ms),
                COL_CPS: format_decimal(cue.cps, 1),
                COL_TEXT: cue.text,
            }[col]
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return {COL_TEXT: _LEFT, COL_REVIEW: _CENTER}.get(col, _RIGHT)
        t = self._theme
        if role == Qt.ItemDataRole.BackgroundRole and cue.needs_review:
            return QBrush(QColor(t.review_bg))
        if role == Qt.ItemDataRole.ForegroundRole:
            if col == COL_CPS and cps_high:
                return QBrush(QColor(t.danger))
            if cue.needs_review:
                return QBrush(QColor(t.review_fg))
            return None
        if role == Qt.ItemDataRole.ToolTipRole:
            if col == COL_CPS and cps_high:
                return f"Đọc quá nhanh: {format_decimal(cue.cps)} ký tự/giây (giới hạn {format_decimal(self._max_cps)})"
            if cue.needs_review:
                return REVIEW_TOOLTIP
        return None

    def _issue_cell(self, row: int, role: int) -> object:
        severity = self.severity_of(row)
        if severity is None:
            return "" if role == Qt.ItemDataRole.DisplayRole else None
        critical = severity is Severity.CRITICAL
        if role == Qt.ItemDataRole.DisplayRole:
            return CRITICAL_MARK if critical else REVIEW_MARK
        if role == Qt.ItemDataRole.BackgroundRole:
            return QBrush(QColor(self._theme.critical_bg if critical else self._theme.warning_bg))
        if role == Qt.ItemDataRole.ForegroundRole:
            return QBrush(QColor(self._theme.critical_fg if critical else self._theme.warning_fg))
        issues = self.issues_of(row)
        if not issues:
            return REVIEW_TOOLTIP
        return "\n".join(f"• {CODE_LABELS.get(i.code, i.code)}: {i.message}" for i in issues)

    def flags(self, index: AnyIndex) -> Qt.ItemFlag:
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable if index.isValid() else Qt.ItemFlag.NoItemFlags
