from pathlib import Path

import pytest

from app.domain.errors import AppError
from app.infra.media.ffprobe_adapter import FfprobeAdapter, parse_probe_json

# ---------- Phân tích JSON (không cần ffprobe) ----------

P = Path("C:/x/video.mp4")


def _v(**kw):
    return {"codec_type": "video", "codec_name": "h264", "width": 1920, "height": 1080, "avg_frame_rate": "60/1", **kw}


def _a(**kw):
    return {"codec_type": "audio", "codec_name": "aac", **kw}


def test_parse_video_with_audio() -> None:
    m = parse_probe_json({"streams": [_v(), _a()], "format": {"duration": "25.367000"}}, P, 123, 456)
    assert (m.path, m.file_size, m.mtime, m.duration_ms) == (P, 123, 456, 25_367)
    assert (m.width, m.height, m.fps, m.video_codec, m.audio_codec, m.has_audio) == (1920, 1080, 60.0, "h264", "aac", True)


def test_parse_video_without_audio_returns_has_audio_false() -> None:
    m = parse_probe_json({"streams": [_v()], "format": {"duration": "2.0"}}, P, 1, 1)
    assert m.has_audio is False and m.audio_codec is None


def test_parse_audio_only() -> None:
    m = parse_probe_json({"streams": [_a()], "format": {"duration": "1.5"}}, P, 1, 1)
    assert (m.width, m.height, m.fps, m.video_codec, m.has_audio) == (None, None, None, None, True)


def test_parse_ignores_cover_art() -> None:
    cover = _v(codec_name="mjpeg", disposition={"attached_pic": 1})
    m = parse_probe_json({"streams": [cover, _a()], "format": {"duration": "3"}}, P, 1, 1)
    assert m.video_codec is None and m.has_audio is True


@pytest.mark.parametrize(
    ("avg", "r", "expected"),
    [("30000/1001", "30000/1001", 29.97), ("0/0", "25/1", 25.0), ("0/0", "0/0", None), (None, None, None)],
)
def test_parse_fps(avg, r, expected) -> None:
    m = parse_probe_json({"streams": [_v(avg_frame_rate=avg, r_frame_rate=r)], "format": {"duration": "1"}}, P, 1, 1)
    assert m.fps == expected


def test_parse_duration_falls_back_to_stream() -> None:
    m = parse_probe_json({"streams": [_v(), _a(duration="4.25")], "format": {"duration": "N/A"}}, P, 1, 1)
    assert m.duration_ms == 4_250


def test_parse_missing_duration_raises() -> None:
    with pytest.raises(AppError, match="thời lượng"):
        parse_probe_json({"streams": [_v()], "format": {}}, P, 1, 1)


def test_parse_no_media_streams_raises() -> None:
    with pytest.raises(AppError):
        parse_probe_json({"streams": [{"codec_type": "subtitle"}], "format": {"duration": "1"}}, P, 1, 1)


def test_ffprobe_not_found(vn_dir: Path) -> None:
    f = vn_dir / "a.mp4"
    f.write_bytes(b"x")
    with pytest.raises(AppError, match="Không tìm thấy chương trình"):
        FfprobeAdapter(executable="khong_co_ffprobe_nay").probe(f)


def test_missing_file(vn_dir: Path) -> None:
    with pytest.raises(AppError, match="Không tìm thấy tệp"):
        FfprobeAdapter().probe(vn_dir / "không tồn tại.mp4")


# ---------- Chạy ffprobe thật (tệp sinh bằng lavfi, đường dẫn có dấu + khoảng trắng) ----------


@pytest.mark.integration
def test_probe_video_with_audio(make_media) -> None:
    src = make_media("có tiếng.mp4")
    m = FfprobeAdapter().probe(src)
    assert m.path == src.resolve()
    assert (m.width, m.height, m.fps) == (320, 240, 25.0)
    assert (m.video_codec, m.audio_codec, m.has_audio) == ("mpeg4", "aac", True)
    assert abs(m.duration_ms - 2000) <= 100
    assert m.file_size == src.stat().st_size and m.mtime > 0


@pytest.mark.integration
def test_probe_video_without_audio(make_media) -> None:
    m = FfprobeAdapter().probe(make_media("không tiếng.mp4", audio=False))
    assert m.has_audio is False and m.audio_codec is None and m.video_codec == "mpeg4"


@pytest.mark.integration
def test_probe_audio_only_wav(make_media) -> None:
    m = FfprobeAdapter().probe(make_media("chỉ âm thanh.wav", video=False))
    assert m.has_audio is True and m.width is None and m.audio_codec == "pcm_s16le"


@pytest.mark.integration
def test_probe_fake_mp4_raises_vietnamese_error(fake_mp4: Path) -> None:
    with pytest.raises(AppError) as info:
        FfprobeAdapter().probe(fake_mp4)
    assert "Không đọc được tệp" in info.value.user_message
    assert info.value.detail  # chi tiết kỹ thuật để ghi log
