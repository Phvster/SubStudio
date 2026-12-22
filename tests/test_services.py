"""Test lớp dịch vụ với infra giả (FakeProbe/FakeExtractor/FakeAsrEngine) + SQLite thật trong thư mục tạm."""

import os
from pathlib import Path

import pytest

from app.domain.errors import AppError, OperationCancelled
from app.domain.models import Project, RunStatus, SegmentationRules
from app.infra.storage.sqlite_repository import SqliteProjectRepository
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
    ctx = projects.create_project(vn_dir / "Dự án 1", "Dự án một", media.probe_for_import(video))
    yield {"clock": clock, "probe": probe, "extractor": extractor, "media": media, "projects": projects, "ctx": ctx}
    ctx.close()


def _service(env, engine: FakeAsrEngine) -> TranscriptionService:
    return TranscriptionService(env["media"], engine, clock=env["clock"])


# ---------- ProjectService ----------


def test_create_project_layout(env, video: Path) -> None:
    ctx = env["ctx"]
    assert ctx.db_path.is_file() and ctx.cache_dir.is_dir() and ctx.exports_dir.is_dir()
    assert ctx.project.name == "Dự án một"
    assert ctx.repo.get_media() is not None and ctx.repo.get_media().path == video.resolve()  # B2: không rỗng


def test_create_project_refuses_existing_project(env, video: Path) -> None:
    with pytest.raises(AppError, match="đã chứa một dự án"):
        env["projects"].create_project(env["ctx"].folder, "Trùng", env["media"].probe_for_import(video))


def test_create_project_requires_name(env, vn_dir: Path, video: Path) -> None:
    with pytest.raises(AppError, match="tên dự án"):
        env["projects"].create_project(vn_dir / "khác", "   ", env["media"].probe_for_import(video))
    assert not (vn_dir / "khác").exists()


# ---------- B2: không còn dự án rỗng ----------


def test_probe_for_import_rejects_video_without_audio(env, video: Path) -> None:
    env["probe"].has_audio = False
    with pytest.raises(AppError, match="không có âm thanh"):
        env["media"].probe_for_import(video)


def test_probe_for_import_missing_file(env, vn_dir: Path) -> None:
    with pytest.raises(AppError, match="Không tìm thấy tệp video"):
        env["media"].probe_for_import(vn_dir / "không có.mp4")
    assert env["probe"].calls == 1  # chỉ lần probe của fixture; tệp thiếu không gọi ffprobe


def test_create_project_rejects_media_without_audio(env, vn_dir: Path, video: Path) -> None:
    env["probe"].has_audio = False
    silent_media = env["probe"].probe(video)
    with pytest.raises(AppError, match="không có âm thanh"):
        env["projects"].create_project(vn_dir / "Câm", "Câm", silent_media)
    assert not (vn_dir / "Câm").exists()  # kiểm tra trước khi tạo thư mục


def test_create_project_failure_removes_new_folder(env, vn_dir: Path, video: Path, monkeypatch) -> None:
    def boom(*args, **kwargs):
        raise RuntimeError("đĩa đầy")

    monkeypatch.setattr(SqliteProjectRepository, "create", boom)
    with pytest.raises(RuntimeError):
        env["projects"].create_project(vn_dir / "Hỏng" / "sâu", "Hỏng", env["media"].probe_for_import(video))
    assert not (vn_dir / "Hỏng" / "sâu").exists()


def test_create_project_failure_keeps_existing_folder_contents(env, vn_dir: Path, video: Path, monkeypatch) -> None:
    existing = vn_dir / "Có sẵn"
    existing.mkdir()
    (existing / "ghi chú.txt").write_text("của người dùng", encoding="utf-8")
    monkeypatch.setattr(SqliteProjectRepository, "create", lambda *a, **k: (_ for _ in ()).throw(RuntimeError()))
    with pytest.raises(RuntimeError):
        env["projects"].create_project(existing, "X", env["media"].probe_for_import(video))
    assert sorted(p.name for p in existing.iterdir()) == ["ghi chú.txt"]


