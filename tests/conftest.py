"""Fixture dùng chung. Tệp media được sinh bằng ffmpeg lavfi để không phụ thuộc samples/."""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

# Thư mục có dấu tiếng Việt và khoảng trắng — quy ước 4 của CLAUDE.md.
VN_DIR_NAME = "Thư mục thử nghiệm/Video có dấu"


def _require_ffmpeg() -> None:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        pytest.skip("Không có ffmpeg/ffprobe trên PATH")


@pytest.fixture
def vn_dir(tmp_path: Path) -> Path:
    d = tmp_path / VN_DIR_NAME
    d.mkdir(parents=True)
    return d


MakeMedia = Callable[..., Path]


@pytest.fixture(scope="session")
def make_media(tmp_path_factory: pytest.TempPathFactory) -> MakeMedia:
    """Sinh tệp media ngắn: ``make_media("tên.mp4", video=True, audio=True, seconds=2)``.

    Kết quả được cache trong phiên test theo tham số.
    """
    _require_ffmpeg()
    root = tmp_path_factory.mktemp("media") / VN_DIR_NAME
    root.mkdir(parents=True)
    cache: dict[tuple[str, bool, bool, float], Path] = {}

    def _make(name: str, *, video: bool = True, audio: bool = True, seconds: float = 2.0) -> Path:
        key = (name, video, audio, seconds)
        if key in cache:
            return cache[key]
        out = root / name
        args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
        if video:
            args += ["-f", "lavfi", "-i", f"testsrc=size=320x240:rate=25:duration={seconds}"]
        if audio:
            args += ["-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=44100:duration={seconds}"]
        if video:
            args += ["-c:v", "mpeg4", "-q:v", "10"]
        if audio:
            args += ["-c:a", "aac"] if out.suffix != ".wav" else ["-c:a", "pcm_s16le"]
        args.append(str(out))
        subprocess.run(args, check=True, capture_output=True)
        cache[key] = out
        return out

    return _make


@pytest.fixture
def fake_mp4(vn_dir: Path) -> Path:
    """Tệp văn bản đổi đuôi .mp4 (tệp giả mạo)."""
    p = vn_dir / "giả mạo.mp4"
    p.write_text("Đây không phải video.\n", encoding="utf-8")
    return p
