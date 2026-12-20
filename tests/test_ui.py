"""Test giao diện ở chế độ offscreen (không hiện cửa sổ) với service giả.

Hộp thoại chặn (QMessageBox/QFileDialog) không được mở: test gọi thẳng các hàm thực hiện
(``create_project``, ``import_video``, ``start_transcription``…) và thay ``_show_error``/``_show_info``/``_confirm``.
"""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import QModelIndex, QSettings, Qt, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.domain.errors import AppError  # noqa: E402
from app.domain.models import Cue, MediaFile  # noqa: E402
from app.services.container import Services  # noqa: E402
from app.services.export_service import ExportService  # noqa: E402
from app.services.media_service import MediaService  # noqa: E402
from app.services.project_service import ProjectService  # noqa: E402
from app.services.transcription_service import TranscriptionService  # noqa: E402
from app.ui.formatting import format_clock, format_media_duration, format_seconds, media_summary, model_label  # noqa: E402
from app.ui.main_window import MainWindow  # noqa: E402
from app.ui.models.cue_table_model import COLUMNS, REVIEW_BACKGROUND, CueTableModel  # noqa: E402
from app.ui.recent_projects import RecentProjects, normalize_list, push_recent  # noqa: E402
from app.ui.workers import TranscriptionWorker  # noqa: E402
from tests.fakes import FakeAsrEngine, FakeExtractor, FakeProbe, make_segments  # noqa: E402


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    app = QApplication.instance() or QApplication([])
    return app  # type: ignore[return-value]


def wait_until(cond: Callable[[], bool], timeout_s: float = 10.0) -> None:
    deadline = time.monotonic() + timeout_s
    while not cond():
        QApplication.processEvents()
        time.sleep(0.005)
        if time.monotonic() > deadline:
            raise AssertionError("Hết thời gian chờ")
    QApplication.processEvents()


# ---------------------------------------------------------------- phần thuần


def test_format_helpers() -> None:
    assert format_clock(3_723_004) == "01:02:03.004"
    assert format_clock(0) == "00:00:00.000"
    assert format_seconds(2_200) == "2,20 s"
    assert format_media_duration(41_317) == "0:41"
    assert format_media_duration(3_723_004) == "1:02:03"
    m = MediaFile(Path("C:/v/vietnamese.mkv"), 1, 1, 41_317, 1920, 1080, 60.0, "h264", "aac", True)
    assert media_summary(m) == "vietnamese.mkv — 0:41 · 1920×1080 · 60 fps · h264 / aac"
    m2 = MediaFile(Path("a.mp4"), 1, 1, 1_000, 640, 360, 29.97, "mpeg4", None, False)
    assert media_summary(m2) == "a.mp4 — 0:01 · 640×360 · 29,97 fps · mpeg4 / không có âm thanh"
    assert "chưa tải — cần Internet, ~1500 MB" in model_label("medium", "chậm", 1500, False)
    assert "đã có trên máy" in model_label("small", "cân bằng", 464, True)


def test_recent_list_logic() -> None:
    items = push_recent([], "C:/a")
    items = push_recent(items, "C:/b")
    items = push_recent(items, "c:/A")  # trùng (không phân biệt hoa thường trên Windows) → lên đầu
    assert items[0] == "c:/A" and len(items) == (2 if os.name == "nt" else 3)
    assert len(push_recent([f"C:/{i}" for i in range(20)], "C:/x", limit=8)) == 8
    assert normalize_list(None) == [] and normalize_list("C:/a") == ["C:/a"] and normalize_list(["a", ""]) == ["a"]


def test_recent_projects_persist_in_settings(qapp, tmp_path: Path) -> None:
    settings = QSettings(str(tmp_path / "cài đặt.ini"), QSettings.Format.IniFormat)
    recent = RecentProjects(settings)
    recent.add(tmp_path / "Dự án 1")
    again = RecentProjects(QSettings(str(tmp_path / "cài đặt.ini"), QSettings.Format.IniFormat))
    assert again.items() == [str(tmp_path / "Dự án 1")]  # danh sách 1 phần tử vẫn đọc về list
    again.remove(str(tmp_path / "Dự án 1"))
    assert again.items() == []


# ---------------------------------------------------------------- bảng phụ đề


def test_cue_table_model(qapp) -> None:
    model = CueTableModel()
    model.set_cues([Cue(2, 5_000, 7_000, "dòng hai\nxuống dòng", needs_review=True), Cue(1, 1_000, 3_000, "dòng một")])
    assert model.rowCount() == 2 and model.columnCount() == 6
    assert [model.headerData(i, Qt.Orientation.Horizontal) for i in range(6)] == COLUMNS
    row0 = [model.data(model.index(0, c)) for c in range(6)]
    assert row0 == ["1", "00:00:01.000", "00:00:03.000", "2,00 s", "4,0", "dòng một"]  # sắp theo start_ms
    assert model.data(model.index(0, 0), Qt.ItemDataRole.BackgroundRole) is None
    assert model.data(model.index(1, 5), Qt.ItemDataRole.BackgroundRole).color() == REVIEW_BACKGROUND
    assert model.data(model.index(1, 5), Qt.ItemDataRole.ToolTipRole)
    assert not model.flags(model.index(0, 5)) & Qt.ItemFlag.ItemIsEditable  # chỉ xem
    assert model.rowCount(model.index(0, 0)) == 0 and model.data(QModelIndex()) is None


