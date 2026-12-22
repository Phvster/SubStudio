"""Cảnh báo trước khi nhận dạng lại khi đã có chỉnh sửa của người dùng (Vòng 2, C4; quyết định 4 Vòng 1)."""

from __future__ import annotations

from PySide6.QtWidgets import QCheckBox, QMessageBox, QWidget


class RetranscribeDialog(QMessageBox):
    def __init__(self, edited_count: int, parent: QWidget | None = None, *, importing: bool = False,
                 total: int = 0) -> None:  # fmt: skip
        """``importing=True``: cảnh báo trước khi nhập tệp SRT/VTT (v1.1, A4) — cùng kiểu với nhận dạng lại."""
        super().__init__(parent)
        self.setIcon(QMessageBox.Icon.Warning)
        if importing:
            self.setWindowTitle("Nhập phụ đề")
            self.setText("Phụ đề hiện có sẽ bị thay thế.")
            edited = f" (trong đó {edited_count} dòng bạn đã sửa)" if edited_count else ""
            self.setInformativeText(f"Dự án đang có {total} dòng phụ đề{edited}. Nhập tệp sẽ thay TOÀN BỘ các dòng này; "
                                    "có thể hoàn tác bằng Ctrl+Z.")  # fmt: skip
        else:
            self.setWindowTitle("Nhận dạng lại")
            self.setText("Các chỉnh sửa sẽ bị thay thế.")
            self.setInformativeText(
                f"Có {edited_count} dòng bạn đã sửa. Nhận dạng lại sẽ thay TOÀN BỘ phụ đề hiện có bằng kết quả mới "
                "và không hoàn tác được."
            )
        self.backup = QCheckBox("Xuất bản hiện tại ra SRT trước khi thay")
        self.backup.setChecked(edited_count > 0 or not importing)  # mặc định bật khi có chỉnh sửa
        self.setCheckBox(self.backup)
        self.continue_btn = self.addButton("Tiếp tục", QMessageBox.ButtonRole.AcceptRole)
        self.addButton("Hủy", QMessageBox.ButtonRole.RejectRole)
        self.setDefaultButton(self.continue_btn)

    @property
    def accepted_choice(self) -> bool:
        return self.clickedButton() is self.continue_btn
