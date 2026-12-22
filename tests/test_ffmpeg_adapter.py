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


# ---------- v1.1 A6: in phụ đề vào video (hardsub) ----------


def test_subtitle_filter_only_accepts_safe_names() -> None:
    from app.infra.media.ffmpeg_adapter import subtitle_filter

    assert subtitle_filter() == "ass=subs.ass"
    for bad in ("C:\\x.ass", "phụ đề.ass", "a b.ass", "a'b.ass", "a,b.ass"):
        with pytest.raises(ValueError):
            subtitle_filter(bad)


@pytest.mark.integration
def test_burn_subtitles_with_vietnamese_paths(make_media, vn_dir: Path) -> None:
    """Đường dẫn video vào/ra và tệp phụ đề đều có dấu tiếng Việt, khoảng trắng, dấu nháy, dấu phẩy."""
    import subprocess

    from app.domain.models import Cue
    from app.infra.subtitles.ass_writer import AssWriter

    src = make_media("video gốc có dấu.mp4", seconds=2.0)
    ass_dir = vn_dir / "thư mục 'phụ đề', tạm"
    ass_dir.mkdir()
    ass = ass_dir / "phụ đề; bản [1] =x.ass"
    AssWriter().write([Cue(1, 0, 1_500, "Xin chào Việt Nam")], ass)
    dst = vn_dir / "xuất ra" / "video có phụ đề.mp4"
    progress: list[float] = []
    FfmpegAdapter().burn_subtitles(src, ass, dst, on_progress=progress.append, duration_ms=2000)
    assert dst.is_file() and dst.stat().st_size > 1000 and _no_leftovers(dst.parent)
    assert progress and progress[-1] == 1.0
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(dst)],
                         capture_output=True, text=True, check=True).stdout.split()  # fmt: skip
    assert out[:2] == ["h264", "aac"]


@pytest.mark.integration
def test_burn_subtitles_cancel_leaves_nothing(make_media, vn_dir: Path) -> None:
    from app.domain.models import Cue
    from app.infra.subtitles.ass_writer import AssWriter

    src = make_media("dài hơn.mp4", seconds=20.0)
    ass = vn_dir / "a.ass"
    AssWriter().write([Cue(1, 0, 1_500, "x")], ass)
    dst = vn_dir / "hủy" / "out.mp4"
    with pytest.raises(OperationCancelled):
        FfmpegAdapter().burn_subtitles(src, ass, dst, should_cancel=lambda: True, duration_ms=20_000)
    assert not dst.exists() and _no_leftovers(dst.parent)


@pytest.mark.integration
@pytest.mark.parametrize("job", ["audio", "hardsub"])
def test_cancel_stops_ffmpeg_instead_of_waiting(make_media, vn_dir: Path, monkeypatch, job: str) -> None:
    """TC-31 trên .exe: hủy phải dừng ffmpeg ngay (terminate), không đợi ffmpeg tự chạy hết rồi mới báo đã hủy."""
    from app.domain.models import Cue
    from app.infra.subtitles.ass_writer import AssWriter

    stopped: list[int | None] = []
    real_stop = FfmpegAdapter._stop

    def spy(proc) -> None:  # type: ignore[no-untyped-def]
        stopped.append(proc.poll())
        real_stop(proc)

    monkeypatch.setattr(FfmpegAdapter, "_stop", staticmethod(spy))
    src = make_media("hủy ngay.mp4", seconds=20.0)
    with pytest.raises(OperationCancelled):
        if job == "audio":
            FfmpegAdapter().extract_audio(src, vn_dir / "a.wav", should_cancel=lambda: True, duration_ms=20_000)
        else:
            ass = vn_dir / "a.ass"
            AssWriter().write([Cue(1, 0, 1_500, "x")], ass)
            FfmpegAdapter().burn_subtitles(src, ass, vn_dir / "o.mp4", should_cancel=lambda: True, duration_ms=20_000)
    assert stopped == [None]  # được gọi đúng một lần, lúc ffmpeg còn đang chạy