def test_project_and_media_written_in_one_transaction(vn_dir: Path, video: Path) -> None:
    """Lỗi khi ghi video (vi phạm CHECK duration_ms > 0) → không để lại project.db chỉ có dự án."""
    bad = FakeProbe().probe(video)
    object.__setattr__(bad, "duration_ms", 0)  # vượt qua kiểm tra của dataclass để chạm CHECK trong SQLite
    db = vn_dir / "tx" / "project.db"
    project = Project(None, "tx", 1, 1, SegmentationRules(), 1)
    with pytest.raises(Exception):
        SqliteProjectRepository.create(db, project, bad)
    assert not db.exists()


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


@pytest.fixture
def legacy_ctx(vn_dir: Path):
    """Dự án tạo ở Vòng 1: chưa có video."""
    folder = vn_dir / "Dự án cũ"
    repo = SqliteProjectRepository.create(folder / "project.db", Project(None, "cũ", 1, 1, SegmentationRules(), 1))
    from app.services.project_service import ProjectContext

    ctx = ProjectContext(folder, repo)
    yield ctx
    ctx.close()


def test_import_media_once(env, legacy_ctx, video: Path, vn_dir: Path) -> None:
    media = env["media"].import_media(legacy_ctx, video)
    assert legacy_ctx.repo.get_media() == media
    other = vn_dir / "khác.mp4"
    other.write_bytes(b"1")
    with pytest.raises(AppError, match="đã có video"):
        env["media"].import_media(legacy_ctx, other)
    with pytest.raises(AppError, match="đã có video"):
        env["media"].import_media(env["ctx"], other)  # dự án mới đã gắn video từ lúc tạo


def test_import_media_without_audio_rejected(env, legacy_ctx, video: Path) -> None:
    env["probe"].has_audio = False
    with pytest.raises(AppError, match="không có âm thanh"):
        env["media"].import_media(legacy_ctx, video)
    assert legacy_ctx.repo.get_media() is None


def test_ensure_audio_uses_cache(env, video: Path) -> None:
    p1 = env["media"].ensure_audio(env["ctx"])
    p2 = env["media"].ensure_audio(env["ctx"])
    assert p1 == p2 == env["ctx"].audio_path and env["extractor"].calls == 1


def test_ensure_audio_source_missing(env, video: Path) -> None:
    video.unlink()
    with pytest.raises(AppError, match="Không tìm thấy video gốc"):
        env["media"].ensure_audio(env["ctx"])


def test_ensure_audio_source_changed(env, video: Path) -> None:
    video.write_bytes(b"\x01" * 4096)
    with pytest.raises(AppError, match="đã bị thay đổi"):
        env["media"].ensure_audio(env["ctx"])


def test_ensure_audio_without_media(env, legacy_ctx) -> None:
    with pytest.raises(AppError, match="chưa có video"):
        env["media"].ensure_audio(legacy_ctx)


# ---------- TranscriptionService ----------


def test_transcription_success(env, video: Path) -> None:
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
    with pytest.raises(OperationCancelled):
        _service(env, FakeAsrEngine()).run(env["ctx"], "small", "vi", should_cancel=lambda: True)
    assert env["ctx"].repo.list_runs()[0].status is RunStatus.CANCELLED


def test_transcription_engine_failure(env, video: Path) -> None:
    with pytest.raises(AppError, match="thất bại giữa chừng"):
        _service(env, FakeAsrEngine(make_segments(4), fail_after=2)).run(env["ctx"], "small", "vi")
    assert env["ctx"].repo.list_runs()[0].status is RunStatus.FAILED
    assert env["ctx"].repo.list_cues() == []


def test_transcription_unexpected_error_wrapped(env, video: Path) -> None:

    class Boom(FakeAsrEngine):
        def load(self, model_name: str) -> None:
            raise MemoryError("hết RAM")

    with pytest.raises(AppError, match="lỗi không mong muốn"):
        _service(env, Boom()).run(env["ctx"], "medium", "vi")
    assert env["ctx"].repo.list_runs()[0].status is RunStatus.FAILED


def test_transcription_without_media_records_nothing(env, legacy_ctx) -> None:
    with pytest.raises(AppError, match="chưa có video"):
        _service(env, FakeAsrEngine()).run(legacy_ctx, "small", "vi")
    assert legacy_ctx.repo.list_runs() == []


