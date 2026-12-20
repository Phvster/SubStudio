"""EditController + QUndoStack (Vòng 2, C3): mỗi lệnh hoàn tác/làm lại qua QUndoStack và lưu xuống SQLite."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.domain.models import Cue, CueSource  # noqa: E402
from app.services.editing_service import EditingService  # noqa: E402
from app.services.media_service import MediaService  # noqa: E402
from app.services.project_service import ProjectService  # noqa: E402
from app.services.transcription_service import TranscriptionService  # noqa: E402
from app.ui.editing_controller import EditController  # noqa: E402
from tests.fakes import FakeAsrEngine, FakeExtractor, FakeProbe, make_segments  # noqa: E402


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])  # type: ignore[return-value]


@pytest.fixture
def env(qapp, vn_dir: Path):
    video = vn_dir / "video.mp4"
    video.write_bytes(b"\x00" * 2048)
    media = MediaService(FakeProbe(), FakeExtractor())
    projects = ProjectService()
    ctx = projects.create_project(vn_dir / "Dự án", "Dự án", media.probe_for_import(video))
    TranscriptionService(media, FakeAsrEngine(make_segments(3))).run(ctx, "small", "vi")
    holder: dict = {"ctx": ctx, "errors": [], "focus": []}
    ctl = EditController(EditingService, lambda: holder["ctx"], lambda m, d: holder["errors"].append(m))
    ctl.cuesChanged.connect(holder["focus"].append)
    holder["ctl"] = ctl
    yield holder
    holder["ctx"].close()


def _cues(h) -> list[Cue]:
    return h["ctx"].repo.list_cues()


@pytest.mark.parametrize(
    "operation",
    ["edit_text", "set_timing", "split", "merge", "insert_at", "delete", "shift", "mark_reviewed"],
)
def test_every_command_undo_redo_persisted(env, operation: str) -> None:
    ctl: EditController = env["ctl"]
    if operation == "mark_reviewed":  # cần một dòng có cờ ⚠
        env["ctx"].repo.apply_cue_changes([], [Cue(None, 50_000, 51_000, "x", needs_review=True)])
    original = _cues(env)
    c0, c1 = original[0], original[1]
    ok = {
        "edit_text": lambda: ctl.edit_text(c0, "chữ mới"),
        "set_timing": lambda: ctl.set_timing(c0, c0.start_ms + 50, c0.end_ms),
        "split": lambda: ctl.split(c0, c0.text.index("từ02")),
        "merge": lambda: ctl.merge(c0, c1),
        "insert_at": lambda: ctl.insert_at(original, c0.end_ms + 100, 60_000),
        "delete": lambda: ctl.delete(c1),
        "shift": lambda: ctl.shift(original, 1_000),
        "mark_reviewed": lambda: ctl.mark_reviewed(original[-1]),
    }[operation]()
    assert ok and env["errors"] == []
    done = _cues(env)
    assert done != original and ctl.stack.count() == 1 and ctl.stack.canUndo()

    ctl.stack.undo()
    assert _cues(env) == original
    ctl.stack.redo()
    assert _cues(env) == done  # làm lại: cùng id, cùng nội dung
    ctl.stack.undo()
    ctl.stack.redo()
    assert _cues(env) == done
    log = [a for _, a, _, _ in env["ctx"].repo.list_edit_log()]
    assert log == ["do", "undo", "redo", "undo", "redo"]
    assert env["focus"]  # bảng được báo nạp lại sau mỗi bước


def test_chain_of_commands_undo_all(env) -> None:
    ctl: EditController = env["ctl"]
    original = _cues(env)
    ctl.edit_text(original[0], "một")
    ctl.split(_cues(env)[1], _cues(env)[1].text.index("từ12"))
    ctl.delete(_cues(env)[-1])
    ctl.merge(_cues(env)[0], _cues(env)[1])
    assert ctl.stack.count() == 4
    final = _cues(env)
    for _ in range(4):
        ctl.stack.undo()
    assert _cues(env) == original
    for _ in range(4):
        ctl.stack.redo()
    assert _cues(env) == final


def test_nudges_merge_into_one_undo_step(env) -> None:
    ctl: EditController = env["ctl"]
    cue = _cues(env)[0]
    for i in range(1, 6):
        current = next(c for c in _cues(env) if c.id == cue.id)
        assert ctl.set_timing(current, current.start_ms + 100, current.end_ms, nudge=True)
    assert ctl.stack.count() == 1
    assert next(c for c in _cues(env) if c.id == cue.id).start_ms == cue.start_ms + 500
    ctl.stack.undo()
    assert next(c for c in _cues(env) if c.id == cue.id) == cue


def test_nudges_on_different_cues_do_not_merge(env) -> None:
    ctl: EditController = env["ctl"]
    a, b = _cues(env)[0], _cues(env)[1]
    ctl.set_timing(a, a.start_ms + 100, a.end_ms, nudge=True)
    ctl.set_timing(b, b.start_ms + 100, b.end_ms, nudge=True)
    ctl.set_timing(b, b.start_ms + 100, b.end_ms, nudge=False)  # sửa giờ thường không gộp
    assert ctl.stack.count() == 3


def test_invalid_edit_shows_vietnamese_error_and_pushes_nothing(env) -> None:
    ctl: EditController = env["ctl"]
    c = _cues(env)[0]
    assert not ctl.set_timing(c, c.end_ms, c.start_ms)
    assert env["errors"] == ["Thời điểm kết thúc phải sau thời điểm bắt đầu."]
    assert ctl.stack.count() == 0 and _cues(env)[0] == c


def test_no_op_pushes_nothing(env) -> None:
    ctl: EditController = env["ctl"]
    c = _cues(env)[0]
    assert not ctl.edit_text(c, c.text) and ctl.stack.count() == 0


def test_failed_undo_clears_history_and_keeps_db_consistent(env, monkeypatch) -> None:
    ctl: EditController = env["ctl"]
    c = _cues(env)[0]
    ctl.edit_text(c, "đã sửa")
    after = _cues(env)

    def broken(*args, **kwargs):
        raise RuntimeError("đĩa đầy")

    monkeypatch.setattr(env["ctx"].repo, "apply_cue_changes", broken)
    ctl.stack.undo()
    assert env["errors"] and "Không lưu được" in env["errors"][-1]
    QApplication.processEvents()  # QTimer.singleShot(0, clear)
    assert ctl.stack.count() == 0
    monkeypatch.undo()
    assert _cues(env) == after  # giao dịch đã rollback


def test_edit_text_clears_review_flag(env) -> None:
    ctl: EditController = env["ctl"]
    flagged = env["ctx"].repo.apply_cue_changes([], [Cue(None, 50_000, 51_000, "sai", needs_review=True)])[0]
    ctl.edit_text(flagged, "đúng")
    got = next(c for c in _cues(env) if c.id == flagged.id)
    assert not got.needs_review and got.source is CueSource.MANUAL
    ctl.stack.undo()
    got = next(c for c in _cues(env) if c.id == flagged.id)
    assert got.needs_review and got.source is CueSource.AI and got.edited_at is None
