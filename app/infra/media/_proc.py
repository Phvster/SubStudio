"""Tiện ích chung để gọi chương trình ngoài (ffmpeg/ffprobe)."""

from __future__ import annotations

import shutil
import subprocess
import sys

from app.domain.errors import AppError

# Không bật cửa sổ console đen khi ứng dụng GUI gọi ffmpeg trên Windows.
NO_WINDOW_FLAGS: int = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


def resolve_executable(name_or_path: str) -> str:
    """Trả đường dẫn đầy đủ tới chương trình; ném AppError tiếng Việt nếu không tìm thấy."""
    found = shutil.which(name_or_path)
    if found is None:
        raise AppError(
            f"Không tìm thấy chương trình {name_or_path}. "
            "Hãy cài FFmpeg (winget install Gyan.FFmpeg) rồi mở lại ứng dụng.",
            detail=f"shutil.which({name_or_path!r}) trả về None",
        )
    return found