def test_transcription_empty_result(env, video: Path) -> None:
    result = _service(env, FakeAsrEngine([])).run(env["ctx"], "small", None)
    assert result.run.status is RunStatus.DONE and result.cues == []


def test_data_survives_reopen(env, video: Path) -> None:
    result = _service(env, FakeAsrEngine(make_segments(3))).run(env["ctx"], "small", "vi")
    folder = env["ctx"].folder
    env["ctx"].close()
    env["ctx"] = env["projects"].open_project(folder)  # "đóng app, mở lại dự án"
    assert env["ctx"].repo.list_cues() == result.cues
    assert env["ctx"].repo.get_media().path == video.resolve()


# ---------- ExportService ----------


@pytest.mark.parametrize("fmt", ["srt", "vtt", ".SRT"])
def test_export_default_path(env, video: Path, fmt: str) -> None:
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
    _service(env, FakeAsrEngine()).run(env["ctx"], "small", "vi")
    dst = vn_dir / "nơi khác" / "kết quả.srt"
    assert ExportService().export(env["ctx"], "srt", dst) == dst and dst.is_file()


def test_export_without_cues(env) -> None:
    with pytest.raises(AppError, match="chưa có phụ đề"):
        ExportService().export(env["ctx"], "srt")


def test_export_unknown_format(env, video: Path) -> None:
    _service(env, FakeAsrEngine()).run(env["ctx"], "small", "vi")
    with pytest.raises(AppError, match="chưa được hỗ trợ"):
        ExportService().export(env["ctx"], "sub")  # v1.1: ASS đã được hỗ trợ


@pytest.mark.skipif(os.name != "nt", reason="Quyền ghi kiểu Windows")
def test_export_to_unwritable_location(env, video: Path, vn_dir: Path) -> None:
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


# ---------- Từ điển dự án (Vòng 2, A3) ----------


def test_set_vocabulary_normalizes_and_persists(env) -> None:
    saved = env["projects"].set_vocabulary(env["ctx"], "Rizin, Sekihara\nrizin; Akira  Shibata")
    assert saved == ["Rizin", "Sekihara", "Akira Shibata"]
    assert env["projects"].get_vocabulary(env["ctx"]) == saved


def test_set_vocabulary_rejects_paragraph(env) -> None:
    with pytest.raises(AppError, match="Từ điển không hợp lệ"):
        env["projects"].set_vocabulary(env["ctx"], "x" * 200)


def test_transcription_passes_vocabulary_and_records_params(env) -> None:
    env["projects"].set_vocabulary(env["ctx"], "Rizin, Sekihara, Hamada, Akira Shibata, Chiba")
    engine = FakeAsrEngine(make_segments(2))
    result = _service(env, engine).run(env["ctx"], "small", "vi")
    call = engine.transcribe_calls[0]
    assert call["hotwords"] == "Rizin, Sekihara, Hamada, Akira Shibata, Chiba"
    assert call["initial_prompt"] == "Rizin, Sekihara, Hamada, Akira Shibata, Chiba."
    stored = env["ctx"].repo.list_runs()[-1].params
    assert stored == result.run.params
    assert stored["hotwords"] == call["hotwords"] and stored["vocabulary_mode"] == "both"
    assert stored["vocabulary_terms"] == ["Rizin", "Sekihara", "Hamada", "Akira Shibata", "Chiba"]


def test_transcription_hint_mode_hotwords_only(env) -> None:
    from app.domain.vocabulary import HintMode

    env["projects"].set_vocabulary(env["ctx"], "Rizin")
    engine = FakeAsrEngine(make_segments(1))
    _service(env, engine).run(env["ctx"], "small", "vi", hint_mode=HintMode.HOTWORDS)
    assert engine.transcribe_calls[0]["initial_prompt"] is None and engine.transcribe_calls[0]["hotwords"] == "Rizin"


def test_transcription_without_vocabulary_sends_no_hints(env) -> None:
    engine = FakeAsrEngine(make_segments(1))
    result = _service(env, engine).run(env["ctx"], "small", "vi")
    assert engine.transcribe_calls[0]["initial_prompt"] is None and engine.transcribe_calls[0]["hotwords"] is None
    assert "hotwords" not in result.run.params and result.run.params["vocabulary_terms"] == []


# ---------- Liên kết lại video (Vòng 3, C1) ----------


