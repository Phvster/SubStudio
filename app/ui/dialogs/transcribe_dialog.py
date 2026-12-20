"""Hộp thoại cấu hình nhận dạng: chọn mô hình và ngôn ngữ."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QVBoxLayout, QWidget

from app.ui.formatting import LANGUAGE_CHOICES, MODEL_CHOICES, model_label


class TranscribeDialog(QDialog):
    def __init__(
        self,
        is_downloaded: Callable[[str], bool],
        model_for_language: Callable[[str | None], str],
        default_language: str | None = None,
        has_existing_cues: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        """``model_for_language``: mô hình đề xuất cho một ngôn ngữ (đã nhớ lần trước, hoặc mặc định theo ngôn ngữ).
        Đổi ngôn ngữ → mô hình đổi theo, trừ khi người dùng đã tự chọn mô hình trong lần mở hộp thoại này."""
        super().__init__(parent)
        self.setWindowTitle("Tạo phụ đề tự động")
        self.setMinimumWidth(560)
        self._model_for_language = model_for_language
        self._model_chosen = False

        self._model = QComboBox()
        for name, desc, size in MODEL_CHOICES:
            self._model.addItem(model_label(name, desc, size, is_downloaded(name)), name)

        self._language = QComboBox()
        for label, code in LANGUAGE_CHOICES:
            self._language.addItem(label, code)
        self._language.setCurrentIndex(max(self._language.findData(default_language), 0))
        self._select_model(model_for_language(self.language))
        self._model.activated.connect(self._on_model_chosen)  # chỉ khi người dùng chọn, không khi đặt bằng mã
        self._language.currentIndexChanged.connect(self._on_language_changed)

        form = QFormLayout()
        form.addRow("Mô hình:", self._model)
        form.addRow("Ngôn ngữ:", self._language)

        notes = ["Chạy hoàn toàn trên máy (CPU). Có thể hủy trong khi nhận dạng."]
        if has_existing_cues:
            notes.append("<b>Lưu ý:</b> tạo lại sẽ <b>thay toàn bộ</b> phụ đề hiện có bằng kết quả mới.")
        note = QLabel("<br>".join(notes))
        note.setWordWrap(True)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Bắt đầu")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Hủy")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(note)
        layout.addWidget(buttons)

    def _select_model(self, name: str) -> None:
        index = self._model.findData(name)
        if index < 0:
            index = self._model.findData("small")
        self._model.setCurrentIndex(max(index, 0))

    def _on_model_chosen(self, _index: int) -> None:
        self._model_chosen = True

    def _on_language_changed(self, _index: int) -> None:
        if not self._model_chosen:
            self._select_model(self._model_for_language(self.language))

    @property
    def model_name(self) -> str:
        return str(self._model.currentData())

    @property
    def language(self) -> str | None:
        data = self._language.currentData()
        return None if data is None else str(data)
