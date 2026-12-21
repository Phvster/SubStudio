"""Đường dẫn khi chạy từ mã nguồn hoặc từ bản đóng gói PyInstaller onedir (Vòng 3, E1).

* ``app_dir()``: thư mục chứa ``SubStudio.exe`` (bản đóng gói) hoặc thư mục gốc repo (mã nguồn). Mô hình mặc định nằm ở
  ``app_dir()/models`` — không dùng ổ C (quyết định 14 Vòng 1).
* ``resource_path(...)``: tệp đi kèm mã (vd. ``schema.sql``) — ``sys._MEIPASS`` khi đóng gói.
* ``bundled_tool(name)``: ``ffmpeg.exe``/``ffprobe.exe`` đi kèm trong ``app_dir()/ffmpeg/`` — ưu tiên hơn PATH.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SOURCE_ROOT = Path(__file__).resolve().parents[2]  # app/infra/runtime.py → thư mục gốc repo


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return _SOURCE_ROOT


def resource_path(*parts: str) -> Path:
    base = getattr(sys, "_MEIPASS", None) if is_frozen() else None
    return Path(base or _SOURCE_ROOT).joinpath(*parts)


def bundled_tool(name: str) -> Path | None:
    """``ffmpeg`` → ``<app_dir>/ffmpeg/ffmpeg.exe`` nếu có (hoặc cạnh exe)."""
    exe = name if name.lower().endswith(".exe") or sys.platform != "win32" else f"{name}.exe"
    for candidate in (app_dir() / "ffmpeg" / exe, app_dir() / exe):
        if candidate.is_file():
            return candidate
    return None
