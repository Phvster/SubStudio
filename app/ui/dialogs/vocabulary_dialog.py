"""Hộp thoại "Từ điển dự án": tên riêng/thuật ngữ gợi ý cho bộ nhận dạng (Vòng 2, A3)."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QPlainTextEdit, QVBoxLayout, QWidget

from app.domain.vocabulary import build_hints, format_terms, parse_terms


class VocabularyDialog(QDialog):
    def __init__(self, terms: Sequence[str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Từ điển dự án")
        self.setMinimumSize(460, 360)

        intro = QLabel(
            "Nhập tên riêng, thuật ngữ xuất hiện trong video — mỗi mục một dòng (hoặc cách nhau bằng dấu phẩy).\n"
            "Bộ nhận dạng sẽ ưu tiên viết đúng các mục này ở LẦN TẠO PHỤ ĐỀ TIẾP THEO. Không bảo đảm sửa hết lỗi."
        )
        intro.setWordWrap(True)
        self._edit = QPlainTextEdit(format_terms(terms))
        self._edit.setPlaceholderText("Ví dụ:\nRizin\nSekihara\nAkira Shibata")
        self._status = QLabel()
        self._status.setWordWrap(True)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Lưu")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Hủy")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self._save = buttons.button(QDialogButtonBox.StandardButton.Save)

        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addWidget(self._edit, 1)
        layout.addWidget(self._status)
        layout.addWidget(buttons)
        self._edit.textChanged.connect(self._update)
        self._update()

    def _update(self) -> None:
        try:
            terms = parse_terms(self.raw_text)
        except ValueError as exc:
            self._status.setText(str(exc))
            self._status.setStyleSheet("color: #d32f2f;")
            self._save.setEnabled(False)
            return
        hints = build_hints(terms)
        text = f"{len(terms)} mục."
        if hints.dropped_terms:
            text += f" Quá dài: {len(hints.dropped_terms)} mục cuối sẽ không được dùng."
        self._status.setText(text)
        self._status.setStyleSheet("color: gray;" if not hints.dropped_terms else "color: #d32f2f;")
        self._save.setEnabled(True)

    @property
    def raw_text(self) -> str:
        return self._edit.toPlainText()