def _reopen(env, ctx):
    folder = ctx.folder
    ctx.close()
    return env["projects"].open_project(folder)


def test_media_status_ok_missing_changed(env, video: Path) -> None:
    from app.services.media_service import MediaStatus

    media, ctx = env["media"], env["ctx"]
    assert media.media_status(ctx) is MediaStatus.OK
    video.write_bytes(b"\x01" * 4096)  # cùng chỗ, khác kích thước
    assert media.media_status(ctx) is MediaStatus.CHANGED
    video.unlink()
    assert media.media_status(ctx) is MediaStatus.MISSING
    with pytest.raises(AppError, match="Không tìm thấy video gốc"):
        media.require_media(ctx)


def test_relink_moved_video_updates_path_in_db(env, video: Path, vn_dir: Path) -> None:
    from app.services.media_service import MediaStatus

    media, ctx = env["media"], env["ctx"]
    media.ensure_audio(ctx)
    moved = vn_dir / "thư mục khác" / "video gốc.mp4"
    moved.parent.mkdir()
    video.rename(moved)
    assert media.media_status(ctx) is MediaStatus.MISSING
    result = media.relink_media(ctx, moved)
    relinked_at = env["clock"].t
    assert result.path == moved.resolve() and media.media_status(ctx) is MediaStatus.OK
    assert ctx.audio_path.is_file()  # cùng tệp (cùng kích thước) → giữ cache âm thanh
    ctx2 = _reopen(env, ctx)  # lưu bền: mở lại vẫn đúng đường dẫn mới
    try:
        assert ctx2.repo.get_media().path == moved.resolve()
        assert ctx2.project.updated_at == relinked_at
        assert media.require_media(ctx2).path == moved.resolve()
    finally:
        env["ctx"] = ctx2


def test_relink_renamed_video_with_other_size_clears_audio_cache(env, video: Path, vn_dir: Path) -> None:
    media, ctx = env["media"], env["ctx"]
    media.ensure_audio(ctx)
    renamed = vn_dir / "đổi tên.mp4"
    renamed.write_bytes(b"\x00" * 3000)  # vd. xuất lại cùng nội dung, khác kích thước
    video.unlink()
    media.relink_media(ctx, renamed)
    assert not ctx.audio_path.exists()
    assert ctx.repo.get_media().file_size == 3000


def test_relink_rejects_other_duration_or_no_audio_and_keeps_project(env, video: Path, vn_dir: Path) -> None:
    media, ctx, probe = env["media"], env["ctx"], env["probe"]
    original = ctx.repo.get_media()
    other = vn_dir / "video khác.mp4"
    other.write_bytes(b"\x00" * 2048)
    probe.duration_ms = original.duration_ms + 101
    with pytest.raises(AppError, match="lệch 0,10 s"):
        media.relink_media(ctx, other)
    probe.duration_ms = original.duration_ms - 100  # đúng ngưỡng ±100 ms → nhận
    probe.has_audio = False
    with pytest.raises(AppError, match="không có âm thanh"):
        media.relink_media(ctx, other)
    with pytest.raises(AppError, match="Không tìm thấy tệp"):
        media.relink_media(ctx, vn_dir / "không có.mp4")
    assert ctx.repo.get_media() == original
    probe.has_audio = True
    assert media.relink_media(ctx, other).path == other.resolve()


def test_relink_problem_messages() -> None:
    from app.domain.models import MediaFile
    from app.services.media_service import relink_problem

    base = MediaFile(Path("a.mp4"), 1, 1, 41_317, 1920, 1080, 60.0, "h264", "aac", True)
    from dataclasses import replace

    assert relink_problem(base, replace(base, duration_ms=41_417)) is None
    assert "lệch" in relink_problem(base, replace(base, duration_ms=41_418))
    assert "âm thanh" in relink_problem(base, replace(base, has_audio=False, audio_codec=None))


# ---------- Tải mô hình lần đầu (Vòng 3, E1) ----------


def test_download_model_reports_megabytes(env) -> None:
    engine = FakeAsrEngine()
    events: list[tuple[float | None, str]] = []
    _service(env, engine).download_model("medium", on_progress=lambda f, m: events.append((f, m)))
    assert events[0][0] is None and "kết nối" in events[0][1]
    assert events[-1][0] == 1.0 and "medium: 4/4 MB" in events[-1][1]
    assert engine.is_downloaded("medium")


