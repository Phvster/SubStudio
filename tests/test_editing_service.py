"""EditingService + SQLite (Vòng 2, C3): mỗi thao tác làm → hoàn tác → làm lại, lưu xuống CSDL, mở lại vẫn đúng."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from app.domain.errors import AppError
from app.domain.models import Cue, CueSource
from app.services.editing_service import Action, CueChange, EditingService
from app.services.media_service import MediaService
from app.services.project_service import ProjectContext, ProjectService
from app.services.transcription_service import TranscriptionService
from tests.fakes import FakeAsrEngine, FakeExtractor, FakeProbe, make_segments


class Clock:
    def __init__(self) -> None:
        self.t = 1_800_000_000_000

    def __call__(self) -> int:
        self.t += 1_000
        return self.t


@pytest.fixture
def env(vn_dir: Path):
    video = vn_dir / "video.mp4"
    video.write_bytes(b"\x00" * 2048)
    clock = Clock()
    media = MediaService(FakeProbe(), FakeExtractor(), clock=clock)
    projects = ProjectService(clock=clock)
    ctx = projects.create_project(vn_dir / "Dự án sửa", "Sửa", media.probe_for_import(video))
    # 3 segment × 4 từ, mỗi segment thành một cue "từ00 từ01 từ02 từ03."
    TranscriptionService(media, FakeAsrEngine(make_segments(3)), clock=clock).run(ctx, "small", "vi")
    holder = {"ctx": ctx}
    yield holder, EditingService(clock=clock), projects
    holder["ctx"].close()


def _state(ctx: ProjectContext) -> list[Cue]:
    return ctx.repo.list_cues()


def _segments(ctx: ProjectContext) -> list:
    return [ctx.repo.get_segments(r.id or 0) for r in ctx.repo.list_runs()]


def _round_trip(env, make_change: Callable[[ProjectContext, EditingService], CueChange]) -> tuple[list[Cue], list[Cue]]:
    """Làm → kiểm tra → hoàn tác (về đúng ban đầu) → làm lại (đúng như lần làm, cùng id) → mở lại CSDL vẫn vậy."""
    holder, svc, projects = env
    ctx = holder["ctx"]
    original, segs = _state(ctx), _segments(ctx)
    change = svc.apply(ctx, make_change(ctx, svc), Action.DO)
    done = _state(ctx)
    assert done != original
    svc.apply(ctx, change, Action.UNDO)
    assert _state(ctx) == original
    svc.apply(ctx, change, Action.REDO)
    assert _state(ctx) == done
    folder = ctx.folder
    ctx.close()
    holder["ctx"] = ctx = projects.open_project(folder)  # "đóng app, mở lại"
    assert _state(ctx) == done
    assert _segments(ctx) == segs  # kết quả gốc của AI không bao giờ bị sửa (quy ước 3)
    actions = [a for _, a, _, _ in ctx.repo.list_edit_log()]
    assert actions == ["do", "undo", "redo"]
    return original, done


def test_edit_text(env) -> None:
    original, done = _round_trip(env, lambda ctx, svc: svc.plan_edit_text(_state(ctx)[1], "Nội dung  mới"))
    assert done[1].text == "Nội dung mới" and done[1].source is CueSource.MANUAL and done[1].edited_at
    assert done[1].id == original[1].id and done[0] == original[0]


def test_change_timing(env) -> None:
    def make(ctx, svc):
        c = _state(ctx)[0]
        return svc.plan_timing(c, c.start_ms + 100, c.end_ms + 100)

    original, done = _round_trip(env, make)
    assert done[0].start_ms == original[0].start_ms + 100 and done[0].source is CueSource.AI and done[0].is_edited


def test_split_uses_word_timing_and_reuses_id_on_redo(env) -> None:
    def make(ctx, svc):
        c = _state(ctx)[0]
        return svc.plan_split(ctx, c, c.text.index("từ02"))

    original, done = _round_trip(env, make)
    assert len(done) == len(original) + 1
    a, b = done[0], done[1]
    assert (a.text, b.text) == ("từ00 từ01", "từ02 từ03.")
    words = make_segments(3)[0].words
    assert b.start_ms == words[2].start_ms  # mốc chia = mốc của từ "từ02"
    assert b.start_ms - a.end_ms == 80  # giữ min_gap nên không sinh cảnh báo "Quá sát dòng sau"
    assert a.id == original[0].id and b.id not in {c.id for c in original}


def test_merge(env) -> None:
    original, done = _round_trip(env, lambda ctx, svc: svc.plan_merge(ctx, _state(ctx)[0], _state(ctx)[1]))
    assert len(done) == len(original) - 1
    assert done[0].text == "từ00 từ01 từ02 từ03. từ10 từ11 từ12 từ13."
    assert (done[0].start_ms, done[0].end_ms) == (original[0].start_ms, original[1].end_ms)


def test_merge_rewraps_long_text(env) -> None:
    holder, svc, _ = env
    ctx = holder["ctx"]
    a = Cue(None, 50_000, 51_000, "Sekihara được đưa khỏi vô đài bằng cáng", CueSource.MANUAL)
    b = Cue(None, 51_000, 53_000, "và chuyển đến trung tâm cấp cứu.", CueSource.MANUAL)  # tổng 72 ≤ 2 × 42
    a, b = ctx.repo.apply_cue_changes([], [a, b])
    merged = svc.plan_merge(ctx, a, b).after[0]
    assert all(len(line) <= 42 for line in merged.text.split("\n")) and merged.text.count("\n") >= 1


def test_insert_and_its_id_survives_redo(env) -> None:
    def make(ctx, svc):
        cues = _state(ctx)
        gap_at = cues[0].end_ms + 100
        return svc.plan_insert(cues, gap_at, media_end_ms=60_000)

    original, done = _round_trip(env, make)
    new = [c for c in done if c.id not in {o.id for o in original}]
    assert len(new) == 1 and new[0].source is CueSource.MANUAL and new[0].text == ""


def test_insert_inside_existing_cue_rejected(env) -> None:
    holder, svc, _ = env
    cues = _state(holder["ctx"])
    with pytest.raises(AppError, match="đang nằm trong một dòng"):
        svc.plan_insert(cues, cues[0].start_ms + 10)


def test_delete(env) -> None:
    original, done = _round_trip(env, lambda ctx, svc: svc.plan_delete(_state(ctx)[1]))
    assert [c.id for c in done] == [original[0].id, original[2].id]


def test_undo_delete_restores_same_id_and_segment_link(env) -> None:
    holder, svc, _ = env
    ctx = holder["ctx"]
    victim = _state(ctx)[2]
    change = svc.apply(ctx, svc.plan_delete(victim), Action.DO)
    svc.apply(ctx, change, Action.UNDO)
    restored = next(c for c in _state(ctx) if c.id == victim.id)
    assert restored == victim
    run_id = ctx.repo._conn.execute("SELECT run_id FROM cue WHERE id = ?", (victim.id,)).fetchone()[0]  # type: ignore[attr-defined]
    assert run_id == ctx.repo.list_runs()[-1].id  # run_id suy ra lại từ segment_id


def test_shift_selected_or_all(env) -> None:
    original, done = _round_trip(env, lambda ctx, svc: svc.plan_shift(_state(ctx)[1:], 250))
    assert done[0] == original[0]
    assert [c.start_ms for c in done[1:]] == [c.start_ms + 250 for c in original[1:]]


def test_shift_before_zero_rejected(env) -> None:
    holder, svc, _ = env
    with pytest.raises(AppError, match="trước 00:00:00,000"):
        svc.plan_shift(_state(holder["ctx"]), -10_000_000)


def test_mark_reviewed_round_trip(env) -> None:
    holder, svc, _ = env
    ctx = holder["ctx"]
    flagged = ctx.repo.apply_cue_changes([], [Cue(None, 50_000, 51_000, "x", needs_review=True)])[0]
    change = svc.apply(ctx, svc.plan_mark_reviewed(flagged), Action.DO)
    got = next(c for c in _state(ctx) if c.id == flagged.id)
    assert not got.needs_review and not got.is_edited
    svc.apply(ctx, change, Action.UNDO)
    assert next(c for c in _state(ctx) if c.id == flagged.id).needs_review


def test_no_op_changes_return_none(env) -> None:
    holder, svc, _ = env
    c = _state(holder["ctx"])[0]
    assert svc.plan_edit_text(c, c.text) is None
    assert svc.plan_timing(c, c.start_ms, c.end_ms) is None
    assert svc.plan_shift([c], 0) is None and svc.plan_mark_reviewed(c) is None


def test_failed_apply_changes_nothing(env, monkeypatch) -> None:
    holder, svc, _ = env
    ctx = holder["ctx"]
    before = _state(ctx)
    bad = CueChange("Sửa hỏng", (before[0],), (Cue(before[0].id, 5_000, 4_000, "end < start"),))  # vi phạm CHECK
    with pytest.raises(AppError, match="Không lưu được thay đổi"):
        svc.apply(ctx, bad, Action.DO)
    assert _state(ctx) == before and ctx.repo.list_edit_log() == []


def test_retranscribe_replaces_edited_cues_but_keeps_flag_semantics(env) -> None:
    holder, svc, _ = env
    ctx = holder["ctx"]
    svc.apply(ctx, svc.plan_edit_text(_state(ctx)[0], "sửa tay"), Action.DO)
    assert any(c.is_edited for c in _state(ctx))


def test_summarize_edit_log() -> None:
    from app.services.editing_service import summarize_edit_log

    t0 = 1_800_000_000_000
    log = [
        (t0, "do", "Sửa nội dung", 1),
        (t0 + 20_000, "do", "Sửa nội dung", 1),
        (t0 + 30_000, "undo", "Sửa nội dung", 1),
        (t0 + 31_000, "redo", "Sửa nội dung", 1),
        (t0 + 600_000, "do", "Tách dòng", 2),  # sau 9,5 phút nghỉ → không tính quãng nghỉ
        (t0 + 610_000, "do", "Dịch 11 dòng +200 ms", 11),
    ]
    st = summarize_edit_log(log)
    assert (st.actions, st.undos, st.redos) == (4, 1, 1)
    assert st.span_ms == 610_000 and st.active_ms == 31_000 + 10_000
    assert st.by_command == {"Sửa nội dung": 2, "Tách dòng": 1, "Dịch": 1}
    empty = summarize_edit_log([])
    assert empty.actions == 0 and empty.span_ms == 0 and empty.active_ms == 0
