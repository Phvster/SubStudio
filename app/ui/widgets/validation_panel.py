"""Bảng "Kiểm tra phụ đề" (Vòng 3, B2): danh sách lỗi, bấm để tới dòng, nút sửa nhanh."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.domain.models import Severity, ValidationIssue
from app.services.validation import CODE_LABELS, summarize
from app.ui.models.cue_table_model import (
    CRITICAL_BACKGROUND,
    CRITICAL_FOREGROUND,
    CRITICAL_MARK,
    REVIEW_MARK,
    WARNING_BACKGROUND,
    WARNING_FOREGROUND,
)

COLUMNS = ["Dòng", "Mức", "Lỗi", "Mô tả"]


def summary_text(issues: Sequence[ValidationIssue]) -> str:
    s = summarize(issues)
    if s.total == 0:
        return "✔ Không có lỗi."
    return f"{s.critical} lỗi nghiêm trọng (chặn xuất) · {s.warning} cảnh báo"


class ValidationPanel(QWidget):
    issueActivated = Signal(object)  # noqa: N815 — id cue
    extendSelectedRequested = Signal()  # noqa: N815
    extendAllRequested = Signal()  # noqa: N815
    fixOverlapsRequested = Signal()  # noqa: N815

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.summary = QLabel()
        self.extend_selected_btn = QPushButton("Nới thời gian (dòng chọn)")
        self.extend_selected_btn.setToolTip("Kéo dài dòng đang chọn vào khoảng trống phía sau cho tới khi đọc kịp (≤ CPS tối đa).")
        self.extend_all_btn = QPushButton("Nới thời gian (mọi dòng đọc nhanh)")
        self.extend_all_btn.setToolTip("Như trên, cho mọi dòng có cảnh báo CPS. Giữ khoảng cách tối thiểu, hoàn tác được.")
        self.fix_overlaps_btn = QPushButton("Sửa chồng lấn")
        self.fix_overlaps_btn.setToolTip("Đưa kết thúc của dòng trước về trước lúc dòng sau bắt đầu (trừ khoảng cách tối thiểu).")
        self.extend_selected_btn.clicked.connect(self.extendSelectedRequested)
        self.extend_all_btn.clicked.connect(self.extendAllRequested)
        self.fix_overlaps_btn.clicked.connect(self.fixOverlapsRequested)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.setMinimumHeight(36)  # mở bảng kiểm tra không được đẩy cửa sổ cao quá màn hình
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        for col in range(3):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.cellClicked.connect(self._on_clicked)
        self.table.cellActivated.connect(self._on_clicked)

        buttons = QHBoxLayout()
        for b in (self.extend_selected_btn, self.extend_all_btn, self.fix_overlaps_btn):
            buttons.addWidget(b)
        buttons.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.summary)
        layout.addLayout(buttons)
        layout.addWidget(self.table, 1)
        self._ids: list[int | None] = []
        self.set_issues([], lambda _id: None)

    def set_issues(self, issues: Sequence[ValidationIssue], row_of_id: Callable[[int | None], int | None]) -> None:
        self.summary.setText(summary_text(issues))
        codes = {i.code for i in issues}
        self.extend_all_btn.setEnabled("CPS_TOO_HIGH" in codes)
        self.fix_overlaps_btn.setEnabled("OVERLAP" in codes)
        self._ids = [i.cue_id for i in issues]
        self.table.setRowCount(len(issues))
        for r, issue in enumerate(issues):
            row = row_of_id(issue.cue_id)
            critical = issue.severity is Severity.CRITICAL
            cells = [
                str(row + 1) if row is not None else "—",
                CRITICAL_MARK if critical else REVIEW_MARK,
                CODE_LABELS.get(issue.code, issue.code),
                issue.message,
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if c == 1:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    item.setBackground(QBrush(CRITICAL_BACKGROUND if critical else WARNING_BACKGROUND))
                    item.setForeground(QBrush(CRITICAL_FOREGROUND if critical else WARNING_FOREGROUND))
                    item.setToolTip("Nghiêm trọng — chặn xuất" if critical else "Cảnh báo")
                if c == 2:
                    item.setToolTip(issue.code)
                self.table.setItem(r, c, item)

    def _on_clicked(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._ids):
            self.issueActivated.emit(self._ids[row])
