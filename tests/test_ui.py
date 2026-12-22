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
from PySide6.QtGui import QColor  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.domain.errors import AppError  # noqa: E402
from app.domain.models import Cue, MediaFile  # noqa: E402
from app.services.container import Services  # noqa: E402
from app.services.export_service import ExportService  # noqa: E402
from app.services.media_service import MediaService  # noqa: E402
from app.services.project_service import ProjectService  # noqa: E402
from app.services.transcription_service import TranscriptionService  # noqa: E402
from app.ui.formatting import parse_clock, format_clock, format_media_duration, format_seconds, media_summary, model_label  # noqa: E402
from app.ui.main_window import MainWindow  # noqa: E402
from app.ui.models.cue_table_model import (  # noqa: E402
    COL_CPS,
    COL_REVIEW,
    COL_START,
    COL_TEXT,
    COLUMN_SAMPLES,
    COLUMNS,
    CPS_HIGH_FOREGROUND,
    REVIEW_BACKGROUND,
    REVIEW_FOREGROUND,
    REVIEW_MARK,
    WARNING_BACKGROUND,
    CueTableModel,
)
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
    assert format_clock(3_723_004) == "01:02:03,004"
    assert format_clock(0) == "00:00:00,000"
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


def _contrast(a, b) -> float:
    """Tỉ lệ tương phản WCAG giữa hai QColor."""

    def lum(c) -> float:
        def ch(v: float) -> float:
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

        return 0.2126 * ch(c.redF()) + 0.7152 * ch(c.greenF()) + 0.0722 * ch(c.blueF())

    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_cue_table_model(qapp) -> None:
    model = CueTableModel()
    model.set_cues([Cue(2, 5_000, 7_000, "dòng hai\nxuống dòng", needs_review=True), Cue(1, 1_000, 3_000, "dòng một")])
    assert model.rowCount() == 2 and model.columnCount() == len(COLUMNS) == 7
    assert [model.headerData(i, Qt.Orientation.Horizontal) for i in range(7)] == COLUMNS
    row0 = [model.data(model.index(0, c)) for c in range(7)]
    assert row0 == ["1", "", "00:00:01,000", "00:00:03,000", "2,00 s", "4,0", "dòng một"]  # sắp theo start_ms
    assert model.data(model.index(1, COL_REVIEW)) == REVIEW_MARK
    assert model.data(model.index(0, 0), Qt.ItemDataRole.BackgroundRole) is None
    assert model.data(model.index(0, COL_TEXT), Qt.ItemDataRole.ForegroundRole) is None  # theo giao diện
    assert model.data(model.index(1, COL_TEXT), Qt.ItemDataRole.ToolTipRole)
    assert not model.flags(model.index(0, 5)) & Qt.ItemFlag.ItemIsEditable  # chỉ xem
    assert model.rowCount(model.index(0, 0)) == 0 and model.data(QModelIndex()) is None


def test_cue_table_review_row_has_background_and_foreground(qapp) -> None:
    """B1: dòng cần xem lại phải đặt CẢ nền lẫn chữ → đọc được ở giao diện sáng và tối."""
    model = CueTableModel()
    model.set_cues([Cue(1, 0, 2_000, "xem lại", needs_review=True)])
    for col in range(model.columnCount()):
        bg = model.data(model.index(0, col), Qt.ItemDataRole.BackgroundRole)
        fg = model.data(model.index(0, col), Qt.ItemDataRole.ForegroundRole)
        # Cột ⚠ dùng màu theo mức lỗi (Vòng 3, B2) — cũng là cặp nền + chữ cố định.
        assert bg.color() == (WARNING_BACKGROUND if col == COL_REVIEW else REVIEW_BACKGROUND)
        assert fg is not None, f"cột {COLUMNS[col]} thiếu ForegroundRole"
    assert _contrast(REVIEW_BACKGROUND, REVIEW_FOREGROUND) >= 7.0  # WCAG AAA
    # Chữ trắng (giao diện tối) trên nền vàng là lỗi Vòng 1 — tương phản kém:
    assert _contrast(REVIEW_BACKGROUND, QColor(255, 255, 255)) < 1.5


def test_cue_table_cps_red_when_over_limit(qapp) -> None:
    model = CueTableModel()
    fast = Cue(1, 0, 1_000, "a" * 20)  # 20 ký tự/giây
    slow = Cue(2, 2_000, 4_000, "chậm")  # 2 ký tự/giây
    model.set_cues([fast, slow], max_cps=17.0)
    assert model.data(model.index(0, COL_CPS)) == "20,0"
    assert model.data(model.index(0, COL_CPS), Qt.ItemDataRole.ForegroundRole).color() == CPS_HIGH_FOREGROUND
    assert "17" in model.data(model.index(0, COL_CPS), Qt.ItemDataRole.ToolTipRole)
    assert model.data(model.index(1, COL_CPS), Qt.ItemDataRole.ForegroundRole) is None
    model.set_cues([fast], max_cps=25.0)  # giới hạn theo quy tắc của dự án
    assert model.data(model.index(0, COL_CPS), Qt.ItemDataRole.ForegroundRole) is None
    # Đỏ vẫn đọc được trên nền vàng của dòng cần xem lại, nền trắng và nền tối.
    for bg in (REVIEW_BACKGROUND, QColor(255, 255, 255)):  # chủ đề Sáng; chủ đề Tối: tests/test_theme.py
        assert _contrast(CPS_HIGH_FOREGROUND, bg) >= 4.5


def test_cue_table_review_cps_cell_stays_red(qapp) -> None:
    model = CueTableModel()
    model.set_cues([Cue(1, 0, 1_000, "a" * 20, needs_review=True)])
    assert model.data(model.index(0, COL_CPS), Qt.ItemDataRole.ForegroundRole).color() == CPS_HIGH_FOREGROUND


# ---------------------------------------------------------------- worker


class _ScriptedService:
    def __init__(self, outcome: BaseException | str) -> None:
        self.outcome = outcome

    def run(self, ctx, model, language, on_progress=None, should_cancel=None, vad_filter=True):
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


def test_confirm_box_is_vietnamese_and_defaults_to_no(h) -> None:
    box, yes_btn = h.win._confirm_box("Vẫn xuất?")
    assert [b.text() for b in box.buttons()] == ["Có", "Không"] and yes_btn.text() == "Có"
    assert box.defaultButton().text() == box.escapeButton().text() == "Không"


def test_long_media_warning_does_not_widen_window(h) -> None:
    before = h.win.minimumSizeHint().width()
    h.win._media_label.setText("⚠ " + "Không tìm thấy video gốc, hãy liên kết lại. " * 10)
    assert h.win.minimumSizeHint().width() <= before


def test_time_columns_wide_enough(h) -> None:
    """B1: cột thời gian hiện đủ "HH:MM:SS,mmm", không bị cắt."""
    header = h.win._table.horizontalHeader()
    metrics = h.win._table.fontMetrics()
    assert header.sectionSize(COL_START) >= metrics.horizontalAdvance(COLUMN_SAMPLES[COL_START])


def test_initial_state(h) -> None:
    assert h.win.windowTitle() == "SubStudio"
    assert _buttons(h.win) == (False, False, False)


def test_full_flow_create_import_transcribe_export(h, vn_dir: Path, video: Path) -> None:
    w = h.win
    assert w.create_project(vn_dir / "Dự án A", "Dự án A", video)
    assert w.windowTitle() == "SubStudio — Dự án A"
    assert _buttons(w) == (False, True, False)  # B2: dự án mới đã có video
    assert w._import_btn.isHidden()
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


