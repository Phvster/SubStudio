"""Lỗi nghiệp vụ dùng chung giữa các lớp."""

from __future__ import annotations


class AppError(Exception):
    """Lỗi có thông điệp tiếng Việt cho người dùng và chi tiết kỹ thuật để ghi log.

    ``user_message``: câu tiếng Việt dễ hiểu, hiển thị trực tiếp trên giao diện.
    ``detail``: chi tiết kỹ thuật (stderr, mã lỗi...), chỉ ghi log.
    """

    def __init__(self, user_message: str, detail: str = "") -> None:
        super().__init__(user_message)
        self.user_message = user_message
        self.detail = detail

    def __str__(self) -> str:
        return f"{self.user_message} ({self.detail})" if self.detail else self.user_message


class OperationCancelled(Exception):
    """Người dùng đã hủy tác vụ. Không phải lỗi: giao diện không hiện hộp thoại báo lỗi."""
