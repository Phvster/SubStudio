"""Cảnh báo trước khi nhận dạng lại khi đã có chỉnh sửa của người dùng (Vòng 2, C4; quyết định 4 Vòng 1)."""

from __future__ import annotations

from PySide6.QtWidgets import QCheckBox, QMessageBox, QWidget


class RetranscribeDialog(QMessageBox):
    def __init__(self, edited_count: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setIcon(QMessageBox.Icon.Warning)
        self.setWindowTitle("Nhận dạng lại")
        self.setText("Các chỉnh sửa sẽ bị thay thế.")
        self.setInformativeText(
            f"Có {edited_count} dòng bạn đã sửa. Nhận dạng lại sẽ thay TOÀN BỘ phụ đề hiện có bằng kết quả mới "
            "và không hoàn tác được."
        )
        self.backup = QCheckBox("Xuất bản hiện tại ra SRT trước khi thay")
        self.backup.setChecked(True)  # mặc định bật
        self.setCheckBox(self.backup)
        self.continue_btn = self.addButton("Tiếp tục", QMessageBox.ButtonRole.AcceptRole)
        self.addButton("Hủy", QMessageBox.ButtonRole.RejectRole)
        self.setDefaultButton(self.continue_btn)

    @property
    def accepted_choice(self) -> bool:
        return self.clickedButton() is self.continue_btn