def test_create_project_without_audio_creates_nothing(h, vn_dir: Path, video: Path) -> None:
    """B2: kiểm tra âm thanh trước khi tạo thư mục → không có dự án rỗng."""
    h.probe.has_audio = False
    assert not h.win.create_project(vn_dir / "B", "B", video)
    assert h.errors == ["Video này không có âm thanh nên không thể tạo phụ đề."]
    assert not (vn_dir / "B").exists()
    assert h.win.context is None and _buttons(h.win) == (False, False, False)


def test_create_project_missing_video_creates_nothing(h, vn_dir: Path) -> None:
    assert not h.win.create_project(vn_dir / "B2", "B2", vn_dir / "không có.mp4")
    assert h.errors and "Không tìm thấy tệp video" in h.errors[0]
    assert not (vn_dir / "B2").exists()


def test_create_project_in_existing_project_folder(h, vn_dir: Path, video: Path) -> None:
    h.win.create_project(vn_dir / "C", "C", video)
    assert not h.win.create_project(vn_dir / "C", "C2", video)
    assert h.errors and "đã chứa một dự án" in h.errors[0]


def test_legacy_project_without_video_can_import(h, vn_dir: Path, video: Path) -> None:
    """Dự án tạo ở Vòng 1 (chưa có video) vẫn nhập video được bằng nút "Nhập video…"."""
    from app.domain.models import Project, SegmentationRules
    from app.infra.storage.sqlite_repository import SqliteProjectRepository

    folder = vn_dir / "Cũ"
    SqliteProjectRepository.create(folder / "project.db", Project(None, "Cũ", 1, 1, SegmentationRules(), 1)).close()
    assert h.win.open_project(folder)
    assert not h.win._import_btn.isHidden() and _buttons(h.win) == (True, False, False)
    assert h.win.import_video(video)
    assert h.win._import_btn.isHidden() and _buttons(h.win) == (False, True, False)


def test_new_project_dialog_requires_video_and_defaults_name(qapp, vn_dir: Path, video: Path) -> None:
    from PySide6.QtWidgets import QDialogButtonBox

    from app.ui.dialogs.new_project_dialog import NewProjectDialog

    dialog = NewProjectDialog(vn_dir)
    ok = dialog._buttons.button(QDialogButtonBox.StandardButton.Ok)
    assert not ok.isEnabled() and dialog.video_path is None
    dialog.set_video(video)
    assert dialog.project_name == "video thử" and ok.isEnabled()
    assert dialog.project_folder == vn_dir / "video thử"
    dialog._name.setText("")
    dialog._name.textEdited.emit("Tên riêng")  # mô phỏng người dùng gõ
    dialog._name.setText("Tên riêng")
    dialog.set_video(vn_dir / "khác.mp4")
    assert dialog.project_name == "Tên riêng"  # không ghi đè tên người dùng đã gõ
    assert "Không tìm thấy" in dialog._preview.text()
    dialog.close()


def test_ui_stays_responsive_and_cancel_keeps_old_cues(h, vn_dir: Path, video: Path) -> None:
    w = h.win
    w.create_project(vn_dir / "D", "D", video)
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
    assert w._status_label.text() == "Đang dừng… (có thể mất tới ~10 s với mô hình lớn)"
    wait_until(lambda: not w.is_running)
    timer.stop()

    assert "Đã hủy" in w._status_label.text()
    assert [(c.start_ms, c.text) for c in w.context.repo.list_cues()] == old
    assert w.cue_model.rowCount() == len(old)
    assert [r.status.value for r in w.context.repo.list_runs()] == ["done", "cancelled"]


def test_engine_failure_shows_error_and_keeps_state(h, vn_dir: Path, video: Path) -> None:
    w = h.win
    w.create_project(vn_dir / "E", "E", video)
    h.engine.fail_after = 1
    w.start_transcription("small", "vi")
    wait_until(lambda: not w.is_running)
    assert h.errors == ["Nhận dạng giọng nói thất bại giữa chừng."]
    assert w.cue_model.rowCount() == 0 and _buttons(w) == (False, True, False)


def test_reopen_project_restores_cues_and_recent_list(h, vn_dir: Path, video: Path, tmp_path: Path) -> None:
    w = h.win
    w.create_project(vn_dir / "F", "F", video)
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
    w.create_project(vn_dir / "G", "G", video)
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


# ---------------------------------------------------------------- từ điển dự án (A3)


def test_save_vocabulary_and_used_by_next_run(h, vn_dir: Path, video: Path) -> None:
    w = h.win
    assert not w._act_vocabulary.isEnabled()
    w.create_project(vn_dir / "V", "V", video)
    assert w._act_vocabulary.isEnabled()
    assert w.save_vocabulary("Rizin\nSekihara, rizin")
    assert w.context.repo.get_vocabulary() == ["Rizin", "Sekihara"]
    assert "2 mục" in w._status_label.text()
    assert not w.save_vocabulary("x" * 100)
    assert h.errors and "Từ điển không hợp lệ" in h.errors[-1]


def test_vocabulary_dialog_counts_and_blocks_invalid(qapp) -> None:
    from app.ui.dialogs.vocabulary_dialog import VocabularyDialog

    d = VocabularyDialog(["Rizin", "Chiba"])
    assert d.raw_text == "Rizin\nChiba" and "2 mục" in d._status.text() and d._save.isEnabled()
    d._edit.setPlainText("y" * 80)
    assert not d._save.isEnabled() and "quá dài" in d._status.text()
    d.close()


# ---------------------------------------------------------------- trình phát ↔ bảng (C2)


def test_table_and_playback_sync_both_ways(h, vn_dir: Path, video: Path) -> None:
    w = h.win
    w.create_project(vn_dir / "P", "P", video)
    assert w.start_transcription("small", None)
    wait_until(lambda: not w.is_running)
    cues = w.cue_model.cues()
    assert len(w.playback.timeline) == len(cues) >= 3
    seeks: list[int] = []
    w.video_panel.seek = seeks.append  # type: ignore[method-assign]

    w._table.selectRow(2)  # người dùng chọn dòng → tua tới start_ms
    assert seeks == [cues[2].start_ms]

    w.playback.on_time(cues[1].start_ms + 10)  # trình phát chạy tới dòng 2 → bảng chọn dòng 2, KHÔNG tua ngược lại
    assert w._table.currentIndex().row() == 1 and seeks == [cues[2].start_ms]
    assert w.video_panel.overlay.text == cues[1].text


@pytest.mark.parametrize(
    ("text", "ms"),
    [
        ("00:00:00,000", 0),
        ("01:02:03,004", 3_723_004),
        ("00:01:02.5", 62_500),  # chấm cũng được, 1 chữ số = phần mười
        ("1:02,05", 62_050),  # bỏ giờ
        (" 00:00:24,490 ", 24_490),
        ("00:00:05", 5_000),
    ],
)
def test_parse_clock(text: str, ms: int) -> None:
    assert parse_clock(text) == ms


@pytest.mark.parametrize("text", ["", "abc", "00:61:00,000", "00:00:60,000", "12,5", "00:00:01,0000"])
def test_parse_clock_invalid(text: str) -> None:
    assert parse_clock(text) is None


def test_parse_clock_round_trips_format_clock() -> None:
    for ms in (0, 999, 24_490, 3_723_004, 359_999_999):
        assert parse_clock(format_clock(ms)) == ms


