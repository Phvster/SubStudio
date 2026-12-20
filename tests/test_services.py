"""Test lớp dịch vụ với infra giả (FakeProbe/FakeExtractor/FakeAsrEngine) + SQLite thật trong thư mục tạm."""

import os
from pathlib import Path

import pytest

from app.domain.errors import AppError, OperationCancelled
from app.domain.models import RunStatus
from app.infra.subtitles.srt_parser import read_srt
from app.services.export_service import ExportService, safe_filename
from app.services.media_service import MediaService
from app.services.project_service import ProjectService
from app.services.transcription_service import TranscriptionService
from tests.fakes import FakeAsrEngine, FakeExtractor, FakeProbe, make_segments


class Clock:
    def __init__(self) -> None:
        self.t = 1_700_000_000_000

    def __call__(self) -> int:
        self.t += 1000
        return self.t


@pytest.fixture
def video(vn_dir: Path) -> Path:
    p = vn_dir / "video gốc.mp4"
    p.write_bytes(b"\x00" * 2048)
    return p


@pytest.fixture
def env(vn_dir: Path, video: Path):
    clock = Clock()
    probe, extractor = FakeProbe(), FakeExtractor()
    media = MediaService(probe, extractor, clock=clock)
    projects = ProjectService(clock=clock)
    ctx = projects.create_project(vn_dir / "Dự án 1", "Dự án một")
    yield {"clock": clock, "probe": probe, "extractor": extractor, "media": media, "projects": projects, "ctx": ctx}
    ctx.close()


def _service(env, engine: FakeAsrEngine) -> TranscriptionService:
    return TranscriptionService(env["media"], engine, clock=env["clock"])


# ---------- ProjectService ----------


def test_create_project_layout(env) -> None:
    ctx = env["ctx"]
    assert ctx.db_path.is_file() and ctx.cache_dir.is_dir() and ctx.exports_dir.is_dir()
    assert ctx.project.name == "Dự án một"


def test_create_project_refuses_existing_project(env) -> None:
    with pytest.raises(AppError, match="đã chứa một dự án"):
        env["projects"].create_project(env["ctx"].folder, "Trùng")


def test_create_project_requires_name(env, vn_dir: Path) -> None:
    with pytest.raises(AppError, match="tên dự án"):
        env["projects"].create_project(vn_dir / "khác", "   ")


def test_open_project_by_folder_or_db_file(env) -> None:
    folder = env["ctx"].folder
    for target in (folder, folder / "project.db"):
        ctx = env["projects"].open_project(target)
        assert ctx.project.name == "Dự án một"
        ctx.close()


def test_open_project_missing(env, vn_dir: Path) -> None:
    with pytest.raises(AppError, match="Không tìm thấy dự án"):
        env["projects"].open_project(vn_dir / "không có")


# ---------- MediaService ----------


def test_import_media_once(env, video: Path, vn_dir: Path) -> None:
    media = env["media"].import_media(env["ctx"], video)
    assert env["ctx"].repo.get_media() == media
    other = vn_dir / "khác.mp4"
    other.write_bytes(b"1")
    with pytest.raises(AppError, match="đã có video"):
        env["media"].import_media(env["ctx"], other)


def test_import_media_without_audio_rejected(env, video: Path) -> None:
    env["probe"].has_audio = False
    with pytest.raises(AppError, match="không có âm thanh"):
        env["media"].import_media(env["ctx"], video)
    assert env["ctx"].repo.get_media() is None


