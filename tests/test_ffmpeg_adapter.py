import wave
from pathlib import Path

import pytest

from app.domain.errors import AppError, OperationCancelled
from app.infra.media.ffmpeg_adapter import FfmpegAdapter, parse_progress_line

# ---------- Phân tích dòng tiến trình (không cần ffmpeg) ----------


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("out_time_us=1500000\n", 1500),
        ("out_time_us=0", 0),
        ("out_time_us=-5000", 0),
        ("out_time_us=N/A", None),
        ("out_time_ms=1500000", None),  # bỏ qua: tên gây nhầm (thực chất là micro-giây)
        ("progress=continue", None),
        ("", None),
    ],
)
def test_parse_progress_line(line: str, expected: int | None) -> None:
    assert parse_progress_line(line) == expected


def test_ffmpeg_not_found(vn_dir: Path) -> None:
    src = vn_dir / "a.mp4"
    src.write_bytes(b"x")
    with pytest.raises(AppError, match="Không tìm thấy chương trình"):
        FfmpegAdapter(executable="khong_co_ffmpeg_nay").extract_audio(src, vn_dir / "a.wav")


def test_missing_source(vn_dir: Path) -> None:
    with pytest.raises(AppError, match="Không tìm thấy tệp"):
        FfmpegAdapter().extract_audio(vn_dir / "không có.mp4", vn_dir / "a.wav")


# ---------- Chạy ffmpeg thật ----------


def _no_leftovers(folder: Path) -> bool:
    return not list(folder.glob("*.part"))


@pytest.mark.integration
def test_extract_audio_16k_mono_s16(make_media, vn_dir: Path) -> None:
    src = make_media("có tiếng.mp4")
    dst = vn_dir / "dự án" / "cache" / "audio.wav"  # thư mục con chưa tồn tại
    progress: list[float] = []

    FfmpegAdapter().extract_audio(src, dst, on_progress=progress.append, duration_ms=2000)

    with wave.open(str(dst), "rb") as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16_000, 1, 2)
        assert abs(w.getnframes() / 16_000 - 2.0) < 0.1
    assert progress and progress[-1] == 1.0
    assert progress == sorted(progress) and all(0.0 <= p <= 1.0 for p in progress)
    assert _no_leftovers(dst.parent)


@pytest.mark.integration
def test_extract_audio_overwrites_existing(make_media, vn_dir: Path) -> None:
    dst = vn_dir / "audio.wav"
    dst.write_bytes(b"cu")
    FfmpegAdapter().extract_audio(make_media("có tiếng.mp4"), dst)
    assert dst.stat().st_size > 1000


@pytest.mark.integration
def test_extract_audio_cancel_removes_partial(make_media, vn_dir: Path) -> None:
    src = make_media("dài.mp4", seconds=20.0)
    dst = vn_dir / "audio.wav"
    with pytest.raises(OperationCancelled):
        FfmpegAdapter().extract_audio(src, dst, should_cancel=lambda: True, duration_ms=20_000)
    assert not dst.exists()
    assert _no_leftovers(vn_dir)


@pytest.mark.integration
def test_extract_audio_callback_error_stops_ffmpeg(make_media, vn_dir: Path) -> None:
    def boom(_: float) -> None:
        raise RuntimeError("lỗi trong callback")

    dst = vn_dir / "audio.wav"
    with pytest.raises(RuntimeError):
        FfmpegAdapter().extract_audio(make_media("dài.mp4", seconds=20.0), dst, on_progress=boom, duration_ms=20_000)
    assert not dst.exists() and _no_leftovers(vn_dir)


@pytest.mark.integration
def test_extract_audio_from_video_without_audio(make_media, vn_dir: Path) -> None:
    dst = vn_dir / "audio.wav"
    with pytest.raises(AppError, match="không có âm thanh"):
        FfmpegAdapter().extract_audio(make_media("không tiếng.mp4", audio=False), dst)
    assert not dst.exists() and _no_leftovers(vn_dir)


@pytest.mark.integration
def test_extract_audio_from_fake_file(fake_mp4: Path, vn_dir: Path) -> None:
    dst = vn_dir / "audio.wav"
    with pytest.raises(AppError, match="Không tách được âm thanh"):
        FfmpegAdapter().extract_audio(fake_mp4, dst)
    assert not dst.exists() and _no_leftovers(vn_dir)