# ---------------------------------------------------------------- khung sửa dòng + hoàn tác (C3/C4)


@pytest.fixture
def edited(h, vn_dir: Path, video: Path):
    """Cửa sổ đã có dự án + phụ đề (FakeAsr: 3 segment → 3 cue)."""
    w = h.win
    w.create_project(vn_dir / "Sửa", "Sửa", video)
    assert w.start_transcription("small", None)
    wait_until(lambda: not w.is_running)
    w.video_panel.seek = lambda ms: None  # type: ignore[method-assign]  # không cần video thật
    w._table.selectRow(0)
    return h


def _db(w) -> list:
    return w.context.repo.list_cues()


def test_editor_follows_selection_and_commits_with_ctrl_enter(edited) -> None:
    w = edited.win
    ed = w.cue_editor
    assert ed.cue == _db(w)[0] and ed.text.toPlainText() == _db(w)[0].text
    ed.text.setPlainText("Chữ  đã sửa")
    assert ed.is_dirty and "chưa lưu" in ed.counts.text()
    ed.commit_text()  # Ctrl+Enter
    assert _db(w)[0].text == "Chữ đã sửa" and _db(w)[0].source.value == "manual"
    assert not ed.is_dirty and w._act_undo.isEnabled() and "Sửa nội dung" in w._act_undo.text()
    w.undo()
    assert _db(w)[0].source.value == "ai" and ed.text.toPlainText() == _db(w)[0].text
    w.redo()
    assert _db(w)[0].text == "Chữ đã sửa"


def test_switching_row_autosaves_and_moves_to_clicked_row(edited) -> None:
    w = edited.win
    first_id = _db(w)[0].id
    w.cue_editor.text.setPlainText("tự lưu khi chuyển dòng")
    w._table.selectRow(2)
    assert next(c for c in _db(w) if c.id == first_id).text == "tự lưu khi chuyển dòng"
    assert w._table.currentIndex().row() == 2 and w.cue_editor.cue == _db(w)[2]
    assert w.editor.stack.count() == 1


def test_timing_fields_block_start_after_end(edited) -> None:
    w = edited.win
    ed = w.cue_editor
    before = _db(w)
    ed.start.setText("00:09:00,000")
    ed.start.editingFinished.emit()
    assert "phải sau" in ed.status.text() and _db(w) == before and w.editor.stack.count() == 0
    ed.start.setText("abc")
    ed.start.editingFinished.emit()
    assert "HH:MM:SS,mmm" in ed.status.text()


def test_timing_fields_and_nudges(edited) -> None:
    w = edited.win
    ed = w.cue_editor
    c = _db(w)[0]
    ed.end.setText("00:00:01,500")
    ed.end.editingFinished.emit()
    assert _db(w)[0].end_ms == 1_500 and _db(w)[0].source.value == "ai" and _db(w)[0].is_edited
    for _ in range(3):
        ed._nudge(0, 100)  # +100 ms ×3 → một bước hoàn tác
    assert _db(w)[0].end_ms == 1_800 and w.editor.stack.count() == 2
    w.undo()
    assert _db(w)[0].end_ms == 1_500
    w.undo()
    assert _db(w)[0] == c


def test_set_start_end_from_playhead(edited) -> None:
    w = edited.win
    c = _db(w)[1]
    w._table.selectRow(1)
    w.video_panel._last_frame_ms = c.start_ms + 120
    assert w.set_start_from_playhead() and _db(w)[1].start_ms == c.start_ms + 120
    w.video_panel._last_frame_ms = c.end_ms - 50
    assert w.set_end_from_playhead() and _db(w)[1].end_ms == c.end_ms - 50
    w.video_panel._last_frame_ms = 0
    assert not w.set_end_from_playhead() and "trước thời điểm bắt đầu" in edited.errors[-1]


def test_split_merge_insert_delete_via_window(edited) -> None:
    w = edited.win
    n = len(_db(w))
    ed = w.cue_editor
    cursor = ed.text.textCursor()
    cursor.setPosition(ed.text.toPlainText().index("từ02"))
    ed.text.setTextCursor(cursor)
    ed.request_split()  # Ctrl+T
    assert len(_db(w)) == n + 1 and w._table.currentIndex().row() == 1  # chọn nửa sau
    assert w.merge_current_with_next() and len(_db(w)) == n  # gộp nửa sau với dòng kế
    cues = _db(w)
    gap = next(a.end_ms + 50 for a, b in zip(cues, cues[1:]) if b.start_ms - a.end_ms >= 400)  # khoảng trống thật
    w.video_panel._last_frame_ms = cues[0].start_ms + 10
    assert not w.insert_at_playhead() and "đang nằm trong một dòng" in edited.errors[-1]
    w.video_panel._last_frame_ms = gap
    assert w.insert_at_playhead() and len(_db(w)) == n + 1
    assert w.cue_editor.cue.start_ms == gap and w.cue_editor.cue.text == ""
    assert w.delete_current() and len(_db(w)) == n
    for _ in range(4):
        w.undo()
    assert [c.text for c in _db(w)][0].startswith("từ00") and len(_db(w)) == n


def test_mark_reviewed_button(edited) -> None:
    w = edited.win
    flagged = w.context.repo.apply_cue_changes([], [Cue(None, 50_000, 51_000, "x", needs_review=True)])[0]
    w._on_cues_changed(flagged.id)
    assert w.cue_editor.cue.id == flagged.id and w.cue_editor.reviewed_btn.isEnabled()
    w.cue_editor.reviewed_btn.click()
    assert not next(c for c in _db(w) if c.id == flagged.id).needs_review
    assert "1 phụ đề" not in w._summary_label.text()


def test_shift_all_and_selected(edited) -> None:
    w = edited.win
    before = _db(w)
    assert w.shift_timing(500)
    assert [c.start_ms for c in _db(w)] == [c.start_ms + 500 for c in before]
    w.undo()
    w._table.selectRow(1)
    w._table.selectionModel().select(w.cue_model.index(2, 0), w._table.selectionModel().SelectionFlag.Select
                                     | w._table.selectionModel().SelectionFlag.Rows)  # fmt: skip
    assert w.shift_timing(-200, only_selected=True)
    after = _db(w)
    assert after[0] == before[0] and after[3:] == before[3:]  # chỉ dòng 2–3 (đang chọn) bị dịch
    assert [c.start_ms for c in after[1:3]] == [c.start_ms - 200 for c in before[1:3]]


def test_playback_does_not_steal_row_while_typing(edited) -> None:
    w = edited.win
    cues = _db(w)
    w.cue_editor.text.setPlainText("đang gõ dở")
    w.playback.on_time(cues[2].start_ms + 5)
    assert w._table.currentIndex().row() == 0 and w.cue_editor.text.toPlainText() == "đang gõ dở"


def test_retranscribe_warning_with_srt_backup(edited) -> None:
    w = edited.win
    asked: list[int] = []
    w._ask_retranscribe = lambda n: (asked.append(n), (True, True))[1]  # type: ignore[method-assign]
    assert w.confirm_retranscribe() and asked == []  # chưa sửa gì → không hỏi
    w.cue_editor.text.setPlainText("sửa tay")
    w.cue_editor.commit_text()
    assert w.confirm_retranscribe() and asked == [1]
    backups = list(w.context.exports_dir.glob("*_truoc-nhan-dang-lai_*.srt"))
    assert len(backups) == 1 and "sửa tay" in backups[0].read_text(encoding="utf-8")

    w._ask_retranscribe = lambda n: (False, True)  # type: ignore[method-assign]
    assert not w.confirm_retranscribe()


