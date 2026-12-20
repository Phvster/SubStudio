"""Hộp thoại tạo dự án mới: tên + thư mục chứa."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.services.export_service import safe_filename


class NewProjectDialog(QDialog):
    def __init__(self, default_location: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Dự án mới")
        self.setMinimumWidth(520)

        self._name = QLineEdit()
        self._name.setPlaceholderText("Ví dụ: Phỏng vấn tập 1")
        self._location = QLineEdit(str(default_location))
        browse = QPushButton("Chọn…")
        browse.clicked.connect(self._browse)
        loc_row = QHBoxLayout()
        loc_row.addWidget(self._location)
        loc_row.addWidget(browse)

        self._preview = QLabel()
        self._preview.setWordWrap(True)
        self._preview.setStyleSheet("color: gray;")

        form = QFormLayout()
        form.addRow("Tên dự án:", self._name)
        form.addRow("Lưu trong:", loc_row)

        self._buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self._buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Tạo dự án")
        self._buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Hủy")
        self._buttons.accepted.connect(self.accept)
        self._buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self._preview)
        layout.addWidget(self._buttons)

        self._name.textChanged.connect(self._update)
        self._location.textChanged.connect(self._update)
        self._update()

    def _browse(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục chứa dự án", self._location.text())
        if folder:
            self._location.setText(folder)

    def _update(self) -> None:
        ok = bool(self.project_name) and bool(self._location.text().strip())
        self._buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(ok)
        self._preview.setText(f"Dự án sẽ được tạo tại:\n{self.project_folder}" if ok else "")

    @property
    def project_name(self) -> str:
        return self._name.text().strip()

    @property
    def location(self) -> Path:
        return Path(self._location.text().strip())

    @property
    def project_folder(self) -> Path:
        return self.location / safe_filename(self.project_name, fallback="Du an")