def test_ensure_audio_uses_cache(env, video: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    p1 = env["media"].ensure_audio(env["ctx"])
    p2 = env["media"].ensure_audio(env["ctx"])
    assert p1 == p2 == env["ctx"].audio_path and env["extractor"].calls == 1


def test_ensure_audio_source_missing(env, video: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    video.unlink()
    with pytest.raises(AppError, match="Không tìm thấy video gốc"):
        env["media"].ensure_audio(env["ctx"])


def test_ensure_audio_source_changed(env, video: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    video.write_bytes(b"\x01" * 4096)
    with pytest.raises(AppError, match="đã bị thay đổi"):
        env["media"].ensure_audio(env["ctx"])


def test_ensure_audio_without_media(env) -> None:
    with pytest.raises(AppError, match="chưa có video"):
        env["media"].ensure_audio(env["ctx"])


# ---------- TranscriptionService ----------


def test_transcription_success(env, video: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    engine = FakeAsrEngine(make_segments(3))
    events: list[tuple[float | None, str]] = []

    result = _service(env, engine).run(env["ctx"], "small", None, on_progress=lambda f, m: events.append((f, m)))

    assert result.run.status is RunStatus.DONE and result.run.language == "vi"
    assert result.segment_count == 3 and result.cues and all(c.id for c in result.cues)
    assert env["ctx"].repo.list_cues() == result.cues
    assert engine.loaded == ["small"] and engine.transcribe_calls[0]["audio"] == env["ctx"].audio_path
    assert set(result.timings_ms) == {"extract", "load", "asr", "segmentation", "save"}
    # Tiến trình: nạp mô hình ở chế độ chờ (None), các giá trị số không giảm và kết thúc ở 1.0.
    assert (None, "Đang nạp mô hình small…") in events
    numbers = [f for f, _ in events if f is not None]
    assert numbers == sorted(numbers) and numbers[-1] == 1.0
    stored = env["ctx"].repo.list_runs()[0]
    assert stored.params["language_requested"] is None and stored.elapsed_ms is not None


def test_transcription_cancel_keeps_old_data(env, video: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    _service(env, FakeAsrEngine(make_segments(2, prefix="cũ"))).run(env["ctx"], "small", "vi")
    old = env["ctx"].repo.list_cues()

    flag = {"cancel": False}
    engine = FakeAsrEngine(make_segments(5, prefix="mới"), on_each=lambda i: flag.update(cancel=i >= 1))
    with pytest.raises(OperationCancelled):
        _service(env, engine).run(env["ctx"], "base", "vi", should_cancel=lambda: flag["cancel"])

    assert env["ctx"].repo.list_cues() == old
    runs = env["ctx"].repo.list_runs()
    assert [r.status for r in runs] == [RunStatus.DONE, RunStatus.CANCELLED]
    assert env["ctx"].repo.get_segments(runs[1].id) == [] and runs[1].elapsed_ms is not None


def test_transcription_cancel_during_extraction(env, video: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    with pytest.raises(OperationCancelled):
        _service(env, FakeAsrEngine()).run(env["ctx"], "small", "vi", should_cancel=lambda: True)
    assert env["ctx"].repo.list_runs()[0].status is RunStatus.CANCELLED


def test_transcription_engine_failure(env, video: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    with pytest.raises(AppError, match="thất bại giữa chừng"):
        _service(env, FakeAsrEngine(make_segments(4), fail_after=2)).run(env["ctx"], "small", "vi")
    assert env["ctx"].repo.list_runs()[0].status is RunStatus.FAILED
    assert env["ctx"].repo.list_cues() == []


def test_transcription_unexpected_error_wrapped(env, video: Path) -> None:
    env["media"].import_media(env["ctx"], video)

    class Boom(FakeAsrEngine):
        def load(self, model_name: str) -> None:
            raise MemoryError("hết RAM")

    with pytest.raises(AppError, match="lỗi không mong muốn"):
        _service(env, Boom()).run(env["ctx"], "medium", "vi")
    assert env["ctx"].repo.list_runs()[0].status is RunStatus.FAILED


def test_transcription_without_media_records_nothing(env) -> None:
    with pytest.raises(AppError, match="chưa có video"):
        _service(env, FakeAsrEngine()).run(env["ctx"], "small", "vi")
    assert env["ctx"].repo.list_runs() == []


def test_transcription_empty_result(env, video: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    result = _service(env, FakeAsrEngine([])).run(env["ctx"], "small", None)
    assert result.run.status is RunStatus.DONE and result.cues == []


def test_data_survives_reopen(env, video: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    result = _service(env, FakeAsrEngine(make_segments(3))).run(env["ctx"], "small", "vi")
    folder = env["ctx"].folder
    env["ctx"].close()
    env["ctx"] = env["projects"].open_project(folder)  # "đóng app, mở lại dự án"
    assert env["ctx"].repo.list_cues() == result.cues
    assert env["ctx"].repo.get_media().path == video.resolve()


# ---------- ExportService ----------


@pytest.mark.parametrize("fmt", ["srt", "vtt", ".SRT"])
def test_export_default_path(env, video: Path, fmt: str) -> None:
    env["media"].import_media(env["ctx"], video)
    result = _service(env, FakeAsrEngine(make_segments(2))).run(env["ctx"], "small", "vi")
    path = ExportService().export(env["ctx"], fmt)
    ext = fmt.lower().lstrip(".")
    assert path == env["ctx"].exports_dir / f"video gốc.{ext}"
    content = path.read_text(encoding="utf-8")
    assert (content.startswith("WEBVTT") if ext == "vtt" else content.startswith("1\n"))
    if ext == "srt":
        assert [(c.start_ms, c.end_ms, c.text) for c in read_srt(path)] == [
            (c.start_ms, c.end_ms, c.text) for c in result.cues
        ]


def test_export_custom_path(env, video: Path, vn_dir: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    _service(env, FakeAsrEngine()).run(env["ctx"], "small", "vi")
    dst = vn_dir / "nơi khác" / "kết quả.srt"
    assert ExportService().export(env["ctx"], "srt", dst) == dst and dst.is_file()


def test_export_without_cues(env) -> None:
    with pytest.raises(AppError, match="chưa có phụ đề"):
        ExportService().export(env["ctx"], "srt")


def test_export_unknown_format(env, video: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    _service(env, FakeAsrEngine()).run(env["ctx"], "small", "vi")
    with pytest.raises(AppError, match="chưa được hỗ trợ"):
        ExportService().export(env["ctx"], "ass")


@pytest.mark.skipif(os.name != "nt", reason="Quyền ghi kiểu Windows")
def test_export_to_unwritable_location(env, video: Path, vn_dir: Path) -> None:
    env["media"].import_media(env["ctx"], video)
    _service(env, FakeAsrEngine()).run(env["ctx"], "small", "vi")
    blocker = vn_dir / "là tệp"
    blocker.write_text("x", encoding="utf-8")
    with pytest.raises(AppError, match="Không ghi được tệp phụ đề"):
        ExportService().export(env["ctx"], "srt", blocker / "con.srt")  # thư mục cha là một tệp


@pytest.mark.parametrize(
    ("name", "expected"),
    [("Video: tập 1?", "Video_ tập 1_"), ("a/b\\c", "a_b_c"), ("CON", "phu_de"), ("  ...  ", "phu_de"), ("bình thường", "bình thường")],
)
def test_safe_filename(name: str, expected: str) -> None:
    assert safe_filename(name) == expected