def test_editing_disabled_while_transcribing(edited) -> None:
    w = edited.win
    assert w.start_transcription("small", None)
    assert not w.cue_editor.isEnabled() and not w.commit_text("x") and not w._act_undo.isEnabled()
    wait_until(lambda: not w.is_running)
    assert w.cue_editor.isEnabled() and w.editor.stack.count() == 0  # nhận dạng lại → xóa lịch sử hoàn tác


def test_space_types_in_editor_but_ctrl_space_toggles_playback(edited) -> None:
    from PySide6.QtTest import QTest

    w = edited.win
    toggles: list[int] = []
    w.video_panel.toggle_play = lambda: toggles.append(1)  # type: ignore[method-assign]
    # QShortcut đã nối với hàm cũ lúc dựng → nối lại qua hàm bọc để đếm.
    from PySide6.QtGui import QShortcut

    for sc in w.findChildren(QShortcut):
        if sc.key().toString() in ("Space", "Ctrl+Space"):
            sc.activated.disconnect()
            sc.activated.connect(lambda: toggles.append(1))
    w.show()
    w.activateWindow()
    QApplication.processEvents()
    ed = w.cue_editor.text
    ed.setFocus()
    ed.moveCursor(ed.textCursor().MoveOperation.End)
    QApplication.processEvents()
    before = ed.toPlainText()
    QTest.keyClick(ed, Qt.Key.Key_Space)
    assert ed.toPlainText() == before + " " and toggles == []  # Space gõ dấu cách trong ô chữ
    QTest.keyClick(ed, Qt.Key.Key_Space, Qt.KeyboardModifier.ControlModifier)
    assert toggles == [1] and ed.toPlainText() == before + " "  # Ctrl+Space phát/dừng ở mọi nơi
    w._table.setFocus()
    QApplication.processEvents()
    QTest.keyClick(w._table, Qt.Key.Key_Space)
    assert toggles == [1, 1]  # ngoài ô chữ: Space phát/dừng


# ---------------------------------------------------------------- mô hình mặc định theo ngôn ngữ (Vòng 2, quyết định 9)


def test_default_model_depends_on_language() -> None:
    from app.infra.asr.base import SUPPORTED_MODELS, default_model_for
    from app.ui.formatting import MODEL_CHOICES

    assert default_model_for("vi") == "large-v3-turbo"
    assert default_model_for("en") == "small" and default_model_for(None) == "small"
    assert [name for name, _, _ in MODEL_CHOICES] == list(SUPPORTED_MODELS)  # giao diện khớp engine


def test_transcribe_dialog_follows_language_until_user_picks_model(qapp) -> None:
    from app.infra.asr.base import default_model_for
    from app.ui.dialogs.transcribe_dialog import TranscribeDialog

    d = TranscribeDialog(lambda name: False, default_model_for, default_language="vi")
    assert (d.language, d.model_name) == ("vi", "large-v3-turbo")
    d._language.setCurrentIndex(d._language.findData("en"))
    assert d.model_name == "small"  # đổi ngôn ngữ → mô hình đổi theo
    d._model.setCurrentIndex(d._model.findData("medium"))
    d._model.activated.emit(d._model.currentIndex())  # người dùng tự chọn
    d._language.setCurrentIndex(d._language.findData("vi"))
    assert d.model_name == "medium"  # không ghi đè lựa chọn của người dùng
    d.close()


def test_window_remembers_model_per_language(h) -> None:
    assert h.win.model_for_language("vi") == "large-v3-turbo"
    assert h.win.model_for_language(None) == "small"
    h.settings.setValue("last_model/vi", "medium")
    assert h.win.model_for_language("vi") == "medium" and h.win.model_for_language("en") == "small"


# ---------------------------------------------------------------- kiểm tra phụ đề (Vòng 3, B2)


def test_issue_column_colors_by_severity(qapp) -> None:
    from app.domain.models import Severity, ValidationIssue
    from app.ui.models.cue_table_model import (
        CRITICAL_BACKGROUND, CRITICAL_FOREGROUND, CRITICAL_MARK, WARNING_FOREGROUND)  # fmt: skip

    model = CueTableModel()
    model.set_cues([Cue(1, 0, 2000, "a"), Cue(2, 3000, 5000, "b"), Cue(3, 6000, 8000, "c")])
    model.set_issues({1: [ValidationIssue(1, "OVERLAP", Severity.CRITICAL, "Kết thúc sau khi dòng 2 bắt đầu 5 ms."),
                          ValidationIssue(1, "CPS_TOO_HIGH", Severity.WARNING, "20,0 ký tự/giây")],
                      2: [ValidationIssue(2, "TOO_SHORT", Severity.WARNING, "ngắn")]})  # fmt: skip
    cell = lambda r, role=Qt.ItemDataRole.DisplayRole: model.data(model.index(r, COL_REVIEW), role)  # noqa: E731
    assert (cell(0), cell(1), cell(2)) == (CRITICAL_MARK, REVIEW_MARK, "")
    assert cell(0, Qt.ItemDataRole.BackgroundRole).color() == CRITICAL_BACKGROUND
    tip = cell(0, Qt.ItemDataRole.ToolTipRole)
    assert "Chồng lấn" in tip and "dòng 2" in tip and "CPS" in tip
    assert _contrast(CRITICAL_BACKGROUND, CRITICAL_FOREGROUND) >= 4.5
    assert _contrast(WARNING_BACKGROUND, WARNING_FOREGROUND) >= 7.0


def _make_overlap(w) -> None:
    first, second = w.cue_model.cue_at(0), w.cue_model.cue_at(1)
    assert w.editor.set_timing(first, first.start_ms, second.start_ms + 300)


def test_validation_runs_after_edit_with_debounce(edited) -> None:
    w = edited.win
    wait_until(lambda: not w._validate_timer.isActive())
    assert all(i.severity.value == "warning" for i in w.issues)  # FakeAsr: chỉ cảnh báo (CPS cao)
    _make_overlap(w)
    assert w._validate_timer.isActive()  # chưa kiểm tra ngay → gom các thay đổi liên tiếp
    wait_until(lambda: any(i.code == "OVERLAP" for i in w.issues))
    assert w.cue_model.data(w.cue_model.index(0, COL_REVIEW)) == "✖"
    assert "1 lỗi nghiêm trọng" in w._summary_label.text()
    assert w.validation_panel.table.rowCount() == len(w.issues)


def test_export_blocked_by_critical_and_asks_on_warnings(edited, tmp_path: Path) -> None:
    w, h = edited.win, edited
    w.revalidate_now()
    h.confirm_answer = False
    assert w.export("srt", tmp_path / "a.srt") is None and not (tmp_path / "a.srt").exists()  # cảnh báo → hỏi → Không
    h.confirm_answer = True
    assert w.export("srt", tmp_path / "b.srt") == tmp_path / "b.srt"  # → Có
    _make_overlap(w)
    errors_before = len(h.errors)
    assert w.export("srt", tmp_path / "c.srt") is None and not (tmp_path / "c.srt").exists()
    assert len(h.errors) == errors_before + 1 and "nghiêm trọng" in h.errors[-1] and "Chồng lấn" in h.errors[-1]
    assert not w._validation_dock.isHidden()  # mở bảng lỗi
    assert w.current_cue().id == w.cue_model.cue_at(0).id  # nhảy tới lỗi
    assert w.export("srt", tmp_path / "d.srt", check=False) is not None  # bản dự phòng (nhận dạng lại) vẫn xuất


