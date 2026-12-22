"""Màn hình khởi động (v1.1, A1): hai nút lớn Dự án mới / Mở dự án + thẻ "Dự án gần đây"."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon, QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.domain.models import ProjectSummary
from app.ui.formatting import recent_card_lines


class RecentCard(QFrame):
    """Một thẻ dự án; bấm để mở."""

    activated = Signal(str)

    def __init__(self, folder: str, summary: ProjectSummary | None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.folder = folder
        self.setProperty("role", "card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(f"Mở dự án\n{folder}")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(2)
        if summary is None:
            title, detail, date = Path(folder).name, "Không mở được: thư mục đã bị di chuyển hoặc xóa", ""
        else:
            title, detail, date = recent_card_lines(summary)
        self.title = QLabel(title)
        self.title.setProperty("role", "title")
        self.detail = QLabel(detail)
        self.detail.setProperty("role", "muted" if summary is not None else "danger")
        layout.addWidget(self.title)
        layout.addWidget(self.detail)
        if date:
            self.date = QLabel(date)
            self.date.setProperty("role", "muted")
            layout.addWidget(self.date)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (tên của Qt)
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.activated.emit(self.folder)
        super().mouseReleaseEvent(event)


class WelcomePanel(QWidget):
    newRequested = Signal()  # noqa: N815
    openRequested = Signal()  # noqa: N815
    projectActivated = Signal(str)  # noqa: N815 — thư mục dự án

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("welcome")
        heading = QLabel("SubStudio")
        heading.setProperty("role", "heading")
        tagline = QLabel("Tạo và biên tập phụ đề video bằng AI — chạy hoàn toàn trên máy này.")
        tagline.setProperty("role", "muted")
        tagline.setWordWrap(True)

        self.new_btn = QPushButton("Dự án mới…\nChọn video, đặt tên dự án")
        self.open_btn = QPushButton("Mở dự án…\nChọn tệp project.db có sẵn")
        for btn, signal in ((self.new_btn, self.newRequested), (self.open_btn, self.openRequested)):
            btn.setProperty("role", "big")
            btn.setIconSize(QSize(28, 28))
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.clicked.connect(signal)
        self.new_btn.setToolTip("Dự án mới (Ctrl+N)")
        self.open_btn.setToolTip("Mở dự án (Ctrl+O)")

        left = QVBoxLayout()
        left.setSpacing(12)
        left.addWidget(heading)
        left.addWidget(tagline)
        left.addSpacing(16)
        left.addWidget(self.new_btn)
        left.addWidget(self.open_btn)
        left.addStretch(1)

        recent_title = QLabel("Dự án gần đây")
        recent_title.setProperty("role", "title")
        self._cards_box = QWidget()
        self._cards = QVBoxLayout(self._cards_box)
        self._cards.setContentsMargins(0, 0, 6, 0)
        self._cards.setSpacing(8)
        self.empty_label = QLabel("Chưa có dự án nào. Bấm “Dự án mới…” để bắt đầu.")
        self.empty_label.setProperty("role", "muted")
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self._cards_box)
        scroll.viewport().setAutoFillBackground(False)
        self._cards_box.setAutoFillBackground(False)
        right = QVBoxLayout()
        right.setSpacing(10)
        right.addWidget(recent_title)
        right.addWidget(scroll, 1)

        body = QHBoxLayout()
        body.setSpacing(40)
        body.addLayout(left, 2)
        body.addLayout(right, 3)
        frame = QWidget()
        frame.setMaximumWidth(1000)
        frame.setLayout(body)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(40, 48, 40, 32)
        outer.addStretch(1)
        outer.addWidget(frame, 20)
        outer.addStretch(1)
        self.cards: list[RecentCard] = []

    def set_icons(self, new_icon: QIcon, open_icon: QIcon) -> None:
        self.new_btn.setIcon(new_icon)
        self.open_btn.setIcon(open_icon)

    def set_recent(self, items: Sequence[tuple[str, ProjectSummary | None]]) -> None:
        while self._cards.count():
            w = self._cards.takeAt(0).widget()
            if w is not None and w is not self.empty_label:
                w.deleteLater()
        self.cards = []
        if not items:
            self._cards.addWidget(self.empty_label)
            self.empty_label.show()
        else:
            self.empty_label.hide()
            for folder, summary in items:
                card = RecentCard(folder, summary)
                card.activated.connect(self.projectActivated)
                self._cards.addWidget(card)
                self.cards.append(card)
        self._cards.addStretch(1)