# ---------------------------------------------------------------- worker


class _ScriptedService:
    def __init__(self, outcome: BaseException | str) -> None:
        self.outcome = outcome

    def run(self, ctx, model, language, on_progress=None, should_cancel=None):
        on_progress(None, "Đang nạp mô hình…")
        on_progress(0.5, "Đang nhận dạng…")
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        return self.outcome


@pytest.mark.parametrize(
    ("outcome", "expected"),
    [("kết quả", "succeeded"), (AppError("Lỗi tiếng Việt", "chi tiết"), "failed"), (RuntimeError("x"), "failed")],
)
def test_worker_signals(qapp, outcome, expected: str) -> None:
    from app.domain.errors import OperationCancelled

    worker = TranscriptionWorker(_ScriptedService(outcome), None, "small", None)  # type: ignore[arg-type]
    seen: list[str] = []
    progress: list[tuple] = []
    worker.progress.connect(lambda f, m: progress.append((f, m)))
    worker.succeeded.connect(lambda r: seen.append("succeeded"))
    worker.failed.connect(lambda m, d: seen.append("failed"))
    worker.cancelled.connect(lambda: seen.append("cancelled"))
    worker.done.connect(lambda: seen.append("done"))
    worker.run()  # chạy đồng bộ để kiểm tra tín hiệu
    assert seen == [expected, "done"]
    assert progress == [(None, "Đang nạp mô hình…"), (0.5, "Đang nhận dạng…")]
    _ = OperationCancelled


def test_worker_cancelled_signal(qapp) -> None:
    from app.domain.errors import OperationCancelled

    worker = TranscriptionWorker(_ScriptedService(OperationCancelled()), None, "small", None)  # type: ignore[arg-type]
    seen: list[str] = []
    worker.cancelled.connect(lambda: seen.append("cancelled"))
    worker.done.connect(lambda: seen.append("done"))
    worker.cancel()
    assert worker.cancel_requested
    worker.run()
    assert seen == ["cancelled", "done"]


# ---------------------------------------------------------------- cửa sổ chính (luồng đầy đủ, chạy QThread thật)


class Harness:
    def __init__(self, tmp_path: Path) -> None:
        self.engine = FakeAsrEngine(make_segments(4))
        self.probe = FakeProbe()
        self.errors: list[str] = []
        self.infos: list[str] = []
        self.confirm_answer = True
        self.settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)

    def factory(self, models_dir: Path) -> Services:
        media = MediaService(self.probe, FakeExtractor())
        return Services(ProjectService(), media, TranscriptionService(media, self.engine), ExportService())

    def window(self, tmp_path: Path) -> MainWindow:
        w = MainWindow(self.factory, self.settings, tmp_path / "models")
        w._show_error = lambda message, detail="": self.errors.append(message)  # type: ignore[method-assign]
        w._show_info = lambda message: self.infos.append(message)  # type: ignore[method-assign]
        w._confirm = lambda message: self.confirm_answer  # type: ignore[method-assign]
        return w


@pytest.fixture
def h(qapp, tmp_path: Path):
    harness = Harness(tmp_path)
    harness.win = harness.window(tmp_path)
    yield harness
    if harness.win.is_running:
        harness.win.cancel_transcription()
        wait_until(lambda: not harness.win.is_running)
    harness.win.close()


@pytest.fixture
def video(vn_dir: Path) -> Path:
    p = vn_dir / "video thử.mp4"
    p.write_bytes(b"\x00" * 1024)
    return p


def _buttons(w: MainWindow) -> tuple[bool, bool, bool]:
    return w._import_btn.isEnabled(), w._transcribe_btn.isEnabled(), w._act_export_srt.isEnabled()


def test_initial_state(h) -> None:
    assert h.win.windowTitle() == "SubStudio"
    assert _buttons(h.win) == (False, False, False)


def test_full_flow_create_import_transcribe_export(h, vn_dir: Path, video: Path) -> None:
    w = h.win
    assert w.create_project(vn_dir / "Dự án A", "Dự án A")
    assert w.windowTitle() == "SubStudio — Dự án A"
    assert _buttons(w) == (True, False, False)

    assert w.import_video(video)
    assert _buttons(w) == (False, True, False)  # mỗi dự án một video
    assert "video thử.mp4" in w._media_label.text()

    assert w.start_transcription("small", None)
    assert w.is_running and _buttons(w) == (False, False, False)
    wait_until(lambda: not w.is_running)
    assert h.errors == []
    assert w.cue_model.rowCount() == len(w.context.repo.list_cues()) > 0
    assert "Đã tạo" in w._status_label.text()
    assert _buttons(w) == (False, True, True)

    out = w.export("srt", vn_dir / "xuất" / "kết quả.srt")
    assert out is not None and out.read_text(encoding="utf-8").startswith("1\n")
    assert w.export("vtt") == w.context.exports_dir / "video thử.vtt"