def test_f8_jumps_between_issue_rows(edited) -> None:
    w = edited.win
    _make_overlap(w)
    w.revalidate_now()
    rows = sorted({w.cue_model.row_of_id(i.cue_id) for i in w.issues})
    w._table.selectRow(rows[0])
    assert w.go_to_issue(True) and w._table.currentIndex().row() == rows[1 % len(rows)]
    assert w.go_to_issue(False) and w._table.currentIndex().row() == rows[0]


def test_fix_overlaps_and_extend_are_undoable(edited) -> None:
    w = edited.win
    _make_overlap(w)
    w.revalidate_now()
    assert any(i.code == "OVERLAP" for i in w.issues)
    before = [(c.id, c.end_ms) for c in _db(w)]
    assert w.fix_overlaps()
    assert not any(i.code == "OVERLAP" for i in w.revalidate_now())
    w.undo()
    assert any(i.code == "OVERLAP" for i in w.revalidate_now())
    w.redo()
    w.revalidate_now()
    cps_before = sum(i.code == "CPS_TOO_HIGH" for i in w.issues)
    assert cps_before > 0
    assert w.extend_all()
    assert sum(i.code == "CPS_TOO_HIGH" for i in w.revalidate_now()) < cps_before
    assert "Nới thời gian" in w.editor.stack.undoText()
    w.undo()
    assert sum(i.code == "CPS_TOO_HIGH" for i in w.revalidate_now()) == cps_before
    assert [(c.id, c.end_ms) for c in _db(w)] != before  # vẫn giữ bước "Sửa chồng lấn"


def test_issue_panel_click_selects_row(edited) -> None:
    w = edited.win
    w.revalidate_now()
    last = len(w.issues) - 1
    w.validation_panel.table.cellClicked.emit(last, 0)
    assert w.current_cue().id == w.issues[last].cue_id


# ---------------------------------------------------------------- liên kết lại video (Vòng 3, C1)


@pytest.fixture
def moved(h, vn_dir: Path, video: Path):
    """Dự án đã có phụ đề; đóng lại, rồi chuyển video sang thư mục khác."""
    w = h.win
    folder = vn_dir / "Liên kết"
    w.create_project(folder, "Liên kết", video)
    assert w.start_transcription("small", None)
    wait_until(lambda: not w.is_running)
    new_place = vn_dir / "chỗ mới" / "video đã chuyển.mp4"
    new_place.parent.mkdir()
    video.rename(new_place)
    h.answers, h.picks = [], []
    w._ask_missing_media = lambda message: (h.asked.append(message), h.answers.pop(0))[1]  # type: ignore[method-assign]
    w._pick_video = lambda start: h.picks.pop(0)  # type: ignore[method-assign]
    h.asked = []
    h.folder, h.new_place = folder, new_place
    return h


def test_open_project_with_moved_video_relinks(moved) -> None:
    h, w = moved, moved.win
    h.answers, h.picks = [True], [h.new_place]
    assert w.open_project(h.folder)
    assert "Không tìm thấy video gốc" in h.asked[0]
    assert not w.media_offline and w.context.repo.get_media().path == h.new_place.resolve()
    assert w._transcribe_btn.isEnabled()
    # mở lại lần nữa: đã lưu đường dẫn mới → không hỏi
    h.asked.clear()
    assert w.open_project(h.folder) and h.asked == []


def test_open_without_video_disables_player_and_transcription(moved) -> None:
    h, w = moved, moved.win
    h.answers = [False]
    assert w.open_project(h.folder)
    assert w.media_offline and w.cue_model.rowCount() == 4  # phụ đề vẫn xem/sửa được
    assert not w._transcribe_btn.isEnabled() and not w.start_transcription("small", None)
    assert not w.cue_editor.insert_btn.isEnabled() and not w.insert_at_playhead()
    assert w._act_relink.isEnabled() and "không có video" in w._media_label.text()
    w._table.selectRow(0)
    assert w.commit_text("sửa khi không có video")  # sửa chữ vẫn được
    assert w.relink_video(h.new_place) and not w.media_offline and w._transcribe_btn.isEnabled()


def test_wrong_video_reports_reason_and_asks_again(moved, vn_dir: Path) -> None:
    h, w = moved, moved.win
    other = vn_dir / "video khác.mp4"
    other.write_bytes(b"\x02" * 100)
    h.answers, h.picks = [True, True, False], [other, None]
    h.probe.duration_ms = 90_000  # thời lượng khác video gốc (60 s)
    assert w.open_project(h.folder)
    assert len(h.asked) == 3 and w.media_offline  # sai → hỏi lại; bỏ chọn → hỏi lại; rồi mở không có video
    assert any("lệch" in e for e in h.errors)
    assert w.context.repo.get_media().path != other.resolve()


def test_changed_video_same_path_relinks_and_clears_cache(moved) -> None:
    h, w = moved, moved.win
    h.new_place.rename(h.new_place.with_name("tmp.mp4"))  # đưa về chỗ cũ nhưng nội dung khác kích thước
    original = h.folder.parent / "video thử.mp4"
    original.write_bytes(b"\x00" * 4096)
    (h.folder / "cache" / "audio.wav").write_bytes(b"\x00" * 100)
    h.answers, h.picks = [True], [original]
    assert w.open_project(h.folder)
    assert "đã thay đổi" in h.asked[0]
    assert not w.media_offline
    # Âm thanh cũ (100 byte) bị xóa. Luồng dạng sóng (v1.1, B1) có thể đã tách lại audio.wav ngay sau đó: hợp lệ.
    wav = h.folder / "cache" / "audio.wav"
    assert not wav.exists() or wav.read_bytes() != b"\x00" * 100


# ---------------------------------------------------------------- tải mô hình lần đầu (Vòng 3, E1)


def test_ensure_model_downloaded_skips_prompt(h) -> None:
    h.confirm_answer = False
    assert h.win.ensure_model("small")  # FakeAsr: small đã có → không hỏi, không tải
    assert h.engine.downloaded == []


def test_ensure_model_asks_then_downloads_with_progress(h) -> None:
    h.confirm_answer = False
    assert not h.win.ensure_model("medium") and h.engine.downloaded == []
    h.confirm_answer = True
    assert h.win.ensure_model("medium") and h.engine.downloaded == ["medium"]
    assert "Đã tải mô hình medium" in h.win._status_label.text()


def test_download_failure_shows_vietnamese_error(h) -> None:
    h.engine.download_error = AppError("Không tải được mô hình 'medium'. Lần đầu dùng một mô hình cần kết nối Internet.")
    assert not h.win.download_model("medium")
    assert h.errors and "Internet" in h.errors[-1]


def test_download_can_be_cancelled(h) -> None:
    h.engine.download_delay = 0.05
    QTimer.singleShot(60, lambda: h.win._download_dialog.canceled.emit())  # như bấm nút Hủy
    assert not h.win.download_model("medium")
    assert h.engine.downloaded == [] and "hủy" in h.win._status_label.text()


def test_download_progress_updates_dialog_in_gui_thread(h, monkeypatch) -> None:
    """TC-05 (Vòng 3): cập nhật QProgressDialog từ luồng tải làm bản .exe sập — mọi cập nhật phải ở luồng giao diện."""
    import threading

    from app.ui import main_window

    seen: list[int] = []

    class Recording(main_window.QProgressDialog):
        def setLabelText(self, text: str) -> None:  # noqa: N802
            seen.append(threading.get_ident())
            super().setLabelText(text)

    monkeypatch.setattr(main_window, "QProgressDialog", Recording)
    assert h.win.download_model("medium")
    assert seen and set(seen) == {threading.get_ident()}


