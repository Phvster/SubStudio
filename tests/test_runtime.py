"""Đường dẫn khi chạy bản đóng gói PyInstaller (Vòng 3, E1)."""

from __future__ import annotations

import sys
from pathlib import Path

from app.infra import runtime
from app.infra.media import _proc


def test_source_mode_uses_repo_root() -> None:
    assert not runtime.is_frozen()
    root = runtime.app_dir()
    assert (root / "app" / "infra" / "runtime.py").is_file()
    assert runtime.resource_path("app", "infra", "storage", "schema.sql").is_file()


def test_frozen_mode_uses_exe_dir_and_meipass(monkeypatch, tmp_path: Path) -> None:
    exe_dir = tmp_path / "Ứng dụng có dấu" / "SubStudio"
    internal = exe_dir / "_internal"
    internal.mkdir(parents=True)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe_dir / "SubStudio.exe"))
    monkeypatch.setattr(sys, "_MEIPASS", str(internal), raising=False)
    assert runtime.app_dir() == exe_dir.resolve()
    assert runtime.resource_path("app", "x.sql") == internal / "app" / "x.sql"


def test_bundled_ffmpeg_preferred_over_path(monkeypatch, tmp_path: Path) -> None:
    exe_dir = tmp_path / "SubStudio"
    (exe_dir / "ffmpeg").mkdir(parents=True)
    tool = exe_dir / "ffmpeg" / ("ffprobe.exe" if sys.platform == "win32" else "ffprobe")
    tool.write_bytes(b"MZ")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe_dir / "SubStudio.exe"))
    monkeypatch.setattr(_proc.shutil, "which", lambda name: "C:/khác/ffprobe.exe")
    assert _proc.resolve_executable("ffprobe") == str(tool)
    tool.unlink()
    assert _proc.resolve_executable("ffprobe") == "C:/khác/ffprobe.exe"  # không có bản đi kèm → PATH


def test_missing_ffmpeg_message_in_vietnamese(monkeypatch, tmp_path: Path) -> None:
    import pytest

    from app.domain.errors import AppError

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "SubStudio.exe"))
    monkeypatch.setattr(_proc.shutil, "which", lambda name: None)
    with pytest.raises(AppError, match="thư mục “ffmpeg”"):
        _proc.resolve_executable("ffmpeg")
