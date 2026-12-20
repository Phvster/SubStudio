"""Cửa sổ chính: dự án, tạo phụ đề chạy nền, trình phát + phụ đề chồng video (Vòng 2), bảng phụ đề, xuất SRT/VTT."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QByteArray, QModelIndex, QSettings, QStandardPaths, Qt, QThread, QUrl
from PySide6.QtGui import QAction, QCloseEvent, QDesktopServices, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from app.domain.editing import find_overlaps
from app.domain.errors import AppError
from app.domain.models import Cue, SegmentationRules
from app.services.container import Services
from app.services.project_service import DB_NAME, ProjectContext
from app.services.transcription_service import TranscriptionResult, default_model_for
from app.ui.dialogs.new_project_dialog import VIDEO_FILTER, NewProjectDialog
from app.ui.dialogs.retranscribe_dialog import RetranscribeDialog
from app.ui.dialogs.vocabulary_dialog import VocabularyDialog
from app.ui.dialogs.transcribe_dialog import TranscribeDialog
from app.ui.formatting import format_decimal, media_summary
from app.ui.models.cue_table_model import COL_TEXT, COLUMN_SAMPLES, CueTableModel
from app.ui.editing_controller import EditController
from app.ui.playback_controller import PlaybackController
from app.ui.recent_projects import RecentProjects
from app.ui.widgets.cue_editor import CueEditorPanel
from app.ui.widgets.video_panel import VideoPanel
from app.ui.workers import TranscriptionWorker

logger = logging.getLogger(__name__)


def _model_key(language: str | None) -> str:
    """Khóa QSettings nhớ mô hình theo ngôn ngữ (mỗi ngôn ngữ một mặc định riêng)."""
    return f"last_model/{language or 'auto'}"

APP_NAME = "SubStudio"

ServicesFactory = Callable[[Path], Services]


class MainWindow(QMainWindow):
    """Mọi thao tác có hai tầng: ``*_dialog()`` hỏi người dùng, rồi gọi hàm thực hiện nhận tham số
    (``create_project``, ``import_video``, ``start_transcription``, ``export``…) — test gọi thẳng tầng dưới."""

    def __init__(self, services_factory: ServicesFactory, settings: QSettings, default_models_dir: Path) -> None:
        super().__init__()
        self._settings = settings
        self._default_models_dir = default_models_dir
        self._factory = services_factory
        self._services = services_factory(self.models_dir)
        self._recent = RecentProjects(settings)
        self._ctx: ProjectContext | None = None
        self._thread: QThread | None = None
        self._worker: TranscriptionWorker | None = None
        self._close_after_worker = False

        self._model = CueTableModel()
        self._video_panel = VideoPanel()
        self._playback = PlaybackController(self._video_panel, self)
        self._syncing_selection = False
        self._editor = EditController(lambda: self._services.editing, lambda: self._ctx,
                                     lambda message, detail: self._show_error(message, detail), self)
        self._editor.cuesChanged.connect(self._on_cues_changed)
        self._cue_editor = CueEditorPanel()
        self._focus_override: int | None = None
        self._build_ui()
        self._build_menu()
        self.resize(1100, 700)
        self._refresh()

    # ================================================================ dựng giao diện

    def _build_ui(self) -> None:
        self._project_label = QLabel()
        self._project_label.setStyleSheet("font-size: 15px; font-weight: 600;")
        self._media_label = QLabel()
        self._media_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self._import_btn = QPushButton("Nhập video…")
        self._import_btn.clicked.connect(self.import_video_dialog)
        self._transcribe_btn = QPushButton("Tạo phụ đề…")
        self._transcribe_btn.clicked.connect(self.start_transcription_dialog)

        info = QVBoxLayout()
        info.addWidget(self._project_label)
        info.addWidget(self._media_label)
        top = QHBoxLayout()
        top.addLayout(info, 1)
        top.addWidget(self._import_btn)
        top.addWidget(self._transcribe_btn)

        self._table = QTableView()
        self._table.setModel(self._model)
        self._table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self._table.setWordWrap(False)
        vheader = self._table.verticalHeader()
        vheader.setVisible(False)
        # Cue tối đa 2 dòng (max_lines): chiều cao cố định đủ 2 dòng chữ, không tính lại theo nội dung.
        vheader.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        vheader.setDefaultSectionSize(self._table.fontMetrics().lineSpacing() * 2 + 10)
        header = self._table.horizontalHeader()
        # Độ rộng cột tính từ fontMetrics của chuỗi mẫu rộng nhất → "00:00:01,000" không bị cắt "…".
        metrics, header_metrics = self._table.fontMetrics(), header.fontMetrics()
        for col, sample in COLUMN_SAMPLES.items():
            title = str(self._model.headerData(col, Qt.Orientation.Horizontal))
            width = max(metrics.horizontalAdvance(sample), header_metrics.horizontalAdvance(title)) + 24
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            header.resizeSection(col, width)
        header.setSectionResizeMode(COL_TEXT, QHeaderView.ResizeMode.Stretch)

        self._summary_label = QLabel()
        self._summary_label.setStyleSheet("color: gray;")

        # Bố cục (docs/KE_HOACH_PHAN_C.md mục 1): video trái | bảng phải; khung sửa dòng thêm ở C4 (splitter dọc).
        table_box = QWidget()
        table_layout = QVBoxLayout(table_box)
        table_layout.setContentsMargins(0, 0, 0, 0)
        table_layout.addWidget(self._table, 1)
        table_layout.addWidget(self._summary_label)
        self._hsplit = QSplitter(Qt.Orientation.Horizontal)
        self._hsplit.addWidget(self._video_panel)
        self._hsplit.addWidget(table_box)
        self._hsplit.setStretchFactor(0, 5)
        self._hsplit.setStretchFactor(1, 6)
        self._vsplit = QSplitter(Qt.Orientation.Vertical)
        self._vsplit.addWidget(self._hsplit)
        self._vsplit.addWidget(self._cue_editor)
        self._vsplit.setStretchFactor(0, 5)
        self._vsplit.setStretchFactor(1, 1)
        self._vsplit.setSizes([560, 170])
        self._hsplit.setSizes([500, 600])
        for splitter, key in ((self._hsplit, "hsplit"), (self._vsplit, "vsplit")):
            state = self._settings.value(f"layout/{key}")
            defaults = splitter.sizes()
            if isinstance(state, QByteArray) and splitter.restoreState(state) and 0 in splitter.sizes():
                splitter.setSizes(defaults)  # bố cục cũ (vd. trước khi có khung sửa dòng) làm mất một khung → mặc định

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addLayout(top)
        layout.addWidget(self._vsplit, 1)
        self.setCentralWidget(central)

        # Đồng bộ hai chiều trình phát ↔ bảng.
        self._table.selectionModel().currentRowChanged.connect(self._on_table_row_changed)
        self._playback.currentRowChanged.connect(self._select_row_from_playback)
        # Phím tắt (quyết định 5 Vòng 2): Space khi không gõ trong ô chữ (ô chữ tự giữ phím Space), Ctrl+Space mọi nơi.
        for keys, slot in (
            ("Space", self._video_panel.toggle_play),
            ("Ctrl+Space", self._video_panel.toggle_play),
            ("Left", lambda: self._video_panel.step(-1_000)),
            ("Right", lambda: self._video_panel.step(1_000)),
            ("Shift+Left", lambda: self._video_panel.step(-5_000)),
            ("Shift+Right", lambda: self._video_panel.step(5_000)),
            # Khung sửa dòng (C4). "[" "]" chỉ chạy khi không gõ trong ô chữ (ô chữ tự giữ phím in được).
            ("[", self.set_start_from_playhead),
            ("]", self.set_end_from_playhead),
            ("Ctrl+T", self._cue_editor.request_split),
            ("Ctrl+M", self.merge_current_with_next),
        ):
            QShortcut(QKeySequence(keys), self, activated=slot)
        self._table.setSelectionMode(QTableView.SelectionMode.ExtendedSelection)  # chọn nhiều dòng để dịch mốc

        ed = self._cue_editor
        ed.textCommitted.connect(self.commit_text)
        ed.timingRequested.connect(self.set_timing)
        ed.setStartFromPlayhead.connect(self.set_start_from_playhead)
        ed.setEndFromPlayhead.connect(self.set_end_from_playhead)
        ed.splitRequested.connect(self.split_current)
        ed.mergeRequested.connect(self.merge_current_with_next)
        ed.insertRequested.connect(self.insert_at_playhead)
        ed.deleteRequested.connect(self.delete_current)
        ed.reviewedRequested.connect(self.mark_current_reviewed)

        # Thanh trạng thái: thông điệp + tiến trình + nút Hủy.
        self._status_label = QLabel()
        self._progress = QProgressBar()
        self._progress.setFixedWidth(260)
        self._progress.setTextVisible(True)
        self._cancel_btn = QPushButton("Hủy")
        self._cancel_btn.clicked.connect(self.cancel_transcription)
        bar = self.statusBar()
        bar.addWidget(self._status_label, 1)
        bar.addPermanentWidget(self._progress)
        bar.addPermanentWidget(self._cancel_btn)
        self._progress.hide()
        self._cancel_btn.hide()

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("&Tệp")
        self._act_new = self._action(file_menu, "Dự án &mới…", self.new_project_dialog, QKeySequence.StandardKey.New)
        self._act_open = self._action(file_menu, "&Mở dự án…", self.open_project_dialog, QKeySequence.StandardKey.Open)
        self._recent_menu = file_menu.addMenu("Mở &gần đây")
        self._recent_menu.aboutToShow.connect(self._fill_recent_menu)
        file_menu.addSeparator()
        self._act_export_srt = self._action(file_menu, "Xuất &SRT…", lambda: self.export_dialog("srt"), "Ctrl+E")
        self._act_export_vtt = self._action(file_menu, "Xuất &VTT…", lambda: self.export_dialog("vtt"), "Ctrl+Shift+E")
        file_menu.addSeparator()
        self._action(file_menu, "&Thoát", self.close, QKeySequence.StandardKey.Quit)

        edit_menu = self.menuBar().addMenu("&Chỉnh sửa")
        self._act_undo = self._action(edit_menu, "&Hoàn tác", self.undo, QKeySequence.StandardKey.Undo)
        self._act_redo = self._action(edit_menu, "&Làm lại", self.redo, "Ctrl+Y")
        self._act_redo.setShortcuts([QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")])
        edit_menu.addSeparator()
        self._act_shift = self._action(edit_menu, "&Dịch thời gian…", self.shift_timing_dialog)
        stack = self._editor.stack
        # Nối vào phương thức (không dùng lambda) để Qt tự ngắt khi cửa sổ bị hủy.
        stack.undoTextChanged.connect(self._on_undo_text)
        stack.redoTextChanged.connect(self._on_redo_text)
        stack.canUndoChanged.connect(self._on_stack_state)
        stack.canRedoChanged.connect(self._on_stack_state)

        project_menu = self.menuBar().addMenu("&Dự án")
        self._act_vocabulary = self._action(project_menu, "&Từ điển dự án…", self.vocabulary_dialog)

        settings_menu = self.menuBar().addMenu("&Cài đặt")
        self._act_models_dir = self._action(settings_menu, "Thư mục mô hình…", self.choose_models_dir_dialog)

    def _action(self, menu: QMenu, text: str, slot: Callable[[], object],
                shortcut: QKeySequence | QKeySequence.StandardKey | str | None = None) -> QAction:  # fmt: skip
        act = QAction(text, self)
        if shortcut is not None:
            act.setShortcut(shortcut)
        act.triggered.connect(lambda checked=False: slot())
        menu.addAction(act)
        return act

    def _fill_recent_menu(self) -> None:
        self._recent_menu.clear()
        items = self._recent.items()
        if not items:
            act = self._recent_menu.addAction("(trống)")
            act.setEnabled(False)
            return
        for folder in items:
            act = self._recent_menu.addAction(folder)
            act.setEnabled(not self.is_running)
            act.triggered.connect(lambda checked=False, f=folder: self.open_project(Path(f)))
        self._recent_menu.addSeparator()
        self._recent_menu.addAction("Xóa danh sách", self._recent.clear)

    # ================================================================ trạng thái

    @property
    def is_running(self) -> bool:
        return self._thread is not None

    @property
    def context(self) -> ProjectContext | None:
        return self._ctx

    @property
    def cue_model(self) -> CueTableModel:
        return self._model

    @property
    def models_dir(self) -> Path:
        value = self._settings.value("models_dir")
        return Path(str(value)) if value else self._default_models_dir

    def _refresh(self) -> None:
        """Cập nhật nhãn và bật/tắt nút theo trạng thái hiện tại."""
        ctx, running = self._ctx, self.is_running
        media = ctx.repo.get_media() if ctx else None
        has_cues = self._model.rowCount() > 0

        self.setWindowTitle(f"{APP_NAME} — {ctx.project.name}" if ctx else APP_NAME)
        self._project_label.setText(f"Dự án: {ctx.project.name}" if ctx else "Chưa mở dự án")
        if ctx is None:
            self._media_label.setText("Vào menu Tệp → Dự án mới… hoặc Mở dự án… để bắt đầu.")
            self._media_label.setStyleSheet("")
        elif media is None:
            self._media_label.setText("Chưa có video. Bấm “Nhập video…”.")
            self._media_label.setStyleSheet("")

        self._act_new.setEnabled(not running)
        self._act_open.setEnabled(not running)
        self._act_models_dir.setEnabled(not running)
        self._act_vocabulary.setEnabled(ctx is not None and not running)
        self._act_undo.setEnabled(self._editor.stack.canUndo() and not running)
        self._act_redo.setEnabled(self._editor.stack.canRedo() and not running)
        self._act_shift.setEnabled(has_cues and not running)
        self._cue_editor.set_enabled_for_run(running)
        self._cue_editor.insert_btn.setEnabled(media is not None and not running)
        self._cue_editor.set_rules(ctx.project.rules if ctx else SegmentationRules())
        # B2: dự án mới luôn có video → nút "Nhập video…" chỉ hiện với dự án cũ (Vòng 1) chưa có video.
        legacy_without_media = ctx is not None and media is None
        self._import_btn.setVisible(legacy_without_media)
        self._import_btn.setEnabled(legacy_without_media and not running)
        self._transcribe_btn.setEnabled(ctx is not None and media is not None and not running)
        self._act_export_srt.setEnabled(has_cues and not running)
        self._act_export_vtt.setEnabled(has_cues and not running)

        n = self._model.rowCount()
        review = sum(self._model.cue_at(i).needs_review for i in range(n))
        self._summary_label.setText(f"{n} phụ đề · {review} đoạn cần xem lại (tô vàng)" if n else "")

    def _show_media(self) -> None:
        """Hiện thông tin video; cảnh báo đỏ nếu video gốc mất hoặc đã đổi."""
        if self._ctx is None:
            return
        media = self._ctx.repo.get_media()
        if media is None:
            self._video_panel.set_source(None)
            return
        try:
            self._services.media.require_media(self._ctx)
        except AppError as exc:
            self._media_label.setText(f"{media_summary(media)}\n⚠ {exc.user_message}")
            self._media_label.setStyleSheet("color: #b00020;")
            self._video_panel.set_source(None)
            return
        self._media_label.setText(media_summary(media))
        self._media_label.setStyleSheet("")
        self._video_panel.set_source(media.path)

    def _load_cues(self) -> None:
        self._model.set_cues(self._ctx.repo.list_cues() if self._ctx else [],
                             self._ctx.project.rules.max_cps if self._ctx else None)
        self._playback.set_cues(self._model.cues())  # cùng thứ tự (start_ms, id) → chỉ số dòng trùng nhau

    # ================================================================ biên tập (C3)

    @property
    def editor(self) -> EditController:
        return self._editor

    def _on_undo_text(self, text: str) -> None:
        self._act_undo.setText(f"&Hoàn tác: {text}" if text else "&Hoàn tác")

    def _on_redo_text(self, text: str) -> None:
        self._act_redo.setText(f"&Làm lại: {text}" if text else "&Làm lại")

    def _on_stack_state(self, _value: bool) -> None:
        self._refresh()

    def undo(self) -> None:
        if not self.is_running:
            self._editor.stack.undo()

    def redo(self) -> None:
        if not self.is_running:
            self._editor.stack.redo()

    def current_cue(self) -> Cue | None:
        index = self._table.currentIndex()
        return self._model.cue_at(index.row()) if index.isValid() else None

    def _on_cues_changed(self, focus_id: int | None) -> None:
        """Sau mỗi lần làm/hoàn tác/làm lại: nạp lại bảng + lớp phụ đề, chọn dòng liên quan (không tua video)."""
        if self._focus_override is not None:
            focus_id = self._focus_override  # vừa tự lưu khi chuyển dòng → giữ dòng người dùng vừa bấm
        previous_row = self._table.currentIndex().row()
        self._syncing_selection = True
        try:
            self._load_cues()
            row = self._model.row_of_id(focus_id)
            if row is None and self._model.rowCount():
                row = min(max(previous_row, 0), self._model.rowCount() - 1)  # vd. vừa xóa → chọn dòng kế
            if row is not None:
                self._table.selectRow(row)
                self._table.scrollTo(self._model.index(row, 0), QTableView.ScrollHint.EnsureVisible)
        finally:
            self._syncing_selection = False
        self._bind_editor()
        self._refresh()
        overlaps = find_overlaps(self._model.cues())
        if overlaps:
            first_row = (self._model.row_of_id(overlaps[0][0].id) or 0) + 1
            # Chồng lấn chỉ cảnh báo ở Vòng 2 (kiểm tra đầy đủ: Vòng 3).
            self._set_status(f"⚠ Có {len(overlaps)} chỗ chồng thời gian (đầu tiên: dòng {first_row} và {first_row + 1}).")

    # ================================================================ trình phát ↔ bảng

    @property
    def video_panel(self) -> VideoPanel:
        return self._video_panel

    @property
    def playback(self) -> PlaybackController:
        return self._playback

    def _on_table_row_changed(self, current: QModelIndex, _previous: QModelIndex) -> None:
        if self._syncing_selection:
            self._bind_editor()  # chọn dòng do trình phát/nạp lại → chỉ đổi khung sửa
            return
        if not current.isValid():
            return
        target = self._model.cue_at(current.row())
        # Quyết định 6: chuyển dòng khi chưa lưu → tự lưu nội dung dòng cũ (một bước hoàn tác), rồi mới chuyển.
        self._commit_pending_text(focus_id=target.id)
        self._bind_editor()
        row = self._model.row_of_id(target.id)
        if row is not None:
            self._playback.seek_to_row(row)  # người dùng chọn dòng → tua tới start_ms

    def _select_row_from_playback(self, row: int) -> None:
        if row < 0:
            return  # khoảng trống giữa hai cue: giữ nguyên dòng đang chọn
        if self._cue_editor.is_dirty or self._cue_editor.text.hasFocus():
            return  # đang gõ: không để video đang chạy kéo khung sửa sang dòng khác
        self._syncing_selection = True
        try:
            self._table.selectRow(row)
            self._table.scrollTo(self._model.index(row, 0), QTableView.ScrollHint.EnsureVisible)
        finally:
            self._syncing_selection = False
        self._bind_editor()

    def _bind_editor(self) -> None:
        cue = self.current_cue()
        bound = self._cue_editor.cue
        if bound is not None and cue is not None and bound.id == cue.id:
            if bound != cue:
                self._cue_editor.refresh_cue(cue)  # cùng dòng: cập nhật dữ liệu, giữ chữ đang gõ dở
            return
        self._cue_editor.set_cue(cue)

    def _commit_pending_text(self, focus_id: int | None = None) -> bool:
        ed = self._cue_editor
        if not ed.is_dirty or ed.cue is None:
            return False
        self._focus_override = focus_id
        try:
            return self._editor.edit_text(ed.cue, ed.text.toPlainText())
        finally:
            self._focus_override = None

    # ================================================================ thao tác khung sửa dòng (C4)

    @property
    def cue_editor(self) -> CueEditorPanel:
        return self._cue_editor

    def _editable(self) -> bool:
        return self._ctx is not None and not self.is_running

    def commit_text(self, text: str) -> bool:
        cue = self._cue_editor.cue
        if not self._editable() or cue is None:
            return False
        return self._editor.edit_text(cue, text)

    def set_timing(self, start_ms: int, end_ms: int, nudge: bool = False) -> bool:
        cue = self._cue_editor.cue
        if not self._editable() or cue is None:
            return False
        return self._editor.set_timing(cue, start_ms, end_ms, nudge=nudge)

    def set_start_from_playhead(self) -> bool:
        cue = self._cue_editor.cue
        if cue is None:
            return False
        pos = self._video_panel.position_ms
        if pos >= cue.end_ms:
            self._show_error("Vị trí phát đang ở sau thời điểm kết thúc của dòng này.", f"pos={pos}")
            return False
        return self.set_timing(pos, cue.end_ms)

    def set_end_from_playhead(self) -> bool:
        cue = self._cue_editor.cue
        if cue is None:
            return False
        pos = self._video_panel.position_ms
        if pos <= cue.start_ms:
            self._show_error("Vị trí phát đang ở trước thời điểm bắt đầu của dòng này.", f"pos={pos}")
            return False
        return self.set_timing(cue.start_ms, pos)

    def split_current(self, char_pos: int) -> bool:
        cue = self._cue_editor.cue
        if not self._editable() or cue is None:
            return False
        return self._editor.split(cue, char_pos)

    def merge_current_with_next(self) -> bool:
        cue = self._cue_editor.cue
        if not self._editable() or cue is None:
            return False
        self._commit_pending_text(focus_id=cue.id)
        row = self._model.row_of_id(cue.id)
        if row is None or row + 1 >= self._model.rowCount():
            self._show_error("Đây là dòng cuối, không có dòng sau để gộp.", "merge: no next")
            return False
        return self._editor.merge(self._model.cue_at(row), self._model.cue_at(row + 1))

    def insert_at_playhead(self) -> bool:
        if not self._editable():
            return False
        media = self._ctx.repo.get_media() if self._ctx else None
        self._commit_pending_text()
        return self._editor.insert_at(self._model.cues(), self._video_panel.position_ms,
                                      media.duration_ms if media else None)  # fmt: skip

    def delete_current(self) -> bool:
        cue = self._cue_editor.cue
        if not self._editable() or cue is None:
            return False
        return self._editor.delete(cue)

    def mark_current_reviewed(self) -> bool:
        cue = self._cue_editor.cue
        if not self._editable() or cue is None:
            return False
        return self._editor.mark_reviewed(cue)

    def selected_cues(self) -> list[Cue]:
        rows = sorted({i.row() for i in self._table.selectionModel().selectedRows()})
        return [self._model.cue_at(r) for r in rows]

    def shift_timing_dialog(self) -> None:
        if not self._editable() or self._model.rowCount() == 0:
            return
        selected = self.selected_cues()
        only_selected = len(selected) > 1
        scope = f"{len(selected)} dòng đang chọn" if only_selected else "TẤT CẢ các dòng"
        delta, ok = QInputDialog.getInt(self, "Dịch thời gian", f"Dịch {scope} (ms, âm = sớm hơn):", 0,
                                        -3_600_000, 3_600_000, 100)  # fmt: skip
        if ok and delta:
            self.shift_timing(delta, only_selected)

    def shift_timing(self, delta_ms: int, only_selected: bool = False) -> bool:
        if not self._editable():
            return False
        self._commit_pending_text()
        cues = self.selected_cues() if only_selected else self._model.cues()
        return self._editor.shift(cues, delta_ms)

    def _set_status(self, text: str) -> None:
        self._status_label.setText(text)

    # ================================================================ hộp thoại (tách riêng để test thay thế)

    def _show_error(self, message: str, detail: str = "") -> None:
        if detail:
            logger.warning("Lỗi hiển thị cho người dùng: %s | %s", message, detail)
        box = QMessageBox(QMessageBox.Icon.Warning, APP_NAME, message, QMessageBox.StandardButton.Ok, self)
        if detail:
            box.setDetailedText(detail)
        box.exec()

    def _show_info(self, message: str) -> None:
        QMessageBox.information(self, APP_NAME, message)

    def _confirm(self, message: str) -> bool:
        answer = QMessageBox.question(self, APP_NAME, message,
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)  # fmt: skip
        return answer == QMessageBox.StandardButton.Yes

    def _guard(self, action: Callable[[], object]) -> bool:
        """Chạy thao tác; AppError → hộp thoại tiếng Việt. Trả về True nếu thành công."""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            action()
        except AppError as exc:
            QApplication.restoreOverrideCursor()
            self._show_error(exc.user_message, exc.detail)
            return False
        QApplication.restoreOverrideCursor()
        return True

    # ================================================================ dự án

    def _default_location(self) -> Path:
        saved = self._settings.value("last_location")
        if saved:
            return Path(str(saved))
        docs = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        return Path(docs) / APP_NAME

    def new_project_dialog(self) -> None:
        video_dir = self._settings.value("last_video_dir")
        dialog = NewProjectDialog(self._default_location(), self, Path(str(video_dir)) if video_dir else None)
        if dialog.exec() != NewProjectDialog.DialogCode.Accepted or dialog.video_path is None:
            return
        self._settings.setValue("last_location", str(dialog.location))
        self._settings.setValue("last_video_dir", str(dialog.video_path.parent))
        self.create_project(dialog.project_folder, dialog.project_name, dialog.video_path)

    def create_project(self, folder: Path, name: str, video: Path) -> bool:
        """B2: probe + kiểm tra âm thanh TRƯỚC, rồi mới tạo thư mục dự án (đã gắn video)."""
        if self.is_running:
            return False
        result: list[ProjectContext] = []

        def create() -> None:
            media = self._services.media.probe_for_import(video)
            result.append(self._services.projects.create_project(folder, name, media))

        if not self._guard(create):
            return False
        self._set_context(result[0])
        self._set_status("Đã tạo dự án. Bấm “Tạo phụ đề…” để bắt đầu.")
        return True

    def open_project_dialog(self) -> None:
        start = str(self._default_location())
        path, _ = QFileDialog.getOpenFileName(self, "Mở dự án", start, f"Dự án {APP_NAME} ({DB_NAME})")
        if path:
            self.open_project(Path(path).parent)

    def open_project(self, folder: Path) -> bool:
        if self.is_running:
            return False
        result: list[ProjectContext] = []
        if not self._guard(lambda: result.append(self._services.projects.open_project(folder))):
            if not (Path(folder) / DB_NAME).is_file():
                self._recent.remove(str(folder))
            return False
        self._set_context(result[0])
        self._set_status(f"Đã mở dự án {folder}")
        return True

    def _set_context(self, ctx: ProjectContext) -> None:
        if self._ctx is not None:
            self._ctx.close()
        self._ctx = ctx
        self._editor.clear()
        self._recent.add(ctx.folder)
        self._load_cues()
        self._refresh()
        self._show_media()

    # ================================================================ video

    # ================================================================ từ điển dự án

    def vocabulary_dialog(self) -> None:
        if self._ctx is None or self.is_running:
            return
        dialog = VocabularyDialog(self._services.projects.get_vocabulary(self._ctx), self)
        if dialog.exec() == VocabularyDialog.DialogCode.Accepted:
            self.save_vocabulary(dialog.raw_text)

    def save_vocabulary(self, raw: str) -> bool:
        if self._ctx is None or self.is_running:
            return False
        ctx = self._ctx
        result: list[list[str]] = []
        if not self._guard(lambda: result.append(self._services.projects.set_vocabulary(ctx, raw))):
            return False
        self._set_status(f"Đã lưu từ điển dự án ({len(result[0])} mục). Có hiệu lực ở lần tạo phụ đề tiếp theo.")
        return True

    def import_video_dialog(self) -> None:
        """Chỉ dùng cho dự án cũ (Vòng 1) chưa có video; dự án mới gắn video ngay khi tạo."""
        if self._ctx is None or self._ctx.repo.get_media() is not None:
            return
        start = str(self._settings.value("last_video_dir") or self._ctx.folder.parent)
        path, _ = QFileDialog.getOpenFileName(self, "Nhập video", start, VIDEO_FILTER)
        if path:
            self._settings.setValue("last_video_dir", str(Path(path).parent))
            self.import_video(Path(path))

    def import_video(self, path: Path) -> bool:
        if self._ctx is None or self.is_running:
            return False
        ctx = self._ctx
        if not self._guard(lambda: self._services.media.import_media(ctx, path)):
            return False
        self._refresh()
        self._show_media()
        self._set_status("Đã nhập video. Bấm “Tạo phụ đề…” để bắt đầu.")
        return True

    # ================================================================ tạo phụ đề (chạy nền)

    def start_transcription_dialog(self) -> None:
        if self._ctx is None or self.is_running:
            return
        if not self.confirm_retranscribe():
            return
        last_lang = self._settings.value("last_language")
        dialog = TranscribeDialog(
            self._services.transcription.is_model_downloaded,
            self.model_for_language,
            default_language=str(last_lang) if last_lang else None,
            has_existing_cues=self._model.rowCount() > 0,
            parent=self,
        )
        if dialog.exec() != TranscribeDialog.DialogCode.Accepted:
            return
        self._settings.setValue(_model_key(dialog.language), dialog.model_name)
        self._settings.setValue("last_language", dialog.language or "")
        self.start_transcription(dialog.model_name, dialog.language)

    def model_for_language(self, language: str | None) -> str:
        """Mô hình đã dùng lần trước cho ngôn ngữ này; chưa có → mặc định theo ngôn ngữ (CLAUDE.md, Vòng 2 quyết định 9)."""
        saved = self._settings.value(_model_key(language))
        return str(saved) if saved else default_model_for(language)

    def _ask_retranscribe(self, edited_count: int) -> tuple[bool, bool]:
        """(tiếp tục?, xuất SRT trước?) — tách riêng để test thay thế."""
        dialog = RetranscribeDialog(edited_count, self)
        dialog.exec()
        return dialog.accepted_choice, dialog.backup.isChecked()

    def confirm_retranscribe(self) -> bool:
        """C4: đã có chỉnh sửa (cue manual hoặc có edited_at) → cảnh báo; mặc định xuất SRT bản hiện tại trước khi thay."""
        self._commit_pending_text()
        edited = sum(c.is_edited for c in self._model.cues())
        if edited == 0:
            return True
        proceed, backup = self._ask_retranscribe(edited)
        if not proceed:
            return False
        if backup and self._ctx is not None:
            dst = self._services.export.backup_path(self._ctx, "srt", datetime.now())
            if self.export("srt", dst) is None:
                return False  # không xuất được bản lưu → không thay, tránh mất bản sửa
        return True

    def start_transcription(self, model_name: str, language: str | None) -> bool:
        if self._ctx is None or self.is_running:
            return False
        thread = QThread(self)
        worker = TranscriptionWorker(self._services.transcription, self._ctx, model_name, language)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.progress.connect(self._on_progress)
        worker.succeeded.connect(self._on_succeeded)
        worker.failed.connect(self._on_failed)
        worker.cancelled.connect(self._on_cancelled)
        worker.done.connect(thread.quit)
        thread.finished.connect(self._on_thread_finished)
        self._thread, self._worker = thread, worker

        self._progress.setRange(0, 1000)
        self._progress.setValue(0)
        self._progress.show()
        self._cancel_btn.setEnabled(True)
        self._cancel_btn.setText("Hủy")
        self._cancel_btn.show()
        self._set_status("Đang chuẩn bị…")
        self._refresh()
        logger.info("Bắt đầu tạo phụ đề: model=%s, language=%s", model_name, language)
        thread.start()
        return True

    def cancel_transcription(self) -> None:
        if self._worker is None:
            return
        self._worker.cancel()
        self._cancel_btn.setEnabled(False)
        self._cancel_btn.setText("Đang hủy…")
        self._set_status("Đang hủy… (nếu đang nạp mô hình, cần chờ nạp xong mới dừng được)")

    def _on_progress(self, fraction: float | None, message: str) -> None:
        if fraction is None:
            self._progress.setRange(0, 0)  # chế độ chờ (quyết định 9)
        else:
            self._progress.setRange(0, 1000)
            self._progress.setValue(int(fraction * 1000))
        if self._worker is None or not self._worker.cancel_requested:
            self._set_status(message)

    def _on_succeeded(self, result: TranscriptionResult) -> None:
        self._editor.clear()  # cue đã bị thay toàn bộ → lịch sử hoàn tác cũ không còn áp dụng được
        self._load_cues()
        n = len(result.cues)
        review = sum(c.needs_review for c in result.cues)
        media = self._ctx.repo.get_media() if self._ctx else None
        elapsed_s = (result.run.elapsed_ms or 0) / 1000
        rtf = f" · RTF {format_decimal(elapsed_s / (media.duration_ms / 1000), 2)}" if media else ""
        lang = f" · ngôn ngữ: {result.run.language}" if result.run.language else ""
        self._set_status(f"Đã tạo {n} phụ đề trong {format_decimal(elapsed_s)} s{rtf}{lang} · {review} đoạn cần xem lại")
        if n == 0:
            self._show_info("Không nhận dạng được lời nói nào. Video có thể không có tiếng nói.")

    def _on_failed(self, message: str, detail: str) -> None:
        self._set_status("Tạo phụ đề thất bại. Phụ đề cũ (nếu có) được giữ nguyên.")
        if not self._close_after_worker:
            self._show_error(message, detail)

    def _on_cancelled(self) -> None:
        self._set_status("Đã hủy. Phụ đề cũ (nếu có) được giữ nguyên.")

    def _on_thread_finished(self) -> None:
        if self._worker is not None:
            self._worker.deleteLater()
        if self._thread is not None:
            self._thread.deleteLater()
        self._thread, self._worker = None, None
        self._progress.hide()
        self._cancel_btn.hide()
        self._refresh()
        if self._close_after_worker:
            self.close()

    # ================================================================ xuất

    def export_dialog(self, fmt: str) -> None:
        if self._ctx is None:
            return
        default = self._services.export.default_path(self._ctx, fmt)
        path, _ = QFileDialog.getSaveFileName(self, f"Xuất {fmt.upper()}", str(default),
                                              f"Phụ đề {fmt.upper()} (*.{fmt})")  # fmt: skip
        if not path:
            return
        out = self.export(fmt, Path(path))
        if out is not None:
            box = QMessageBox(QMessageBox.Icon.Information, APP_NAME, f"Đã xuất phụ đề:\n{out}",
                              QMessageBox.StandardButton.Ok, self)  # fmt: skip
            open_btn = box.addButton("Mở thư mục", QMessageBox.ButtonRole.ActionRole)
            box.exec()
            if box.clickedButton() is open_btn:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(out.parent)))

    def export(self, fmt: str, dst: Path | None = None) -> Path | None:
        if self._ctx is None or self.is_running:
            return None
        ctx = self._ctx
        result: list[Path] = []
        if not self._guard(lambda: result.append(self._services.export.export(ctx, fmt, dst))):
            return None
        self._set_status(f"Đã xuất: {result[0]}")
        return result[0]

    # ================================================================ cài đặt

    def choose_models_dir_dialog(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục chứa mô hình", str(self.models_dir))
        if folder:
            self.set_models_dir(Path(folder))

    def set_models_dir(self, folder: Path) -> None:
        if self.is_running:
            return
        self._settings.setValue("models_dir", str(folder))
        self._services = self._factory(folder)  # engine mới dùng thư mục mới
        self._set_status(f"Thư mục mô hình: {folder}")

    # ================================================================ đóng cửa sổ

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (tên của Qt)
        if self.is_running:
            if self._close_after_worker or self._confirm("Đang tạo phụ đề. Hủy tác vụ và thoát?"):
                self._close_after_worker = True
                self.cancel_transcription()
                self._set_status("Đang hủy để thoát…")
            event.ignore()  # chờ worker dừng rồi tự đóng (_on_thread_finished)
            return
        self._video_panel.set_source(None)
        self._settings.setValue("layout/hsplit", self._hsplit.saveState())
        self._settings.setValue("layout/vsplit", self._vsplit.saveState())
        if self._ctx is not None:
            self._ctx.close()
            self._ctx = None
        self._settings.sync()
        event.accept()