def test_ctrl_z_in_text_box_undoes_app_command_unless_typing(edited) -> None:
    """TC-10 (Vòng 3): tách xong con trỏ còn trong ô chữ → Ctrl+Z phải hoàn tác lệnh tách, không bị ô chữ nuốt mất.
    Đang gõ dở thì Ctrl+Z vẫn chỉ hoàn tác chữ trong ô."""
    from PySide6.QtTest import QTest

    w = edited.win
    w.show()
    w.activateWindow()
    QApplication.processEvents()
    ed = w.cue_editor.text
    n = len(_db(w))
    ctrl = Qt.KeyboardModifier.ControlModifier
    ed.setFocus()
    cursor = ed.textCursor()
    cursor.setPosition(ed.toPlainText().index("từ02"))
    ed.setTextCursor(cursor)
    QTest.keyClick(ed, Qt.Key.Key_T, ctrl)
    assert len(_db(w)) == n + 1
    ed.setFocus()
    QTest.keyClick(ed, Qt.Key.Key_Z, ctrl)
    assert len(_db(w)) == n
    ed.setFocus()
    QTest.keyClick(ed, Qt.Key.Key_Y, ctrl)
    assert len(_db(w)) == n + 1
    before = ed.toPlainText()
    QTest.keyClicks(ed, "abc")
    QTest.keyClick(ed, Qt.Key.Key_Z, ctrl)
    assert ed.toPlainText() == before and len(_db(w)) == n + 1  # chỉ bỏ chữ vừa gõ


def test_ctrl_z_in_time_box_undoes_app_command_unless_typing(edited) -> None:
    """L10 (TC-17, TC-31 trên .exe): sửa giờ trong ô Kết thúc rồi Enter → Ctrl+Z ngay trong ô đó phải hoàn tác lệnh.
    Đang gõ dở giờ thì Ctrl+Z chỉ bỏ phần vừa gõ trong ô."""
    from PySide6.QtTest import QTest

    w = edited.win
    w.show()
    w.activateWindow()
    QApplication.processEvents()
    ctrl = Qt.KeyboardModifier.ControlModifier
    box = w.cue_editor.end
    cue = w.cue_editor.cue
    assert cue is not None
    original = cue.end_ms
    box.setFocus()
    box.selectAll()
    QTest.keyClicks(box, format_clock(original + 200))
    QTest.keyClick(box, Qt.Key.Key_Return)
    assert _cue_end(w, cue.id) == original + 200
    box.setFocus()
    QTest.keyClick(box, Qt.Key.Key_Z, ctrl)
    assert _cue_end(w, cue.id) == original
    QTest.keyClick(box, Qt.Key.Key_Y, ctrl)
    assert _cue_end(w, cue.id) == original + 200
    shown = box.text()
    QTest.keyClicks(box, "9")
    QTest.keyClick(box, Qt.Key.Key_Z, ctrl)
    assert box.text() == shown and _cue_end(w, cue.id) == original + 200  # chỉ bỏ phần vừa gõ


def _cue_end(w, cue_id: int) -> int:
    return next(c.end_ms for c in _db(w) if c.id == cue_id)


# ---------------------------------------------------------------- v1.1 A1: màn hình khởi động, thanh công cụ, chủ đề


def test_welcome_page_until_project_opened(h, vn_dir: Path, video: Path) -> None:
    w = h.win
    assert w._pages.currentWidget() is w.welcome
    assert w.welcome.cards == [] and not w.welcome.empty_label.isHidden()
    assert w.create_project(vn_dir / "Dự án A", "Dự án A", video)
    assert w._pages.currentIndex() == 1


def test_welcome_recent_cards_open_project(h, qapp, tmp_path: Path, vn_dir: Path, video: Path) -> None:
    assert h.win.create_project(vn_dir / "Dự án A", "Dự án A", video)
    h.win.close()
    w = h.window(tmp_path)  # lần mở ứng dụng sau
    h.win = w
    cards = w.welcome.cards
    assert len(cards) == 1 and cards[0].title.text() == "Dự án A"
    assert "video thử.mp4" in cards[0].detail.text() and "chưa có phụ đề" in cards[0].detail.text()
    cards[0].activated.emit(cards[0].folder)
    assert w.context is not None and w.context.project.name == "Dự án A"


def test_welcome_card_for_missing_project(h, tmp_path: Path) -> None:
    RecentProjects(h.settings).add(tmp_path / "đã xóa")
    w = h.window(tmp_path)
    try:
        assert len(w.welcome.cards) == 1 and "Không mở được" in w.welcome.cards[0].detail.text()
    finally:
        w.close()


def test_toolbar_has_icons_and_shortcut_tooltips(h) -> None:
    w = h.win
    tips = {key: act.toolTip() for key, act in w._tool_actions.items()}
    assert tips["new"] == "Dự án mới (Ctrl+N)" and tips["open"] == "Mở (Ctrl+O)"
    assert tips["transcribe"] == "Tạo phụ đề (Ctrl+R)" and tips["check"] == "Kiểm tra (F7)"
    assert tips["undo"] == "Hoàn tác (Ctrl+Z)" and tips["redo"] == "Làm lại (Ctrl+Y)"
    assert all(not act.icon().isNull() for act in w._tool_actions.values())
    assert "Ctrl+E" in w._export_btn.toolTip() and not w._export_btn.isEnabled()


def test_theme_switch_saves_setting_and_recolors(h, qapp) -> None:
    from app.ui.theme import DARK, LIGHT, ThemeMode, current_theme

    w = h.win
    model = w.cue_model
    model.set_cues([Cue(1, 0, 1_000, "a" * 20, needs_review=True)], max_cps=17.0)
    try:
        w.apply_theme_mode(ThemeMode.DARK)
        assert h.settings.value("ui/theme") == "dark" and current_theme() is DARK
        assert model.data(model.index(0, COL_CPS), Qt.ItemDataRole.ForegroundRole).color() == QColor(DARK.danger)
        assert model.data(model.index(0, COL_TEXT), Qt.ItemDataRole.BackgroundRole).color() == QColor(DARK.review_bg)
        assert w._theme_actions[ThemeMode.DARK].isChecked()
        header = w._table.horizontalHeader()  # QSS đổi cỡ chữ → cột thời gian vẫn đủ rộng
        assert header.sectionSize(COL_START) >= w._table.fontMetrics().horizontalAdvance(COLUMN_SAMPLES[COL_START])
    finally:
        w.apply_theme_mode(ThemeMode.LIGHT)
    assert current_theme() is LIGHT


# ---------------------------------------------------------------- v1.1 A2: hộp thoại Cài đặt


