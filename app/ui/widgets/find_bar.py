"""Thanh Tìm và thay thế (v1.1, A3 — FR-18): Ctrl+F tìm, Ctrl+H thay; nằm trên bảng phụ đề (vùng ② của Hình 4.14).

Chỉ hiển thị và phát yêu cầu; MainWindow tìm (``app/domain/search.py``) và thay qua ``EditController`` (hoàn tác được).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QCheckBox, QGridLayout, QLabel, QLineEdit, QPushButton, QToolButton, QWidget

from app.domain.search import SearchOptions
from app.ui.theme import set_role


class FindReplaceBar(QWidget):
    searchChanged = Signal()  # noqa: N815 — chuỗi tìm hoặc tùy chọn đổi
    nextRequested = Signal()  # noqa: N815
    previousRequested = Signal()  # noqa: N815
    replaceRequested = Signal()  # noqa: N815
    replaceAllRequested = Signal()  # noqa: N815
    closed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.find_edit = QLineEdit()
        self.find_edit.setPlaceholderText("Tìm trong phụ đề…")
        self.find_edit.setClearButtonEnabled(True)
        self.replace_edit = QLineEdit()
        self.replace_edit.setPlaceholderText("Thay bằng…")
        self.case_box = QCheckBox("Phân biệt hoa thường")
        self.word_box = QCheckBox("Khớp nguyên từ")
        self.prev_btn = QPushButton("Trước")
        self.prev_btn.setToolTip("Kết quả trước (Shift+Enter)")
        self.next_btn = QPushButton("Sau")
        self.next_btn.setToolTip("Kết quả sau (Enter)")
        self.replace_btn = QPushButton("Thay")
        self.replace_btn.setToolTip("Thay chỗ đang chọn rồi tới chỗ sau")
        self.replace_all_btn = QPushButton("Thay tất cả")
        self.replace_all_btn.setToolTip("Thay mọi chỗ khớp — một bước hoàn tác (Ctrl+Z)")
        self.count_label = QLabel()
        set_role(self.count_label, "muted")
        self.close_btn = QToolButton()
        self.close_btn.setText("✕")
        self.close_btn.setToolTip("Đóng (Esc)")

        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 6)
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(4)
        grid.addWidget(self.find_edit, 0, 0)
        grid.addWidget(self.prev_btn, 0, 1)
        grid.addWidget(self.next_btn, 0, 2)
        grid.addWidget(self.count_label, 0, 3)
        grid.addWidget(self.close_btn, 0, 4)
        grid.addWidget(self.replace_edit, 1, 0)
        grid.addWidget(self.replace_btn, 1, 1)
        grid.addWidget(self.replace_all_btn, 1, 2)
        grid.addWidget(self.case_box, 2, 0)
        grid.addWidget(self.word_box, 2, 1, 1, 3)
        grid.setColumnStretch(0, 1)

        self.find_edit.textChanged.connect(self.searchChanged)
        self.case_box.toggled.connect(self.searchChanged)
        self.word_box.toggled.connect(self.searchChanged)
        self.find_edit.returnPressed.connect(self.nextRequested)
        self.replace_edit.returnPressed.connect(self.replaceRequested)
        self.next_btn.clicked.connect(self.nextRequested)
        self.prev_btn.clicked.connect(self.previousRequested)
        self.replace_btn.clicked.connect(self.replaceRequested)
        self.replace_all_btn.clicked.connect(self.replaceAllRequested)
        self.close_btn.clicked.connect(self.close_bar)
        ctx = Qt.ShortcutContext.WidgetWithChildrenShortcut
        QShortcut(QKeySequence("Escape"), self, activated=self.close_bar, context=ctx)
        QShortcut(QKeySequence("Shift+Return"), self, activated=self.previousRequested.emit, context=ctx)
        self.hide()

    @property
    def query(self) -> str:
        return self.find_edit.text()

    @property
    def replacement(self) -> str:
        return self.replace_edit.text()

    @property
    def options(self) -> SearchOptions:
        return SearchOptions(case_sensitive=self.case_box.isChecked(), whole_word=self.word_box.isChecked())

    @property
    def replace_mode(self) -> bool:
        return not self.replace_edit.isHidden()

    def open(self, replace: bool, initial: str = "") -> None:
        for w in (self.replace_edit, self.replace_btn, self.replace_all_btn):
            w.setVisible(replace)
        self.show()
        if initial and not self.find_edit.text():
            self.find_edit.setText(initial)
        self.find_edit.setFocus()
        self.find_edit.selectAll()

    def close_bar(self) -> None:
        self.hide()
        self.closed.emit()

    def set_count(self, current: int | None, total: int) -> None:
        if not self.query:
            text, role = "", "muted"
        elif total == 0:
            text, role = "Không tìm thấy", "danger"
        else:
            text, role = (f"{current + 1}/{total}" if current is not None else f"{total} kết quả"), "muted"
        self.count_label.setText(text)
        set_role(self.count_label, role)
        for w in (self.prev_btn, self.next_btn, self.replace_btn, self.replace_all_btn):
            w.setEnabled(total > 0)

    def set_replace_enabled(self, enabled: bool) -> None:
        """Đang nhận dạng: chỉ tìm, không thay."""
        self.replace_btn.setEnabled(enabled and self.replace_btn.isEnabled())
        self.replace_all_btn.setEnabled(enabled and self.replace_all_btn.isEnabled())