def test_import_video_without_audio_shows_vietnamese_error(h, vn_dir: Path, video: Path) -> None:
    h.probe.has_audio = False
    h.win.create_project(vn_dir / "B", "B")
    assert not h.win.import_video(video)
    assert h.errors == ["Video này không có âm thanh nên không thể tạo phụ đề."]
    assert _buttons(h.win) == (True, False, False)


def test_create_project_in_existing_project_folder(h, vn_dir: Path) -> None:
    h.win.create_project(vn_dir / "C", "C")
    assert not h.win.create_project(vn_dir / "C", "C2")
    assert h.errors and "đã chứa một dự án" in h.errors[0]


def test_ui_stays_responsive_and_cancel_keeps_old_cues(h, vn_dir: Path, video: Path) -> None:
    w = h.win
    w.create_project(vn_dir / "D", "D")
    w.import_video(video)
    w.start_transcription("small", "vi")
    wait_until(lambda: not w.is_running)
    old = [(c.start_ms, c.text) for c in w.context.repo.list_cues()]

    # Lần 2: engine chậm (mỗi segment 50 ms). Trong lúc chạy, luồng giao diện vẫn xử lý sự kiện (không đơ).
    started = threading.Event()
    h.engine.segments = make_segments(40, prefix="mới")
    h.engine.on_each = lambda i: (started.set(), time.sleep(0.05))
    ticks: list[int] = []
    timer = QTimer()
    timer.timeout.connect(lambda: ticks.append(1))
    timer.start(10)
    w.start_transcription("base", "vi")
    wait_until(started.is_set)
    wait_until(lambda: len(ticks) >= 10)  # bộ hẹn giờ của luồng giao diện vẫn chạy khi đang nhận dạng
    assert w.is_running
    w.cancel_transcription()
    assert not w._cancel_btn.isEnabled()
    wait_until(lambda: not w.is_running)
    timer.stop()

    assert "Đã hủy" in w._status_label.text()
    assert [(c.start_ms, c.text) for c in w.context.repo.list_cues()] == old
    assert w.cue_model.rowCount() == len(old)
    assert [r.status.value for r in w.context.repo.list_runs()] == ["done", "cancelled"]


def test_engine_failure_shows_error_and_keeps_state(h, vn_dir: Path, video: Path) -> None:
    w = h.win
    w.create_project(vn_dir / "E", "E")
    w.import_video(video)
    h.engine.fail_after = 1
    w.start_transcription("small", "vi")
    wait_until(lambda: not w.is_running)
    assert h.errors == ["Nhận dạng giọng nói thất bại giữa chừng."]
    assert w.cue_model.rowCount() == 0 and _buttons(w) == (False, True, False)


def test_reopen_project_restores_cues_and_recent_list(h, vn_dir: Path, video: Path, tmp_path: Path) -> None:
    w = h.win
    w.create_project(vn_dir / "F", "F")
    w.import_video(video)
    w.start_transcription("small", "vi")
    wait_until(lambda: not w.is_running)
    n = w.cue_model.rowCount()
    w.close()  # "đóng app"

    w2 = h.window(tmp_path)
    h.win = w2
    recent = RecentProjects(h.settings).items()
    assert recent[0] == str(vn_dir / "F")
    assert w2.open_project(Path(recent[0]))
    assert w2.cue_model.rowCount() == n and _buttons(w2) == (False, True, True)


def test_open_missing_recent_project_removed_from_list(h, vn_dir: Path) -> None:
    RecentProjects(h.settings).add(vn_dir / "đã xóa")
    assert not h.win.open_project(vn_dir / "đã xóa")
    assert h.errors and "Không tìm thấy dự án" in h.errors[0]
    assert RecentProjects(h.settings).items() == []


def test_close_while_running_cancels_then_closes(h, vn_dir: Path, video: Path) -> None:
    w = h.win
    w.create_project(vn_dir / "G", "G")
    w.import_video(video)
    started = threading.Event()
    h.engine.segments = make_segments(40)
    h.engine.on_each = lambda i: (started.set(), time.sleep(0.05))
    w.show()
    w.start_transcription("small", "vi")
    wait_until(started.is_set)
    w.close()  # hỏi xác nhận (giả: Có) → hủy, chưa đóng ngay
    assert w.isVisible()
    wait_until(lambda: not w.is_running)
    wait_until(lambda: not w.isVisible())  # tự đóng sau khi worker dừng
    assert w.context is None


def test_models_dir_setting(h, tmp_path: Path) -> None:
    assert h.win.models_dir == tmp_path / "models"
    h.win.set_models_dir(tmp_path / "mô hình khác")
    assert h.win.models_dir == tmp_path / "mô hình khác"