def test_settings_dialog_validates_rules_and_resets_netflix(qapp) -> None:
    from app.domain.models import SegmentationRules
    from app.ui.dialogs.settings_dialog import SettingsDialog, SettingsValues
    from app.ui.theme import ThemeMode

    d = SettingsDialog(SettingsValues(ThemeMode.SYSTEM, Path("m"), {"vi": "large-v3-turbo"}, True,
                                      SegmentationRules(max_cps=20.0)), "Dự án A")  # fmt: skip
    ok_btn = d.buttons.buttons()[0]
    assert d.rule_inputs["max_cps"].text() == "20,0"  # dấu phẩy thập phân như cột CPS (TC-26)
    d.rule_inputs["max_duration_ms"].setValue(500)  # ≤ thời lượng tối thiểu 833
    assert d.problems() == ["Thời lượng tối đa phải lớn hơn thời lượng tối thiểu."]
    assert not ok_btn.isEnabled() and not d.problems_label.isHidden()
    d.reset_netflix()
    assert d.problems() == [] and ok_btn.isEnabled()
    v = d.values()
    assert v.rules == SegmentationRules() and v.models["vi"] == "large-v3-turbo" and v.vad_filter


def test_settings_dialog_without_project_disables_rules(qapp) -> None:
    from app.ui.dialogs.settings_dialog import SettingsDialog, SettingsValues
    from app.ui.theme import ThemeMode

    d = SettingsDialog(SettingsValues(ThemeMode.DARK, Path("m"), {}, False, None))
    assert not d.netflix_btn.isEnabled() and d.problems() == []
    v = d.values()
    assert v.rules is None and v.theme is ThemeMode.DARK and not v.vad_filter


def test_apply_settings_rules_revalidate_now(h, vn_dir: Path, video: Path) -> None:
    from dataclasses import replace

    w = h.win
    assert w.create_project(vn_dir / "Dự án A", "Dự án A", video)
    assert w.start_transcription("small", None)
    wait_until(lambda: not w.is_running)
    w.revalidate_now()
    before = w.current_settings()
    strict = replace(before.rules, max_cps=1.0)  # mọi dòng đều "đọc quá nhanh"
    cues_before = w.cue_model.cues()
    assert w.apply_settings(replace(before, rules=strict))
    assert w.context.project.rules.max_cps == 1.0 and w.cue_model.max_cps == 1.0
    assert sum(i.code == "CPS_TOO_HIGH" for i in w.issues) == len(cues_before)  # kiểm tra lại ngay, không cần chờ
    assert w.cue_model.cues() == cues_before  # không chia lại dòng
    assert "Đã lưu quy tắc" in w._status_label.text()


def test_apply_settings_saves_models_vad_and_theme(h, vn_dir: Path, video: Path) -> None:
    from dataclasses import replace

    from app.ui.theme import ThemeMode

    w = h.win
    values = replace(w.current_settings(), models={"vi": "medium", "en": "base", "auto": "tiny"}, vad_filter=False)
    assert w.apply_settings(values)
    assert w.model_for_language("vi") == "medium" and w.model_for_language(None) == "tiny"
    assert w.vad_filter is False
    assert w.create_project(vn_dir / "Dự án A", "Dự án A", video)
    assert w.start_transcription("small", None)
    wait_until(lambda: not w.is_running)
    assert h.engine.transcribe_calls[-1]["vad_filter"] is False
    assert w.apply_settings(replace(w.current_settings(), theme=ThemeMode.DARK))
    assert h.settings.value("ui/theme") == "dark"
    w.apply_theme_mode(ThemeMode.LIGHT)


# ---------------------------------------------------------------- v1.1 A3: tìm và thay thế


def _with_cues(h, vn_dir: Path, video: Path) -> MainWindow:
    w = h.win
    assert w.create_project(vn_dir / "Dự án A", "Dự án A", video)
    assert w.start_transcription("small", None)
    wait_until(lambda: not w.is_running)
    return w


def test_find_navigates_and_highlights(h, vn_dir: Path, video: Path) -> None:
    w = _with_cues(h, vn_dir, video)
    word = w.cue_model.cue_at(1).text.split()[0]
    w.open_find(False)
    assert not w.find_bar.isHidden() and w.find_bar.replace_edit.isHidden()
    w.find_bar.find_edit.setText(word)
    total = len(w.matches)
    assert total >= 1 and w.find_bar.count_label.text() == f"{total} kết quả"
    m = w.find_next(True)
    assert w.current_cue().id == m.cue_id
    assert w.cue_editor.text.textCursor().selectedText() == w.current_cue().text[m.start:m.end]
    assert w.find_bar.count_label.text() == f"1/{total}"
    w.find_bar.find_edit.setText("không-có-chữ-này")
    assert w.matches == [] and w.find_bar.count_label.text() == "Không tìm thấy"


def test_replace_all_is_one_undo_step(h, vn_dir: Path, video: Path) -> None:
    w = _with_cues(h, vn_dir, video)
    before = [c.text for c in w.cue_model.cues()]
    w.open_find(True)
    assert not w.find_bar.replace_edit.isHidden()
    w.find_bar.find_edit.setText(" ")  # mọi khoảng trắng giữa các từ
    w.find_bar.replace_edit.setText(" · ")
    expected = sum(t.count(" ") for t in before)
    depth = w.editor.stack.count()
    assert w.replace_all() == expected
    assert w.editor.stack.count() == depth + 1
    assert "Đã thay" in w._status_label.text() and str(expected) in w._status_label.text()
    assert all(c.source.value == "manual" for c in w.cue_model.cues() if " · " in c.text)
    w.undo()
    assert [c.text for c in w.cue_model.cues()] == before


def test_replace_current_then_moves_on(h, vn_dir: Path, video: Path) -> None:
    w = _with_cues(h, vn_dir, video)
    w.open_find(True)
    w.find_bar.find_edit.setText(w.cue_model.cue_at(0).text.split()[0])
    total = len(w.matches)
    w.find_bar.replace_edit.setText("XYZ")
    assert not w.replace_current()  # lần đầu: chỉ chọn chỗ đầu tiên
    assert w.replace_current()
    assert len(w.matches) == total - 1
    assert "XYZ" in w.cue_model.cue_at(0).text
    assert w.editor.stack.undoText() == "Thay thế"


# ---------------------------------------------------------------- v1.1 A4: nhập SRT/VTT


def test_import_subtitles_replaces_undoably_and_validates(h, vn_dir: Path, video: Path) -> None:
    w = _with_cues(h, vn_dir, video)
    before = [(c.start_ms, c.text) for c in w.cue_model.cues()]
    asked: list[tuple[int, int]] = []
    w._ask_import_replace = lambda edited, total: (asked.append((edited, total)), (True, False))[1]  # type: ignore[method-assign]
    vtt = vn_dir / "phụ đề có sẵn.vtt"
    vtt.write_text("WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nmột\n\n00:00:01.500 --> 00:00:02.500\nchồng lấn\n",
                   encoding="utf-8")  # fmt: skip
    assert w.import_subtitles(vtt)
    assert asked == [(0, len(before))]  # đã có phụ đề → cảnh báo
    assert [c.text for c in w.cue_model.cues()] == ["một", "chồng lấn"]
    assert all(c.source.value == "imported" for c in w.cue_model.cues())
    assert any(i.code == "OVERLAP" for i in w.issues)  # đã chạy kiểm tra ngay
    assert "Đã nhập 2 dòng" in w._status_label.text()
    w.undo()
    assert [(c.start_ms, c.text) for c in w.cue_model.cues()] == before


def test_import_cancelled_or_broken_file_changes_nothing(h, vn_dir: Path, video: Path) -> None:
    w = _with_cues(h, vn_dir, video)
    before = w.cue_model.cues()
    srt = vn_dir / "ok.srt"
    srt.write_text("1\n00:00:01,000 --> 00:00:02,000\nmột\n", encoding="utf-8")
    w._ask_import_replace = lambda edited, total: (False, False)  # type: ignore[method-assign]
    assert not w.import_subtitles(srt) and w.cue_model.cues() == before
    bad = vn_dir / "hỏng.srt"
    bad.write_text("1\n00:00:01,000 --> 00:00:02,000\nmột\n\n2\nkhông có giờ\nhai\n", encoding="utf-8")
    assert not w.import_subtitles(bad)
    assert h.errors and "Dòng 6" in h.errors[-1] and w.cue_model.cues() == before


