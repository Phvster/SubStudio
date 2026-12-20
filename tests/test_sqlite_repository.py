import sqlite3
from pathlib import Path

import pytest

from app.domain.errors import AppError
from app.domain.models import Cue, CueSource, MediaFile, Project, RunStatus, SegmentationRules, TranscriptionRun
from app.infra.storage.sqlite_repository import SCHEMA_VERSION, SqliteProjectRepository
from app.services.segmentation import build_cues
from tests.fakes import make_segments

RULES = SegmentationRules(max_chars_per_line=37, pause_ms=400)


def _project() -> Project:
    return Project(None, "Dự án thử nghiệm", 1_700_000_000_000, 1_700_000_000_000, RULES, SCHEMA_VERSION)


def _media(path: Path) -> MediaFile:
    return MediaFile(path, 1234, 1_700_000_000_123, 41_317, 1920, 1080, 59.94, "h264", "aac", True)


def _run(model: str = "small") -> TranscriptionRun:
    return TranscriptionRun(None, "faster-whisper", model, None, {"beam_size": 5}, RunStatus.RUNNING, 1_700_000_001_000)


@pytest.fixture
def db(vn_dir: Path) -> Path:
    return vn_dir / "project.db"


@pytest.fixture
def repo(db: Path):
    r = SqliteProjectRepository.create(db, _project())
    yield r
    r.close()


# ---------- tạo / mở ----------


def test_create_and_reopen_roundtrip(db: Path) -> None:
    with SqliteProjectRepository.create(db, _project()) as r:
        r.set_media(_media(db.parent / "video có dấu.mkv"))
    with SqliteProjectRepository.open(db) as r:
        p = r.get_project()
        assert (p.name, p.created_at, p.rules, p.schema_version) == ("Dự án thử nghiệm", 1_700_000_000_000, RULES, 1)
        assert r.get_media() == _media(db.parent / "video có dấu.mkv")


def test_create_refuses_existing_file(db: Path, repo) -> None:
    with pytest.raises(AppError, match="đã chứa một dự án"):
        SqliteProjectRepository.create(db, _project())


def test_open_missing_file(vn_dir: Path) -> None:
    with pytest.raises(AppError, match="Không tìm thấy tệp dự án"):
        SqliteProjectRepository.open(vn_dir / "không có.db")


def test_open_non_database_file(vn_dir: Path) -> None:
    p = vn_dir / "project.db"
    p.write_text("không phải sqlite", encoding="utf-8")
    with pytest.raises(AppError, match="không phải tệp dự án"):
        SqliteProjectRepository.open(p)


def test_open_newer_schema_version(db: Path, repo) -> None:
    repo.close()
    with sqlite3.connect(db) as c:
        c.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    with pytest.raises(AppError, match="phiên bản SubStudio mới hơn"):
        SqliteProjectRepository.open(db)


def test_update_project(repo) -> None:
    p = repo.get_project()
    p.name, p.updated_at, p.rules = "Tên mới", 1_800_000_000_000, SegmentationRules()
    repo.update_project(p)
    got = repo.get_project()
    assert (got.name, got.updated_at, got.rules) == ("Tên mới", 1_800_000_000_000, SegmentationRules())


# ---------- media: một dự án một video ----------


def test_media_only_once(repo, vn_dir: Path) -> None:
    assert repo.get_media() is None
    repo.set_media(_media(vn_dir / "a.mkv"))
    with pytest.raises(AppError, match="đã có video"):
        repo.set_media(_media(vn_dir / "b.mkv"))
    assert repo.get_media().path == vn_dir / "a.mkv"


# ---------- run / segment / cue ----------


def test_complete_run_saves_everything_in_one_go(repo) -> None:
    run = repo.start_run(_run())
    assert run.id is not None and repo.list_runs()[0].status is RunStatus.RUNNING
    segs = make_segments(3)
    cues = build_cues(segs, RULES)
    run.language, run.finished_at, run.elapsed_ms = "vi", 1_700_000_009_000, 8000

    saved = repo.complete_run(run, segs, cues)

    assert [c.id for c in saved] == [c.id for c in repo.list_cues()] and all(c.id for c in saved)
    assert [(c.start_ms, c.end_ms, c.text) for c in repo.list_cues()] == [(c.start_ms, c.end_ms, c.text) for c in cues]
    assert repo.get_segments(run.id) == segs  # segment + word đọc lại y nguyên
    stored = repo.list_runs()[0]
    assert (stored.status, stored.language, stored.elapsed_ms, stored.params) == (RunStatus.DONE, "vi", 8000, {"beam_size": 5})