def test_download_model_cancel_and_error(env) -> None:
    from app.domain.errors import OperationCancelled

    engine = FakeAsrEngine()
    with pytest.raises(OperationCancelled):
        _service(env, engine).download_model("medium", should_cancel=lambda: True)
    engine.download_error = AppError("Không tải được mô hình 'medium'. Lần đầu dùng một mô hình cần kết nối Internet")
    with pytest.raises(AppError, match="Internet"):
        _service(env, engine).download_model("medium")
    assert not engine.is_downloaded("medium")


def test_huggingface_telemetry_disabled() -> None:
    """CLAUDE.md cấm telemetry: biến phải được đặt khi nạp engine, trước khi huggingface_hub được import."""
    import subprocess
    import sys

    code = ("import app.infra.asr.faster_whisper_engine, huggingface_hub.constants as c; "
            "print(c.HF_HUB_DISABLE_TELEMETRY)")  # fmt: skip
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "True"


# ---------- v1.1 A2: quy tắc phụ đề, VAD ----------


def test_update_rules_persists_without_touching_cues(env) -> None:
    from app.domain.rules import build_rules

    ctx, projects = env["ctx"], env["projects"]
    _service(env, FakeAsrEngine(make_segments(3))).run(ctx, "small", None)
    cues_before = ctx.repo.list_cues()
    rules = build_rules(max_chars_per_line=37, max_lines=2, min_duration_ms=1000, max_duration_ms=6000, max_cps=15.0,
                        min_gap_ms=120, pause_ms=400)  # fmt: skip
    saved = projects.update_rules(ctx, rules)
    reopened = projects.open_project(ctx.folder)
    try:
        assert reopened.project.rules == rules
        assert reopened.repo.list_cues() == cues_before  # không chia lại dòng phụ đề
    finally:
        reopened.close()
    assert ctx.project.updated_at == saved.updated_at == env["clock"].t


def test_vad_flag_reaches_engine_and_run_params(env) -> None:
    engine = FakeAsrEngine(make_segments(2))
    result = _service(env, engine).run(env["ctx"], "small", None, vad_filter=False)
    assert engine.transcribe_calls[-1]["vad_filter"] is False
    assert result.run.params["vad_filter"] is False
    assert env["ctx"].repo.list_runs()[-1].params["vad_filter"] is False


# ---------- v1.1 A6: xuất video có phụ đề ----------


def test_video_export_renders_ass_with_style(env) -> None:
    from app.domain.models import SubtitleStyle
    from app.services.video_export_service import VideoExportService
    from tests.fakes import FakeHardsubRenderer

    _service(env, FakeAsrEngine(make_segments(3))).run(env["ctx"], "small", None)
    renderer = FakeHardsubRenderer()
    svc = VideoExportService(renderer)
    ctx = env["ctx"]
    assert svc.default_path(ctx).name == "video gốc_phu-de.mp4"
    events: list = []
    out = svc.export(ctx, ctx.exports_dir / "kết quả.mkv", SubtitleStyle(font_size=72), on_progress=lambda f, m: events.append(f))
    assert out.suffix == ".mp4" and out.read_bytes() == b"mp4"  # luôn MP4
    call = renderer.calls[0]
    assert call["src"] == ctx.repo.get_media().path and "Style: Default,Arial,72," in call["ass"]
    assert call["ass"].count("Dialogue:") == len(ctx.repo.list_cues()) and events[-1] == 1.0


def test_video_export_refuses_without_cues_or_over_source(env, video: Path) -> None:
    from app.services.video_export_service import VideoExportService
    from tests.fakes import FakeHardsubRenderer

    svc = VideoExportService(FakeHardsubRenderer())
    with pytest.raises(AppError, match="chưa có phụ đề"):
        svc.export(env["ctx"], env["ctx"].exports_dir / "a.mp4")
    _service(env, FakeAsrEngine(make_segments(2))).run(env["ctx"], "small", None)
    with pytest.raises(AppError, match="ghi đè lên video gốc"):
        svc.export(env["ctx"], video.with_suffix(".mp4") if video.suffix == ".mp4" else video)