def test_import_into_empty_project_does_not_ask(h, vn_dir: Path, video: Path) -> None:
    w = h.win
    assert w.create_project(vn_dir / "Dự án A", "Dự án A", video)
    w._ask_import_replace = lambda edited, total: pytest.fail("không được hỏi")  # type: ignore[method-assign]
    srt = vn_dir / "ok.srt"
    srt.write_text("1\n00:00:01,000 --> 00:00:02,000\nmột\n", encoding="utf-8")
    assert w.import_subtitles(srt) and w.cue_model.rowCount() == 1


# ---------------------------------------------------------------- v1.1 A5: xuất ASS


def test_export_ass_uses_saved_style(h, vn_dir: Path, video: Path) -> None:
    from dataclasses import replace

    from app.domain.models import SubtitleStyle

    w = _with_cues(h, vn_dir, video)
    style = SubtitleStyle("Segoe UI", 70, "#FFFF00", "#101010", 2.0, True)
    assert w.apply_settings(replace(w.current_settings(), style=style))
    assert w.subtitle_style == style
    out = w.export("ass", vn_dir / "xuất" / "phụ đề.ass")
    text = out.read_text(encoding="utf-8")
    assert "Style: Default,Segoe UI,70,&H0000FFFF" in text and text.count("Dialogue:") == w.cue_model.rowCount()


def test_settings_style_tab_round_trip(qapp) -> None:
    from app.domain.models import SubtitleStyle
    from app.ui.dialogs.settings_dialog import SettingsDialog, SettingsValues
    from app.ui.theme import ThemeMode

    st = SubtitleStyle("Arial", 64, "#00FF00", "#000000", 4.0, False)
    d = SettingsDialog(SettingsValues(ThemeMode.LIGHT, Path("m"), style=st))
    assert d.values().style == st
    d.set_style(SubtitleStyle())
    assert d.values().style == SubtitleStyle()


def test_broken_style_setting_falls_back(h) -> None:
    h.settings.setValue("style/size", "rất to")
    from app.domain.models import SubtitleStyle

    assert h.win.subtitle_style == SubtitleStyle()


# ---------------------------------------------------------------- v1.1 A6: xuất video có phụ đề (hardsub)


def _video_harness(h, renderer) -> None:
    from app.services.video_export_service import VideoExportService

    base = h.factory

    def factory(models_dir: Path) -> Services:
        from dataclasses import replace

        return replace(base(models_dir), video_export=VideoExportService(renderer))

    h.factory = factory  # type: ignore[method-assign]


def test_video_export_runs_in_background_and_reports(qapp, tmp_path: Path, vn_dir: Path, video: Path) -> None:
    from tests.fakes import FakeHardsubRenderer

    harness = Harness(tmp_path)
    renderer = FakeHardsubRenderer()
    _video_harness(harness, renderer)
    w = harness.window(tmp_path)
    shown: list[Path] = []
    w._show_exported = lambda out, title: shown.append(out)  # type: ignore[method-assign]
    try:
        assert w.create_project(vn_dir / "Dự án A", "Dự án A", video)
        assert w.start_transcription("small", None)
        wait_until(lambda: not w.is_running)
        w.fix_overlaps()
        w.revalidate_now()
        harness.confirm_answer = True  # cảnh báo (nếu có) → vẫn xuất
        dst = vn_dir / "xuất" / "video có phụ đề.mp4"
        assert w.start_video_export(dst)
        assert w.is_running and not w._act_export_srt.isEnabled()  # khóa sửa/xuất khi đang chạy
        wait_until(lambda: not w.is_running)
        assert shown == [dst] and dst.read_bytes() == b"mp4"
        assert "Đã xuất video" in w._status_label.text()
    finally:
        w.close()


def test_video_export_cancel_and_blocked_by_critical(qapp, tmp_path: Path, vn_dir: Path, video: Path) -> None:
    from tests.fakes import FakeHardsubRenderer

    harness = Harness(tmp_path)
    renderer = FakeHardsubRenderer(block=True)
    _video_harness(harness, renderer)
    w = harness.window(tmp_path)
    w._show_exported = lambda out, title: pytest.fail("không được báo xong")  # type: ignore[method-assign]
    try:
        assert w.create_project(vn_dir / "Dự án A", "Dự án A", video)
        assert w.start_transcription("small", None)
        wait_until(lambda: not w.is_running)
        harness.confirm_answer = True
        assert w.start_video_export(vn_dir / "a.mp4")
        assert renderer.started.wait(5)
        w.cancel_transcription()
        assert w._status_label.text() == "Đang dừng xuất video…"
        wait_until(lambda: not w.is_running)
        assert "Đã hủy xuất video" in w._status_label.text() and not (vn_dir / "a.mp4").exists()
        # Lỗi nghiêm trọng (dòng rỗng) → chặn, không chạy ffmpeg.
        cue = w.cue_model.cue_at(0)
        w.cue_editor.set_cue(cue)
        assert w.commit_text("   ")
        calls = len(renderer.calls)
        assert not w.start_video_export(vn_dir / "b.mp4")
        assert len(renderer.calls) == calls and any("lỗi nghiêm trọng" in e for e in harness.errors)
    finally:
        w.close()


# ---------------------------------------------------------------- v1.1 B1: dải dạng sóng


def test_waveform_loads_and_drag_edits_timing_undoably(h, vn_dir: Path, video: Path) -> None:
    w = _with_cues(h, vn_dir, video)
    wv = w.video_panel.waveform
    wait_until(lambda: wv.has_waveform)  # vẽ lại sau lần tạo phụ đề đầu tiên (FakeExtractor đã ghi WAV)
    cue = w.cue_model.cue_at(0)
    assert w.set_timing_from_waveform(cue.id, cue.start_ms, cue.end_ms + 300)
    assert w.cue_model.cue_at(0).end_ms == cue.end_ms + 300
    assert w.editor.stack.undoText() == "Sửa thời gian"
    w.undo()
    assert w.cue_model.cue_at(0).end_ms == cue.end_ms
    assert [c.id for c in wv._cues] == [c.id for c in w.cue_model.cues()]


def test_waveform_reloaded_when_opening_project(h, tmp_path: Path, vn_dir: Path, video: Path) -> None:
    w = _with_cues(h, vn_dir, video)
    folder = w.context.folder
    w.close()
    w2 = h.window(tmp_path)
    h.win = w2
    assert w2.open_project(folder)
    wait_until(lambda: w2.video_panel.waveform.has_waveform)


def test_issue_dock_does_not_push_window_taller_than_a_1080p_screen(edited) -> None:
    """TC-32 trên .exe (v1.1): thêm thanh công cụ + dạng sóng làm chiều cao tối thiểu khi mở bảng kiểm tra lên ~800 px
    logic (≈1000 px thật ở tỉ lệ 125%) → cửa sổ tự cao vượt màn hình, không thu nhỏ được. 1080p ở 150% còn ~690 px."""
    w = edited.win
    w.show()
    w._validation_dock.show()
    QApplication.processEvents()
    assert w.minimumSizeHint().height() <= 660