def test_cue_segment_id_mapped_to_database_id(repo, db: Path) -> None:
    run = repo.start_run(_run())
    segs = make_segments(2)
    repo.complete_run(run, segs, build_cues(segs, RULES))
    with sqlite3.connect(db) as c:
        rows = c.execute(
            "SELECT s.idx FROM cue JOIN segment s ON s.id = cue.segment_id ORDER BY cue.start_ms"
        ).fetchall()
    assert [r[0] for r in rows] == [0, 1]  # mỗi cue trỏ đúng segment chứa từ đầu tiên


def test_failed_save_rolls_back_and_keeps_old_cues(repo) -> None:
    run1 = repo.start_run(_run())
    segs = make_segments(2)
    repo.complete_run(run1, segs, build_cues(segs, RULES))
    old = repo.list_cues()

    run2 = repo.start_run(_run("base"))
    bad = [Cue(None, 5000, 5000, "end = start → vi phạm CHECK", CueSource.AI, 0, False)]
    with pytest.raises(AppError, match="Không lưu được"):
        repo.complete_run(run2, make_segments(2, prefix="mới"), bad)

    assert repo.list_cues() == old
    assert repo.get_segments(run2.id) == []  # không còn segment dở dang
    assert run2.status is RunStatus.RUNNING


def test_rerun_replaces_cues_but_keeps_old_segments(repo) -> None:
    run1 = repo.start_run(_run())
    s1 = make_segments(2, prefix="cũ")
    repo.complete_run(run1, s1, build_cues(s1, RULES))
    run2 = repo.start_run(_run("base"))
    s2 = make_segments(3, prefix="mới")
    repo.complete_run(run2, s2, build_cues(s2, RULES))

    assert all("mới" in c.text for c in repo.list_cues())
    assert repo.get_segments(run1.id) == s1  # kết quả AI cũ vẫn còn (quy ước 3)
    assert [r.status for r in repo.list_runs()] == [RunStatus.DONE, RunStatus.DONE]


@pytest.mark.parametrize("status", [RunStatus.CANCELLED, RunStatus.FAILED])
def test_finish_run_records_status_only(repo, status: RunStatus) -> None:
    run = repo.start_run(_run())
    run.finished_at, run.elapsed_ms = 1_700_000_002_000, 1000
    repo.finish_run(run, status)
    stored = repo.list_runs()[0]
    assert (stored.status, stored.elapsed_ms) == (status, 1000)
    assert repo.list_cues() == [] and repo.get_segments(run.id) == []


def test_finish_run_rejects_done(repo) -> None:
    with pytest.raises(ValueError):
        repo.finish_run(repo.start_run(_run()), RunStatus.DONE)


def test_stale_running_run_marked_failed_on_open(db: Path, repo) -> None:
    repo.start_run(_run())  # ứng dụng "bị tắt ngang" khi đang chạy
    repo.close()
    with SqliteProjectRepository.open(db) as r:
        assert r.list_runs()[0].status is RunStatus.FAILED


# ---------- ràng buộc lược đồ ----------


def test_schema_check_cue_end_after_start(repo, db: Path) -> None:
    with sqlite3.connect(db) as c, pytest.raises(sqlite3.IntegrityError):
        c.execute("INSERT INTO cue (project_id, start_ms, end_ms, text, source) VALUES (1, 100, 100, 'x', 'ai')")


def test_schema_check_source_and_status_values(repo, db: Path) -> None:
    with sqlite3.connect(db) as c:
        with pytest.raises(sqlite3.IntegrityError):
            c.execute("INSERT INTO cue (project_id, start_ms, end_ms, text, source) VALUES (1, 0, 10, 'x', 'robot')")
        with pytest.raises(sqlite3.IntegrityError):
            c.execute(
                "INSERT INTO transcription_run (project_id, engine, model_name, status, started_at) "
                "VALUES (1, 'e', 'm', 'paused', 0)"
            )


def test_delete_project_cascades(repo, db: Path, vn_dir: Path) -> None:
    repo.set_media(_media(vn_dir / "a.mkv"))
    run = repo.start_run(_run())
    segs = make_segments(2)
    repo.complete_run(run, segs, build_cues(segs, RULES))
    repo.close()
    with sqlite3.connect(db) as c:
        c.execute("PRAGMA foreign_keys = ON")
        c.execute("DELETE FROM project")
        counts = [c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ("media_file", "transcription_run", "segment", "word", "cue")]  # fmt: skip
    assert counts == [0, 0, 0, 0, 0]


def test_repository_usable_from_worker_thread(repo) -> None:
    import threading

    result: list[int] = []
    t = threading.Thread(target=lambda: result.append(repo.start_run(_run()).id))
    t.start()
    t.join()
    assert result and repo.list_runs()[0].id == result[0]
