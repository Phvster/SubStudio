"""Khung sửa dòng phụ đề (Vòng 2, C4).

Chỉ hiển thị và phát yêu cầu (Signal); MainWindow thực hiện qua ``EditController`` → mọi thay đổi đều hoàn tác được.
- Ô nội dung: đếm ký tự TỪNG dòng, đỏ khi > max_chars_per_line hoặc quá max_lines; CPS tức thời.
- Ô Bắt đầu/Kết thúc (HH:MM:SS,mmm): chặn ngay start >= end (không gửi yêu cầu, báo đỏ).
- Ctrl+Enter lưu nội dung; chuyển dòng khi chưa lưu → MainWindow tự lưu (quyết định 6 Vòng 2).
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QKeyEvent, QKeySequence, QShortcut, QTextCursor
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.domain.editing import normalize_cue_text
from app.domain.models import Cue, SegmentationRules
from app.ui.formatting import format_clock, format_decimal, parse_clock
from app.ui.theme import set_role

NUDGE_MS = 100


def line_report(text: str, rules: SegmentationRules) -> tuple[str, bool]:
    """``("Dòng 1: 38/42 · Dòng 2: 45/42", có_vượt)`` — logic thuần để test."""
    lines = [line for line in normalize_cue_text(text).split("\n")] if text.strip() else []
    parts = [f"Dòng {i}: {len(line)}/{rules.max_chars_per_line}" for i, line in enumerate(lines, 1)]
    over = any(len(line) > rules.max_chars_per_line for line in lines) or len(lines) > rules.max_lines
    if len(lines) > rules.max_lines:
        parts.append(f"quá {rules.max_lines} dòng")
    return (" · ".join(parts) or "Trống"), over


class CueEditorPanel(QWidget):
    textCommitted = Signal(str)  # noqa: N815
    timingRequested = Signal(int, int, bool)  # noqa: N815 — start, end, là_chỉnh_±100ms
    setStartFromPlayhead = Signal()  # noqa: N815
    setEndFromPlayhead = Signal()  # noqa: N815
    splitRequested = Signal(int)  # noqa: N815 — vị trí con trỏ trong nội dung
    mergeRequested = Signal()  # noqa: N815
    insertRequested = Signal()  # noqa: N815
    deleteRequested = Signal()  # noqa: N815
    reviewedRequested = Signal()  # noqa: N815

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cue: Cue | None = None
        self._rules = SegmentationRules()
        self._loading = False
        self._typed = False  # người dùng đã gõ kể từ lần nạp gần nhất (phân biệt với chữ nạp từ CSDL)

        self.text = QPlainTextEdit()
        self.text.setPlaceholderText("Chọn một dòng trong bảng để sửa. Ctrl+Enter để lưu.")
        self.text.setTabChangesFocus(True)
        self.text.setMaximumHeight(96)
        self.text.setProperty("role", "cue")  # chữ phụ đề lớn hơn (QSS)
        self.counts = QLabel()
        self.status = QLabel()
        self.status.setWordWrap(True)

        self.start = QLineEdit()
        self.end = QLineEdit()
        for edit in (self.start, self.end):
            edit.setPlaceholderText("00:00:00,000")
            edit.setMaximumWidth(self.fontMetrics().horizontalAdvance("00:00:00,0000") + 16)
            edit.editingFinished.connect(self._on_timing_typed)

        def button(text: str, tip: str, slot) -> QPushButton:  # type: ignore[no-untyped-def]
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(slot)
            return b

        self.save_btn = button("Lưu", "Lưu nội dung (Ctrl+Enter)", self.commit_text)
        self.start_here_btn = button("[ Đầu = vị trí phát", "Đặt thời điểm bắt đầu = vị trí đang phát ([)",
                                     self.setStartFromPlayhead.emit)  # fmt: skip
        self.end_here_btn = button("Cuối = vị trí phát ]", "Đặt thời điểm kết thúc = vị trí đang phát (])",
                                   self.setEndFromPlayhead.emit)  # fmt: skip
        nudges = [
            button("−100", "Bắt đầu sớm hơn 100 ms", lambda: self._nudge(-NUDGE_MS, 0)),
            button("+100", "Bắt đầu muộn hơn 100 ms", lambda: self._nudge(NUDGE_MS, 0)),
            button("−100", "Kết thúc sớm hơn 100 ms", lambda: self._nudge(0, -NUDGE_MS)),
            button("+100", "Kết thúc muộn hơn 100 ms", lambda: self._nudge(0, NUDGE_MS)),
        ]
        self.split_btn = button("Tách", "Tách dòng tại vị trí con trỏ (Ctrl+T)", self.request_split)
        self.merge_btn = button("Gộp với dòng sau", "Gộp dòng này với dòng sau (Ctrl+M)", self.mergeRequested.emit)
        self.insert_btn = button("Thêm dòng tại vị trí phát", "Thêm dòng trống tại vị trí đang phát",
                                 self.insertRequested.emit)  # fmt: skip
        self.delete_btn = button("Xóa", "Xóa dòng này", self.deleteRequested.emit)
        self.reviewed_btn = button("Đánh dấu đã xem", "Tắt cờ ⚠ mà không cần sửa chữ", self.reviewedRequested.emit)

        timing = QGridLayout()
        timing.addWidget(QLabel("Bắt đầu"), 0, 0)
        timing.addWidget(self.start, 0, 1)
        timing.addWidget(nudges[0], 0, 2)
        timing.addWidget(nudges[1], 0, 3)
        timing.addWidget(self.start_here_btn, 0, 4)
        timing.addWidget(QLabel("Kết thúc"), 1, 0)
        timing.addWidget(self.end, 1, 1)
        timing.addWidget(nudges[2], 1, 2)
        timing.addWidget(nudges[3], 1, 3)
        timing.addWidget(self.end_here_btn, 1, 4)
        timing.setColumnStretch(5, 1)
        self._cue_widgets: list[QWidget] = [self.text, self.start, self.end, self.save_btn, self.start_here_btn,
                                            self.end_here_btn, *nudges, self.split_btn, self.merge_btn,
                                            self.delete_btn, self.reviewed_btn]  # fmt: skip

        actions = QHBoxLayout()
        for b in (self.save_btn, self.split_btn, self.merge_btn, self.insert_btn, self.delete_btn, self.reviewed_btn):
            actions.addWidget(b)
        actions.addStretch(1)

        left = QVBoxLayout()
        left.addWidget(self.text)
        left.addWidget(self.counts)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(12)
        layout.addLayout(left, 3)
        right = QVBoxLayout()
        right.addLayout(timing)
        right.addLayout(actions)
        right.addWidget(self.status)
        right.addStretch(1)
        layout.addLayout(right, 4)

        for keys in ("Ctrl+Return", "Ctrl+Enter"):
            QShortcut(QKeySequence(keys), self, activated=self.commit_text,
                      context=Qt.ShortcutContext.WidgetWithChildrenShortcut)  # fmt: skip
        self.text.textChanged.connect(self._on_text_changed)
        self.text.installEventFilter(self)  # Ctrl+Z / Ctrl+Y khi không gõ dở → hoàn tác của ứng dụng
        self.start.installEventFilter(self)  # ô giờ cũng vậy (lỗi L10)
        self.end.installEventFilter(self)
        self.set_cue(None)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802 (tên của Qt)
        """Ô chữ và ô giờ luôn giành phím hoàn tác/làm lại cho lịch sử gõ của riêng chúng. Không có gì gõ dở thì lịch sử
        đó trống → phím "không có tác dụng" (vd. ngay sau khi tách dòng, L2; ngay sau khi sửa giờ, L10).
        Khi ấy nhường phím cho menu Chỉnh sửa."""
        if event.type() == QEvent.Type.ShortcutOverride and not self._editing(obj):
            assert isinstance(event, QKeyEvent)
            if event.matches(QKeySequence.StandardKey.Undo) or event.matches(QKeySequence.StandardKey.Redo):
                event.ignore()
                return True
        return super().eventFilter(obj, event)

    def _editing(self, obj: QObject) -> bool:
        """Ô đang có nội dung gõ dở (chưa lưu) thì giữ phím hoàn tác cho lịch sử gõ của chính ô đó."""
        if obj is self.text:
            return self.is_dirty
        if obj is self.start or obj is self.end:
            if self._cue is None:
                return False
            saved = self._cue.start_ms if obj is self.start else self._cue.end_ms
            return obj.text() != format_clock(saved)  # type: ignore[attr-defined]
        return True

    # ------------------------------------------------------------ dữ liệu

    @property
    def cue(self) -> Cue | None:
        return self._cue

    def set_rules(self, rules: SegmentationRules) -> None:
        self._rules = rules
        self._update_counts()

    def _on_text_changed(self) -> None:
        if not self._loading:
            self._typed = True
        self._update_counts()

    def set_cue(self, cue: Cue | None) -> None:
        self._loading = True
        try:
            self._cue = cue
            self._typed = False
            self.text.setPlainText(cue.text if cue else "")
            self.start.setText(format_clock(cue.start_ms) if cue else "")
            self.end.setText(format_clock(cue.end_ms) if cue else "")
            for w in self._cue_widgets:
                w.setEnabled(cue is not None)
            self.reviewed_btn.setEnabled(bool(cue and cue.needs_review))
            self._set_status("")
        finally:
            self._loading = False
        self._update_counts()

    def refresh_cue(self, cue: Cue) -> None:
        """Cùng dòng nhưng dữ liệu vừa đổi (lưu, chỉnh giờ…): cập nhật mốc; chữ đang gõ dở thì giữ nguyên."""
        self._loading = True
        try:
            self._cue = cue
            self.start.setText(format_clock(cue.start_ms))
            self.end.setText(format_clock(cue.end_ms))
            self.reviewed_btn.setEnabled(cue.needs_review)
            if not self.is_dirty:  # hoàn tác/làm lại/vừa lưu → hiện đúng dữ liệu trong CSDL
                self._typed = False
                if self.text.toPlainText() != cue.text:
                    self.text.setPlainText(cue.text)
        finally:
            self._loading = False
        self._update_counts()

    @property
    def is_dirty(self) -> bool:
        """Nội dung đang gõ khác nội dung đã lưu."""
        return (self._cue is not None and self._typed
                and normalize_cue_text(self.text.toPlainText()) != self._cue.text)  # fmt: skip

    def set_enabled_for_run(self, running: bool) -> None:
        self.setEnabled(not running)

    # ------------------------------------------------------------ hành động

    def commit_text(self) -> None:
        if self._cue is not None and self.is_dirty:
            self.textCommitted.emit(self.text.toPlainText())

    def request_split(self) -> None:
        if self._cue is None:
            return
        if self.is_dirty:
            self._set_status("Hãy lưu nội dung (Ctrl+Enter) trước khi tách.", error=True)
            return
        self.splitRequested.emit(self.text.textCursor().position())

    def _nudge(self, d_start: int, d_end: int) -> None:
        if self._cue is None:
            return
        start, end = self._cue.start_ms + d_start, self._cue.end_ms + d_end
        if self._check(start, end):
            self.timingRequested.emit(start, end, True)

    def _on_timing_typed(self) -> None:
        if self._loading or self._cue is None:
            return
        start, end = parse_clock(self.start.text()), parse_clock(self.end.text())
        if start is None or end is None:
            self._set_status("Thời gian phải có dạng HH:MM:SS,mmm (ví dụ 00:00:24,490).", error=True)
            return
        if (start, end) == (self._cue.start_ms, self._cue.end_ms):
            return
        if self._check(start, end):
            self.timingRequested.emit(start, end, False)

    def highlight(self, start: int, end: int) -> None:
        """Bôi đen đoạn [start, end) trong ô nội dung (kết quả tìm kiếm, v1.1 A3)."""
        cursor = self.text.textCursor()
        cursor.setPosition(min(start, len(self.text.toPlainText())))
        cursor.setPosition(min(end, len(self.text.toPlainText())), QTextCursor.MoveMode.KeepAnchor)
        self.text.setTextCursor(cursor)
        self.text.ensureCursorVisible()

    def _check(self, start: int, end: int) -> bool:
        """Chặn ngay start >= end (quy định C4); chồng lấn chỉ cảnh báo ở cửa sổ chính."""
        if start < 0:
            self._set_status("Thời điểm bắt đầu không được âm.", error=True)
            return False
        if end <= start:
            self._set_status("Thời điểm kết thúc phải sau thời điểm bắt đầu.", error=True)
            return False
        return True

    # ------------------------------------------------------------ hiển thị

    def _set_status(self, text: str, error: bool = False) -> None:
        self.status.setText(text)
        set_role(self.status, "danger" if error else "muted")

    def _update_counts(self) -> None:
        text = self.text.toPlainText()
        report, over = line_report(text, self._rules)
        if self._cue is not None and self._cue.duration_ms > 0:
            chars = len(normalize_cue_text(text).replace("\n", ""))
            cps = chars / (self._cue.duration_ms / 1000)
            report += f" · CPS {format_decimal(cps)}"
            over = over or cps > self._rules.max_cps
        if self.is_dirty:
            report += " · chưa lưu (Ctrl+Enter)"
        self.counts.setText(report)
        set_role(self.counts, "danger" if over else "muted")
