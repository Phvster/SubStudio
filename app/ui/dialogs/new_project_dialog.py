"""Hộp thoại tạo dự án mới: video (bắt buộc) + tên + thư mục chứa.

Vòng 2 (B2): phải chọn video ngay khi tạo → không còn dự án rỗng. Tên dự án mặc định là tên tệp video
(cho đến khi người dùng tự sửa tên).
"""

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
from app.ui.theme import set_role

VIDEO_FILTER = (
    "Video/âm thanh (*.mp4 *.mkv *.mov *.avi *.webm *.m4v *.wmv *.mp3 *.wav *.m4a *.flac *.aac *.ogg);;Tất cả tệp (*)"
)


class NewProjectDialog(QDialog):
    def __init__(self, default_location: Path, parent: QWidget | None = None, video_dir: Path | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Dự án mới")
        self.setMinimumWidth(560)
        self._video_dir = video_dir
        self._name_edited = False

        self._video = QLineEdit()
        self._video.setPlaceholderText("Chọn tệp video cần làm phụ đề")
        video_btn = QPushButton("Chọn video…")
        video_btn.clicked.connect(self._browse_video)
        video_row = QHBoxLayout()
        video_row.addWidget(self._video)
        video_row.addWidget(video_btn)

        self._name = QLineEdit()
        self._name.setPlaceholderText("Mặc định: tên tệp video")
        self._location = QLineEdit(str(default_location))
        browse = QPushButton("Chọn…")
        browse.clicked.connect(self._browse)
        loc_row = QHBoxLayout()
        loc_row.addWidget(self._location)
        loc_row.addWidget(browse)

        self._preview = QLabel()
        self._preview.setWordWrap(True)
        set_role(self._preview, "muted")

        form = QFormLayout()
        form.addRow("Video:", video_row)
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

        self._video.textChanged.connect(self._on_video_changed)
        self._name.textEdited.connect(self._on_name_edited)  # chỉ khi NGƯỜI DÙNG gõ
        self._name.textChanged.connect(self._update)
        self._location.textChanged.connect(self._update)
        self._update()

    def _browse_video(self) -> None:
        start = self._video.text().strip() or str(self._video_dir or "")
        path, _ = QFileDialog.getOpenFileName(self, "Chọn video", start, VIDEO_FILTER)
        if path:
            self.set_video(Path(path))

    def _browse(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục chứa dự án", self._location.text())
        if folder:
            self._location.setText(folder)

    def set_video(self, path: Path) -> None:
        self._video.setText(str(path))

    def _on_name_edited(self, text: str) -> None:
        self._name_edited = bool(text.strip())

    def _on_video_changed(self, text: str) -> None:
        if not self._name_edited:
            self._name.setText(Path(text.strip()).stem if text.strip() else "")
        self._update()

    def _update(self) -> None:
        video = self.video_path
        ok = video is not None and bool(self.project_name) and bool(self._location.text().strip())
        self._buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(ok)
        if video is not None and not video.is_file():
            self._preview.setText("Không tìm thấy tệp video này.")
        else:
            self._preview.setText(f"Dự án sẽ được tạo tại:\n{self.project_folder}" if ok else "")

    @property
    def video_path(self) -> Path | None:
        text = self._video.text().strip().strip('"')
        return Path(text) if text else None

    @property
    def project_name(self) -> str:
        return self._name.text().strip()

    @property
    def location(self) -> Path:
        return Path(self._location.text().strip())

    @property
    def project_folder(self) -> Path:
        return self.location / safe_filename(self.project_name, fallback="Du an")
