"""Tiện ích chung để gọi chương trình ngoài (ffmpeg/ffprobe)."""

from __future__ import annotations

import shutil
import subprocess
import sys

from app.domain.errors import AppError
from app.infra.runtime import bundled_tool

# Không bật cửa sổ console đen khi ứng dụng GUI gọi ffmpeg trên Windows.
NO_WINDOW_FLAGS: int = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


def resolve_executable(name_or_path: str) -> str:
    """Trả đường dẫn đầy đủ tới chương trình: bản đi kèm ứng dụng (``<thư mục ứng dụng>/ffmpeg/``) trước, rồi tới PATH.
    Không thấy → AppError tiếng Việt."""
    if "/" not in name_or_path and "\\" not in name_or_path:
        bundled = bundled_tool(name_or_path)
        if bundled is not None:
            return str(bundled)
    found = shutil.which(name_or_path)
    if found is None:
        raise AppError(
            f"Không tìm thấy chương trình {name_or_path}. Bản cài đặt có thể thiếu thư mục “ffmpeg” cạnh SubStudio.exe; "
            "hãy giải nén lại ứng dụng, hoặc cài FFmpeg (winget install Gyan.FFmpeg) rồi mở lại.",
            detail=f"không có bản đi kèm; shutil.which({name_or_path!r}) trả về None",
        )
    return found
