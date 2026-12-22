"""Cửa sổ chính: dự án, tạo phụ đề chạy nền, trình phát + phụ đề chồng video (Vòng 2), bảng phụ đề, xuất SRT/VTT.

v1.1 (A1): chủ đề sáng/tối, thanh công cụ có biểu tượng, màn hình khởi động "Dự án gần đây"."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QByteArray, QEventLoop, QModelIndex, QSettings, QStandardPaths, Qt, QThread, QTimer, QUrl
from PySide6.QtGui import QAction, QActionGroup, QCloseEvent, QDesktopServices, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QProgressDialog,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QTableView,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from app.domain.errors import AppError
from app.domain.models import Cue, SegmentationRules, Severity, SubtitleStyle, ValidationIssue
from app.domain.search import TextMatch, find_matches, next_match_index, replace_at
from app.services.container import Services
from app.services.import_service import IMPORT_FILTER
from app.services.media_service import MediaStatus
from app.services.project_service import DB_NAME, ProjectContext
from app.services.transcription_service import TranscriptionResult, default_model_for
from app.services.validation import CODE_LABELS, issues_by_cue, next_issue_row, summarize
from app.services.waveform_service import WaveformService
from app.ui.dialogs.new_project_dialog import VIDEO_FILTER, NewProjectDialog
from app.ui.dialogs.retranscribe_dialog import RetranscribeDialog
from app.ui.dialogs.settings_dialog import MODEL_LANGUAGES, SettingsDialog, SettingsValues
from app.ui.dialogs.vocabulary_dialog import VocabularyDialog
from app.ui.dialogs.transcribe_dialog import TranscribeDialog
from app.ui.formatting import MODEL_CHOICES, format_decimal, media_summary
from app.ui.models.cue_table_model import COL_TEXT, COLUMN_SAMPLES, CueTableModel
from app.ui.editing_controller import EditController
from app.ui.playback_controller import PlaybackController
from app.ui.recent_projects import RecentProjects
from app.ui.theme import (
    THEME_KEY,
    THEME_LABELS,
    ThemeMode,
    apply_theme,
    current_theme,
    icon,
    parse_mode,
    resolve,
    set_role,
    system_prefers_dark,
)
from app.ui.widgets.cue_editor import CueEditorPanel
from app.ui.widgets.find_bar import FindReplaceBar
from app.ui.widgets.validation_panel import ValidationPanel
from app.ui.widgets.video_panel import VideoPanel
from app.ui.widgets.welcome_panel import WelcomePanel
from app.ui.workers import DownloadWorker, TranscriptionWorker, VideoExportWorker, WaveformWorker

logger = logging.getLogger(__name__)


VAD_KEY = "asr/vad_filter"


def _as_bool(value: object, default: bool) -> bool:
    """QSettings .ini trả chuỗi "true"/"false"; registry trả bool."""
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip().lower() not in ("false", "0", "no", "")
    return bool(value)


def _model_key(language: str | None) -> str:
    """Khóa QSettings nhớ mô hình theo ngôn ngữ (mỗi ngôn ngữ một mặc định riêng)."""
    return f"last_model/{language or 'auto'}"

APP_NAME = "SubStudio"
VALIDATE_DEBOUNCE_MS = 200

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
        self._worker: TranscriptionWorker | VideoExportWorker | None = None  # một tác vụ nền tại một thời điểm
        self._close_after_worker = False
        self._wave_thread: QThread | None = None
        self._wave_worker: WaveformWorker | None = None

        self._model = CueTableModel()
        self._video_panel = VideoPanel()
        self._playback = PlaybackController(self._video_panel, self)
        self._syncing_selection = False
        self._editor = EditController(lambda: self._services.editing, lambda: self._ctx,
                                     lambda message, detail: self._show_error(message, detail), self)
        self._editor.cuesChanged.connect(self._on_cues_changed)
        self._cue_editor = CueEditorPanel()
        self._focus_override: int | None = None
        self._download_dialog: QProgressDialog | None = None
        self._media_offline = False  # "Mở không có video" (Vòng 3, C1): chỉ xem/sửa chữ, tắt trình phát + nhận dạng
        self._issues: list[ValidationIssue] = []
        self._validation_panel = ValidationPanel()
        self._find_bar = FindReplaceBar()
        self._matches: list[TextMatch] = []
        self._match_index: int | None = None
        # Kiểm tra lại tự động sau mỗi thay đổi, gom các thay đổi liên tiếp (debounce) — Vòng 3, B2.
        self._validate_timer = QTimer(self)
        self._validate_timer.setSingleShot(True)
        self._validate_timer.setInterval(VALIDATE_DEBOUNCE_MS)
        self._validate_timer.timeout.connect(self.revalidate_now)
        self._welcome = WelcomePanel()
        self._build_ui()
        self._build_menu()
        self._build_toolbar()
        self.resize(1280, 800)
        hints = QGuiApplication.styleHints()
        if hints is not None:
            hints.colorSchemeChanged.connect(self._on_system_scheme_changed)
        self.apply_theme_mode(self.theme_mode, save=False)
        self._refresh()
        self._fill_welcome()

    # ================================================================ dựng giao diện

    def _build_ui(self) -> None:
        self._project_label = QLabel()
        self._project_label.setProperty("role", "title")
        self._media_label = QLabel()
        self._media_label.setProperty("role", "muted")
        self._media_label.setWordWrap(True)  # cảnh báo dài không được đẩy cửa sổ rộng ra
        self._media_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self._import_btn = QPushButton("Nhập video…")
        self._import_btn.clicked.connect(self.import_video_dialog)

        info = QVBoxLayout()
        info.setSpacing(0)
        info.addWidget(self._project_label)
        info.addWidget(self._media_label)
        top = QHBoxLayout()
        top.setContentsMargins(4, 0, 4, 0)
        top.addLayout(info, 1)
        top.addWidget(self._import_btn)

        self._table = QTableView()
        self._table.setModel(self._model)
        self._table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self._table.setWordWrap(False)
        vheader = self._table.verticalHeader()
        vheader.setVisible(False)
        vheader.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self._table.setAlternatingRowColors(True)
        self._table.setShowGrid(False)
        self._fit_columns()

        self._summary_label = QLabel()
        self._summary_label.setProperty("role", "muted")

        # Bố cục (docs/KE_HOACH_PHAN_C.md mục 1): video trái | bảng phải; khung sửa dòng thêm ở C4 (splitter dọc).
        table_box = QWidget()
        table_layout = QVBoxLayout(table_box)
        table_layout.setContentsMargins(0, 0, 0, 0)
        table_layout.setSpacing(4)
        table_layout.addWidget(self._find_bar)
        table_layout.addWidget(self._table, 1)
        table_layout.addWidget(self._summary_label)
        self._hsplit = QSplitter(Qt.Orientation.Horizontal)
        self._hsplit.addWidget(self._video_panel)
        self._hsplit.addWidget(table_box)
        self._hsplit.setStretchFactor(0, 6)
        self._hsplit.setStretchFactor(1, 5)
        self._vsplit = QSplitter(Qt.Orientation.Vertical)
        self._vsplit.addWidget(self._hsplit)
        self._vsplit.addWidget(self._cue_editor)
        self._vsplit.setStretchFactor(0, 5)
        self._vsplit.setStretchFactor(1, 1)
        self._vsplit.setSizes([590, 160])
        self._hsplit.setSizes([660, 620])
        for splitter, key in ((self._hsplit, "hsplit"), (self._vsplit, "vsplit")):
            state = self._settings.value(f"layout/{key}")
            defaults = splitter.sizes()
            if isinstance(state, QByteArray) and splitter.restoreState(state) and 0 in splitter.sizes():
                splitter.setSizes(defaults)  # bố cục cũ (vd. trước khi có khung sửa dòng) làm mất một khung → mặc định

        editor_page = QWidget()
        layout = QVBoxLayout(editor_page)
        layout.setContentsMargins(10, 8, 10, 6)
        layout.setSpacing(8)
        layout.addLayout(top)
        layout.addWidget(self._vsplit, 1)
        # Trang 0: màn hình khởi động (chưa mở dự án) · trang 1: màn hình biên tập (5 vùng của Hình 4.14).
        self._pages = QStackedWidget()
        self._pages.addWidget(self._welcome)
        self._pages.addWidget(editor_page)
        self.setCentralWidget(self._pages)
        self._welcome.newRequested.connect(self.new_project_dialog)
        self._welcome.openRequested.connect(self.open_project_dialog)
        self._welcome.projectActivated.connect(lambda folder: self.open_project(Path(folder)))

        wv = self._video_panel.waveform
        wv.cueClicked.connect(self._on_waveform_cue_clicked)
        wv.timingEdited.connect(self.set_timing_from_waveform)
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

        # Bảng "Kiểm tra phụ đề" (dock, Vòng 3 B2).
        self._validation_dock = QDockWidget("Kiểm tra phụ đề", self)
        self._validation_dock.setObjectName("validation_dock")
        self._validation_dock.setWidget(self._validation_panel)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self._validation_dock)
        self._validation_dock.hide()
        self._validation_dock.visibilityChanged.connect(self._fit_dock)
        self._dock_sized = False
        vp = self._validation_panel
        vp.issueActivated.connect(self.go_to_cue)
        vp.extendSelectedRequested.connect(self.extend_selected)
        vp.extendAllRequested.connect(self.extend_all)
        vp.fixOverlapsRequested.connect(self.fix_overlaps)

        # Thanh trạng thái: thông điệp + tiến trình + nút Hủy.
        self._status_label = QLabel()
        self._progress = QProgressBar()
        self._progress.setFixedWidth(180)
        self._progress.setTextVisible(True)
        self._cancel_btn = QPushButton("Hủy")
        self._cancel_btn.clicked.connect(self.cancel_transcription)
        bar = self.statusBar()
        bar.addWidget(self._status_label, 1)
        bar.addPermanentWidget(self._progress)
        bar.addPermanentWidget(self._cancel_btn)
        self._progress.hide()
        self._cancel_btn.hide()

    def _fit_columns(self) -> None:
        """Chiều cao dòng + độ rộng cột theo font HIỆN TẠI (gọi lại sau khi đổi chủ đề vì QSS đổi cỡ chữ)."""
        self._table.ensurePolished()
        # Cue tối đa 2 dòng (max_lines): chiều cao cố định đủ 2 dòng chữ, không tính lại theo nội dung.
        self._table.verticalHeader().setDefaultSectionSize(self._table.fontMetrics().lineSpacing() * 2 + 16)
        header = self._table.horizontalHeader()
        header.ensurePolished()
        # Độ rộng cột tính từ fontMetrics của chuỗi mẫu rộng nhất → "00:00:01,000" không bị cắt "…".
        metrics, header_metrics = self._table.fontMetrics(), header.fontMetrics()
        for col, sample in COLUMN_SAMPLES.items():
            title = str(self._model.headerData(col, Qt.Orientation.Horizontal))
            width = max(metrics.horizontalAdvance(sample), header_metrics.horizontalAdvance(title)) + 28
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            header.resizeSection(col, width)
        header.setSectionResizeMode(COL_TEXT, QHeaderView.ResizeMode.Stretch)

    def _fit_dock(self, visible: bool) -> None:
        """Lần đầu hiện bảng kiểm tra: cao vừa ~5 dòng lỗi để bảng phụ đề và video vẫn đủ chỗ."""
        if visible and not self._dock_sized:
            self._dock_sized = True
            self.resizeDocks([self._validation_dock], [max(200, self.height() // 4)], Qt.Orientation.Vertical)

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("&Tệp")
        self._act_new = self._action(file_menu, "Dự án &mới…", self.new_project_dialog, QKeySequence.StandardKey.New)
        self._act_open = self._action(file_menu, "&Mở dự án…", self.open_project_dialog, QKeySequence.StandardKey.Open)
        self._act_new.setShortcut("Ctrl+N")
        self._act_open.setShortcut("Ctrl+O")
        self._recent_menu = file_menu.addMenu("Mở &gần đây")
        self._recent_menu.aboutToShow.connect(self._fill_recent_menu)
        file_menu.addSeparator()
        self._act_import_subs = self._action(file_menu, "&Nhập phụ đề (SRT/VTT)…", self.import_subtitles_dialog, "Ctrl+I")
        self._act_export_srt = self._action(file_menu, "Xuất &SRT…", lambda: self.export_dialog("srt"), "Ctrl+E")
        self._act_export_vtt = self._action(file_menu, "Xuất &VTT…", lambda: self.export_dialog("vtt"), "Ctrl+Shift+E")
        self._act_export_ass = self._action(file_menu, "Xuất &ASS…", lambda: self.export_dialog("ass"))
        self._act_export_video = self._action(file_menu, "Xuất video có &phụ đề (MP4)…", self.export_video_dialog,
                                              "Ctrl+Alt+E")  # fmt: skip
        file_menu.addSeparator()
        self._action(file_menu, "&Thoát", self.close, QKeySequence.StandardKey.Quit)

        edit_menu = self.menuBar().addMenu("&Chỉnh sửa")
        self._act_undo = self._action(edit_menu, "&Hoàn tác", self.undo, QKeySequence.StandardKey.Undo)
        self._act_redo = self._action(edit_menu, "&Làm lại", self.redo, "Ctrl+Y")
        self._act_redo.setShortcuts([QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")])
        edit_menu.addSeparator()
        self._act_shift = self._action(edit_menu, "&Dịch thời gian…", self.shift_timing_dialog)
        edit_menu.addSeparator()
        self._act_find = self._action(edit_menu, "&Tìm…", lambda: self.open_find(False), QKeySequence.StandardKey.Find)
        self._act_replace = self._action(edit_menu, "Tìm và &thay thế…", lambda: self.open_find(True), "Ctrl+H")
        self._act_find.setShortcut("Ctrl+F")
        fb = self._find_bar
        fb.searchChanged.connect(self._on_search_changed)
        fb.nextRequested.connect(lambda: self.find_next(True))
        fb.previousRequested.connect(lambda: self.find_next(False))
        fb.replaceRequested.connect(self.replace_current)
        fb.replaceAllRequested.connect(self.replace_all)
        stack = self._editor.stack
        # Nối vào phương thức (không dùng lambda) để Qt tự ngắt khi cửa sổ bị hủy.
        stack.undoTextChanged.connect(self._on_undo_text)
        stack.redoTextChanged.connect(self._on_redo_text)
        stack.canUndoChanged.connect(self._on_stack_state)
        stack.canRedoChanged.connect(self._on_stack_state)

        check_menu = self.menuBar().addMenu("&Kiểm tra")
        self._act_show_issues = self._validation_dock.toggleViewAction()
        self._act_show_issues.setText("&Bảng kiểm tra phụ đề")
        self._act_show_issues.setShortcut("F7")
        check_menu.addAction(self._act_show_issues)
        self._act_next_issue = self._action(check_menu, "Lỗi &kế tiếp", lambda: self.go_to_issue(True), "F8")
        self._act_prev_issue = self._action(check_menu, "Lỗi &trước", lambda: self.go_to_issue(False), "Shift+F8")
        check_menu.addSeparator()
        self._act_extend_selected = self._action(check_menu, "&Nới thời gian (dòng chọn)", self.extend_selected)
        self._act_extend_all = self._action(check_menu, "Nới thời gian (&mọi dòng đọc nhanh)", self.extend_all)
        self._act_fix_overlaps = self._action(check_menu, "&Sửa chồng lấn", self.fix_overlaps)

        project_menu = self.menuBar().addMenu("&Dự án")
        self._act_transcribe = self._action(project_menu, "Tạo &phụ đề…", self.start_transcription_dialog, "Ctrl+R")
        project_menu.addSeparator()
        self._act_vocabulary = self._action(project_menu, "&Từ điển dự án…", self.vocabulary_dialog)
        self._act_relink = self._action(project_menu, "&Liên kết lại video…", self.relink_video_dialog)

        settings_menu = self.menuBar().addMenu("&Cài đặt")
        self._act_settings = self._action(settings_menu, "&Cài đặt…", self.settings_dialog, "Ctrl+,")
        settings_menu.addSeparator()
        self._act_models_dir = self._action(settings_menu, "Thư mục mô hình…", self.choose_models_dir_dialog)
        theme_menu = settings_menu.addMenu("&Chủ đề")
        self._theme_group = QActionGroup(self)
        self._theme_actions: dict[ThemeMode, QAction] = {}
        for mode in ThemeMode:
            act = theme_menu.addAction(THEME_LABELS[mode])
            act.setCheckable(True)
            act.triggered.connect(lambda checked=False, m=mode: self.apply_theme_mode(m))
            self._theme_group.addAction(act)
            self._theme_actions[mode] = act

    # Biểu tượng Lucide cho từng lệnh trên thanh công cụ (tô lại màu khi đổi chủ đề).
    _TOOL_ICONS = {"new": "file-plus", "open": "folder-open", "transcribe": "captions", "undo": "undo-2",
                   "redo": "redo-2", "check": "list-checks", "export": "download"}  # fmt: skip

    def _build_toolbar(self) -> None:
        bar = QToolBar("Thanh công cụ", self)
        bar.setObjectName("main_toolbar")
        bar.setMovable(False)
        bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, bar)
        self._toolbar = bar
        export_menu = QMenu(self)
        export_menu.addAction(self._act_export_srt)
        export_menu.addAction(self._act_export_vtt)
        export_menu.addAction(self._act_export_ass)
        export_menu.addSeparator()
        export_menu.addAction(self._act_export_video)
        self._export_btn = QToolButton(self)
        self._export_btn.setText("Xuất")
        self._export_btn.setMenu(export_menu)
        self._export_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self._export_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self._export_btn.setToolTip("Xuất phụ đề: SRT (Ctrl+E) · VTT (Ctrl+Shift+E) · ASS · video có phụ đề (Ctrl+Alt+E)")
        # Nút "Kiểm tra" riêng (nhãn ngắn), đồng bộ hai chiều với việc ẩn/hiện bảng kiểm tra.
        self._act_check = QAction("Kiểm tra", self)
        self._act_check.setCheckable(True)
        self._act_check.setShortcut(self._act_show_issues.shortcut())
        self._act_check.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)  # F7 đã thuộc mục menu
        self._act_check.toggled.connect(self._validation_dock.setVisible)
        self._validation_dock.visibilityChanged.connect(self._sync_check_action)
        self._tool_actions = {"new": self._act_new, "open": self._act_open, "transcribe": self._act_transcribe,
                              "undo": self._act_undo, "redo": self._act_redo, "check": self._act_check}  # fmt: skip
        labels = {"new": "Dự án mới", "open": "Mở", "transcribe": "Tạo phụ đề", "undo": "Hoàn tác",
                  "redo": "Làm lại", "check": "Kiểm tra"}  # fmt: skip
        for key in ("new", "open", None, "transcribe", None, "undo", "redo", None, "check"):
            if key is None:
                bar.addSeparator()
                continue
            act = self._tool_actions[key]
            bar.addAction(act)
            button = bar.widgetForAction(act)
            if isinstance(button, QToolButton):
                button.setText(labels[key])  # nhãn ngắn trên thanh; menu giữ nhãn đầy đủ
            self._set_tooltip(act, labels[key])
        bar.addWidget(self._export_btn)
        # Giữ tên cũ cho test/mã khác: nút "Tạo phụ đề…" giờ nằm trên thanh công cụ.
        transcribe = bar.widgetForAction(self._act_transcribe)
        assert isinstance(transcribe, QToolButton)
        self._transcribe_btn = transcribe

    def _sync_check_action(self, _visible: bool) -> None:
        self._act_check.blockSignals(True)
        self._act_check.setChecked(not self._validation_dock.isHidden())
        self._act_check.blockSignals(False)

    @staticmethod
    def _set_tooltip(act: QAction, label: str) -> None:
        keys = act.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
        act.setToolTip(f"{label} ({keys})" if keys else label)

    # ================================================================ chủ đề (v1.1, A1)

    @property
    def theme_mode(self) -> ThemeMode:
        return parse_mode(self._settings.value(THEME_KEY, ThemeMode.SYSTEM.value))

    def apply_theme_mode(self, mode: ThemeMode, save: bool = True) -> None:
        if save:
            self._settings.setValue(THEME_KEY, mode.value)
        theme = resolve(mode, system_prefers_dark())
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, theme)
        self._theme_actions[mode].setChecked(True)
        self._model.set_theme(theme)
        self._refresh_icons()
        self._fit_columns()

    def _on_system_scheme_changed(self, _scheme: object) -> None:
        if self.theme_mode is ThemeMode.SYSTEM:
            self.apply_theme_mode(ThemeMode.SYSTEM, save=False)

    def _refresh_icons(self) -> None:
        color = current_theme().text
        for key, act in self._tool_actions.items():
            act.setIcon(icon(self._TOOL_ICONS[key], color))
        self._export_btn.setIcon(icon(self._TOOL_ICONS["export"], color))
        accent = current_theme().accent
        self._welcome.set_icons(icon("file-plus", accent, 28), icon("folder-open", accent, 28))
        self._video_panel.set_icons(lambda name: icon(name, color))

    def _action(self, menu: QMenu, text: str, slot: Callable[[], object],
                shortcut: QKeySequence | QKeySequence.StandardKey | str | None = None) -> QAction:  # fmt: skip
        act = QAction(text, self)
        if shortcut is not None:
            act.setShortcut(shortcut)
        act.triggered.connect(lambda checked=False: slot())
        menu.addAction(act)
        return act

    def _fill_welcome(self) -> None:
        """Thẻ "Dự án gần đây" trên màn hình khởi động (đọc tóm tắt chỉ-đọc qua ProjectService)."""
        projects = self._services.projects
        self._welcome.set_recent([(f, projects.summarize(Path(f))) for f in self._recent.items()])

    @property
    def welcome(self) -> WelcomePanel:
        return self._welcome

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
            set_role(self._media_label, "muted")
        elif media is None:
            self._media_label.setText("Chưa có video. Bấm “Nhập video…”.")
            set_role(self._media_label, "muted")

        self._act_new.setEnabled(not running)
        self._act_open.setEnabled(not running)
        self._act_models_dir.setEnabled(not running)
        self._act_settings.setEnabled(not running)
        self._pages.setCurrentIndex(0 if ctx is None else 1)
        self._act_vocabulary.setEnabled(ctx is not None and not running)
        self._act_relink.setEnabled(ctx is not None and media is not None and self._media_offline and not running)
        self._act_undo.setEnabled(self._editor.stack.canUndo() and not running)
        self._act_redo.setEnabled(self._editor.stack.canRedo() and not running)
        self._act_shift.setEnabled(has_cues and not running)
        self._act_import_subs.setEnabled(ctx is not None and not running)
        self._act_find.setEnabled(has_cues)
        self._act_replace.setEnabled(has_cues and not running)
        for act in (self._act_next_issue, self._act_prev_issue, self._act_extend_selected, self._act_extend_all,
                    self._act_fix_overlaps):  # fmt: skip
            act.setEnabled(has_cues and not running)
        self._validation_panel.setEnabled(not running)
        self._cue_editor.set_enabled_for_run(running)
        self._cue_editor.insert_btn.setEnabled(media is not None and not self._media_offline and not running)
        self._cue_editor.set_rules(ctx.project.rules if ctx else SegmentationRules())
        # B2: dự án mới luôn có video → nút "Nhập video…" chỉ hiện với dự án cũ (Vòng 1) chưa có video.
        legacy_without_media = ctx is not None and media is None
        self._import_btn.setVisible(legacy_without_media)
        self._import_btn.setEnabled(legacy_without_media and not running)
        self._act_transcribe.setEnabled(ctx is not None and media is not None and not self._media_offline and not running)
        self._export_btn.setEnabled(has_cues and not running)
        self._act_export_srt.setEnabled(has_cues and not running)
        self._act_export_vtt.setEnabled(has_cues and not running)
        self._act_export_ass.setEnabled(has_cues and not running)
        self._act_export_video.setEnabled(has_cues and media is not None and not self._media_offline and not running)

        n = self._model.rowCount()
        if n:
            s = summarize(self._issues)
            self._summary_label.setText(f"{n} phụ đề · {s.critical} lỗi nghiêm trọng · {s.warning} cảnh báo (F7: bảng kiểm tra)")
        else:
            self._summary_label.setText("")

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
            offline = " Đang mở không có video: chỉ xem/sửa chữ (Dự án → Liên kết lại video…)." if self._media_offline else ""
            self._media_label.setText(f"{media_summary(media)}\n⚠ {exc.user_message}{offline}")
            set_role(self._media_label, "danger")
            self._video_panel.set_source(None)
            return
        self._media_label.setText(media_summary(media))
        set_role(self._media_label, "muted")
        self._video_panel.set_source(media.path)

    def _load_cues(self) -> None:
        self._model.set_cues(self._ctx.repo.list_cues() if self._ctx else [],
                             self._ctx.project.rules.max_cps if self._ctx else None)
        self._playback.set_cues(self._model.cues())  # cùng thứ tự (start_ms, id) → chỉ số dòng trùng nhau
        self._video_panel.waveform.set_cues(self._model.cues())
        self._validate_timer.start()  # kiểm tra lại sau khi các thay đổi liên tiếp lắng xuống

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
        if not self._find_bar.isHidden():
            self._update_matches()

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
        self._video_panel.waveform.set_selected(cue.id if cue is not None else None)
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
        if cue is None or self._media_offline:
            return False
        pos = self._video_panel.position_ms
        if pos >= cue.end_ms:
            self._show_error("Vị trí phát đang ở sau thời điểm kết thúc của dòng này.", f"pos={pos}")
            return False
        return self.set_timing(pos, cue.end_ms)

    def set_end_from_playhead(self) -> bool:
        cue = self._cue_editor.cue
        if cue is None or self._media_offline:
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
        if not self._editable() or self._media_offline:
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

    # ================================================================ tìm và thay thế (v1.1, A3 — FR-18)

    @property
    def find_bar(self) -> FindReplaceBar:
        return self._find_bar

    @property
    def matches(self) -> list[TextMatch]:
        return list(self._matches)

    def open_find(self, replace: bool) -> None:
        if self._ctx is None or self._model.rowCount() == 0:
            return
        selected = self._cue_editor.text.textCursor().selectedText() if self._cue_editor.text.hasFocus() else ""
        self._find_bar.open(replace and not self.is_running, selected if "\u2029" not in selected else "")
        self._update_matches()

    def _on_search_changed(self) -> None:
        self._match_index = None
        self._update_matches()

    def _update_matches(self) -> None:
        fb = self._find_bar
        self._matches = find_matches(self._model.cues(), fb.query, fb.options)
        if self._match_index is not None and self._match_index >= len(self._matches):
            self._match_index = len(self._matches) - 1 if self._matches else None
        fb.set_count(self._match_index, len(self._matches))
        fb.set_replace_enabled(not self.is_running)

    def find_next(self, forward: bool = True) -> TextMatch | None:
        self._commit_pending_text()
        self._update_matches()
        index = next_match_index(len(self._matches), self._match_index, forward)
        if index is None:
            return None
        self._show_match(index)
        return self._matches[index]

    def _show_match(self, index: int) -> None:
        self._match_index = index
        match = self._matches[index]
        self.go_to_cue(match.cue_id)
        self._bind_editor()
        self._cue_editor.highlight(match.start, match.end)
        self._find_bar.set_count(index, len(self._matches))

    def replace_current(self) -> bool:
        """Thay chỗ đang chọn (chưa chọn → tới chỗ đầu tiên trước), rồi tới chỗ kế tiếp."""
        if not self._editable() or not self._find_bar.query:
            return False
        self._commit_pending_text()
        self._update_matches()
        if self._match_index is None:
            self.find_next(True)  # lần bấm đầu: chỉ chọn chỗ đầu tiên để người dùng xem trước khi thay
            return False
        index = self._match_index
        match = self._matches[index]
        row = self._model.row_of_id(match.cue_id)
        if row is None:
            return False
        cue = self._model.cue_at(row)
        if not self._editor.edit_text(cue, replace_at(cue.text, match.start, match.end, self._find_bar.replacement),
                                      "Thay thế"):  # fmt: skip
            return False
        self._update_matches()  # chỗ vừa thay biến mất khỏi danh sách → cùng chỉ số là chỗ kế tiếp
        if self._matches:
            self._show_match(min(index, len(self._matches) - 1))
        return True

    def replace_all(self) -> int:
        if not self._editable() or not self._find_bar.query:
            return 0
        self._commit_pending_text()
        fb = self._find_bar
        n = self._editor.replace_all(self._model.cues(), fb.query, fb.replacement, fb.options)
        self._match_index = None
        self._update_matches()
        message = f"Đã thay {n} chỗ." if n else "Không có chỗ nào để thay."
        fb.count_label.setText(message)
        self._set_status(message + (" Ctrl+Z để hoàn tác cả lần thay." if n else ""))
        return n

    # ================================================================ dải dạng sóng (v1.1, B1)

    def _on_waveform_cue_clicked(self, cue_id: int | None) -> None:
        row = self._model.row_of_id(cue_id)
        if row is not None and self._table.currentIndex().row() != row:
            self._table.selectRow(row)  # → lưu chữ đang sửa, đổi khung sửa (tua do dải sóng tự yêu cầu)

    def set_timing_from_waveform(self, cue_id: int | None, start_ms: int, end_ms: int) -> bool:
        """Kéo mép khối trên dải sóng → cùng lệnh hoàn tác được như ``[`` ``]`` / sửa ô giờ."""
        row = self._model.row_of_id(cue_id)
        if not self._editable() or row is None:
            return False
        self._commit_pending_text(focus_id=cue_id)
        cue = self._model.cue_at(self._model.row_of_id(cue_id) or row)
        return self._editor.set_timing(cue, start_ms, end_ms)

    def load_waveform(self) -> bool:
        """Tính dạng sóng ở luồng nền (tách âm thanh trước nếu chưa có cache). Không khóa sửa phụ đề."""
        self.stop_waveform()
        wv = self._video_panel.waveform
        media = self._ctx.repo.get_media() if self._ctx else None
        if self._ctx is None or media is None or self._media_offline:
            wv.set_waveform(None, "Chưa có dạng sóng (không có video).")
            return False
        wv.set_duration(media.duration_ms)
        wv.set_waveform(None, "Đang vẽ dạng sóng…")
        thread = QThread(self)
        worker = WaveformWorker(WaveformService(self._services.media), self._ctx)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.loaded.connect(self._on_waveform_loaded)
        worker.failed.connect(self._on_waveform_failed)
        worker.done.connect(thread.quit)
        thread.finished.connect(self._on_wave_thread_finished)
        self._wave_thread, self._wave_worker = thread, worker
        thread.start()
        return True

    def stop_waveform(self) -> None:
        thread, worker = self._wave_thread, self._wave_worker
        self._wave_thread, self._wave_worker = None, None
        if worker is not None:
            worker.cancel()
        if thread is not None:
            thread.quit()
            thread.wait()
            if worker is not None:
                worker.deleteLater()
            thread.deleteLater()

    def _on_wave_thread_finished(self) -> None:
        thread = self.sender()
        if thread is not self._wave_thread or self._wave_thread is None:
            return  # đã được stop_waveform() dọn
        worker = self._wave_worker
        self._wave_thread, self._wave_worker = None, None
        if worker is not None:
            worker.deleteLater()
        thread.deleteLater()

    def _on_waveform_loaded(self, wave: object) -> None:
        self._video_panel.waveform.set_waveform(wave)  # type: ignore[arg-type]

    def _on_waveform_failed(self, message: str, detail: str) -> None:
        logger.warning("Dạng sóng: %s | %s", message, detail)
        self._video_panel.waveform.set_waveform(None, message)

    def _set_status(self, text: str) -> None:
        self._status_label.setText(text)

    # ================================================================ kiểm tra phụ đề (Vòng 3, B)

    @property
    def validation_panel(self) -> ValidationPanel:
        return self._validation_panel

    @property
    def issues(self) -> list[ValidationIssue]:
        return list(self._issues)

    def _media_end_ms(self) -> int | None:
        media = self._ctx.repo.get_media() if self._ctx else None
        return media.duration_ms if media and media.duration_ms else None

    def _check(self) -> list[ValidationIssue]:
        if self._ctx is None:
            return []
        return self._services.validation.check(self._model.cues(), self._ctx.project.rules, self._media_end_ms())

    def revalidate_now(self) -> list[ValidationIssue]:
        self._validate_timer.stop()
        self._issues = self._check()
        self._model.set_issues(issues_by_cue(self._issues))
        self._validation_panel.set_issues(self._issues, self._model.row_of_id)
        self._refresh()
        return self.issues

    def go_to_cue(self, cue_id: int | None) -> None:
        row = self._model.row_of_id(cue_id)
        if row is None:
            return
        if self._table.currentIndex().row() == row:
            self._playback.seek_to_row(row)  # đã chọn sẵn → chỉ tua
        else:
            self._table.selectRow(row)  # → _on_table_row_changed: lưu chữ đang sửa, tua tới dòng
        self._table.scrollTo(self._model.index(row, 0), QTableView.ScrollHint.EnsureVisible)

    def go_to_issue(self, forward: bool = True) -> bool:
        """F8 / Shift+F8."""
        if self._validate_timer.isActive():
            self.revalidate_now()
        rows = [r for r in (self._model.row_of_id(i.cue_id) for i in self._issues) if r is not None]
        row = next_issue_row(rows, self._table.currentIndex().row(), forward)
        if row is None:
            self._set_status("✔ Không có lỗi nào.")
            return False
        self.go_to_cue(self._model.cue_at(row).id)
        return True

    def _selected_or_current_ids(self) -> set[int]:
        cues = self.selected_cues() or ([self.current_cue()] if self.current_cue() else [])
        return {c.id for c in cues if c is not None and c.id is not None}

    def extend_selected(self) -> bool:
        ids = self._selected_or_current_ids()
        return self._extend(ids) if ids else False

    def extend_all(self) -> bool:
        return self._extend(None)

    def _extend(self, target_ids: set[int] | None) -> bool:
        if not self._editable():
            return False
        self._commit_pending_text()
        ok = self._editor.extend_for_cps(self._model.cues(), self._ctx.project.rules, target_ids, self._media_end_ms())
        if not ok:
            self._set_status("Không dòng nào nới thêm được (đã đủ chậm hoặc không còn khoảng trống phía sau).")
        return ok

    def fix_overlaps(self) -> bool:
        if not self._editable():
            return False
        self._commit_pending_text()
        ok = self._editor.fix_overlaps(self._model.cues(), self._ctx.project.rules)
        if not ok:
            self._set_status("Không có chỗ chồng lấn nào sửa tự động được.")
        return ok

    def check_before_export(self) -> bool:
        """Lỗi critical → chặn, mở bảng lỗi; chỉ có cảnh báo → hỏi "Vẫn xuất?" kèm số lượng theo mã."""
        self._commit_pending_text()
        issues = self.revalidate_now()
        s = summarize(issues)
        details = "\n".join(f"• {CODE_LABELS.get(code, code)}: {n}" for code, n in s.by_code.items())
        if s.critical:
            self._validation_dock.show()
            first = next(i for i in issues if i.severity is Severity.CRITICAL)
            self.go_to_cue(first.cue_id)  # tới thẳng lỗi nghiêm trọng đầu tiên
            self._show_error(f"Chưa thể xuất: còn {s.critical} lỗi nghiêm trọng cần sửa trước.\n\n{details}\n\n"
                             "Xem bảng “Kiểm tra phụ đề” (F8 để nhảy tới lỗi).")  # fmt: skip
            return False
        if s.warning:
            return self._confirm(f"Phụ đề còn {s.warning} cảnh báo:\n\n{details}\n\nVẫn xuất?")
        return True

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
        box, yes_btn = self._confirm_box(message)
        box.exec()
        return box.clickedButton() is yes_btn

    def _confirm_box(self, message: str) -> tuple[QMessageBox, QPushButton]:
        """Hộp hỏi Có/Không; mặc định và phím Esc là "Không"."""
        box = QMessageBox(QMessageBox.Icon.Question, APP_NAME, message, QMessageBox.StandardButton.NoButton, self)
        yes_btn = box.addButton("Có", QMessageBox.ButtonRole.YesRole)
        no_btn = box.addButton("Không", QMessageBox.ButtonRole.NoRole)
        box.setDefaultButton(no_btn)
        box.setEscapeButton(no_btn)
        return box, yes_btn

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
        self.stop_waveform()
        if self._ctx is not None:
            self._ctx.close()
        self._ctx = ctx
        self._media_offline = False
        self._editor.clear()
        self._recent.add(ctx.folder)
        self._load_cues()
        self._resolve_media()
        self._refresh()
        self._show_media()
        self.load_waveform()

    # ================================================================ video

    # ================================================================ liên kết lại video (Vòng 3, C1 — FR-03)

    @property
    def media_offline(self) -> bool:
        return self._media_offline

    def _ask_missing_media(self, message: str) -> bool:
        """True = "Tìm video…", False = "Mở không có video" — tách riêng để test thay thế."""
        box = QMessageBox(QMessageBox.Icon.Warning, APP_NAME, message, QMessageBox.StandardButton.NoButton, self)
        box.setWindowTitle("Không tìm thấy video")
        find_btn = box.addButton("Tìm video…", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Mở không có video", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(find_btn)
        box.exec()
        return box.clickedButton() is find_btn

    def _pick_video(self, start_dir: Path) -> Path | None:
        path, _ = QFileDialog.getOpenFileName(self, "Tìm video của dự án", str(start_dir), VIDEO_FILTER)
        return Path(path) if path else None

    def _resolve_media(self) -> None:
        """Mở dự án: video gốc mất/đổi → hỏi Tìm video… / Mở không có video; chọn sai thì báo lý do rồi hỏi lại."""
        if self._ctx is None:
            return
        status = self._services.media.media_status(self._ctx)
        if status in (MediaStatus.OK, MediaStatus.NONE):
            return
        media = self._ctx.repo.get_media()
        assert media is not None
        if status is MediaStatus.MISSING:
            message = (f"Không tìm thấy video gốc của dự án:\n{media.path}\n\n"
                       "Video có thể đã bị di chuyển, đổi tên hoặc xóa.")  # fmt: skip
        else:
            message = (f"Video gốc đã thay đổi kể từ khi nhập vào dự án (khác kích thước hoặc thời điểm sửa):\n"
                       f"{media.path}\n\nHãy chọn lại đúng video (cùng thời lượng).")  # fmt: skip
        while self._ask_missing_media(message):
            path = self._pick_video(media.path.parent if media.path.parent.is_dir() else self._default_location())
            if path is not None and self.relink_video(path):
                return
        self._media_offline = True
        self._set_status("Đang mở không có video: chỉ xem/sửa chữ; trình phát và tạo phụ đề tạm tắt.")

    def relink_video_dialog(self) -> None:
        if self._ctx is None or self.is_running:
            return
        media = self._ctx.repo.get_media()
        start = media.path.parent if media and media.path.parent.is_dir() else self._default_location()
        path = self._pick_video(start)
        if path is not None:
            self.relink_video(path)

    def relink_video(self, path: Path) -> bool:
        if self._ctx is None or self.is_running:
            return False
        ctx = self._ctx
        if not self._guard(lambda: self._services.media.relink_media(ctx, path)):
            return False
        self._media_offline = False
        self._refresh()
        self._show_media()
        self.load_waveform()
        self._set_status(f"Đã liên kết lại video: {path}")
        return True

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
        if not self.ensure_model(dialog.model_name):
            return
        self.start_transcription(dialog.model_name, dialog.language)

    # ---------------------------------------------------------------- tải mô hình lần đầu (Vòng 3, E1)

    def ensure_model(self, model_name: str) -> bool:
        """Mô hình chưa có trên máy → hỏi rồi tải (có tiến trình, hủy được). True nếu đã sẵn sàng."""
        if self._services.transcription.is_model_downloaded(model_name):
            return True
        size = next((mb for name, _, mb in MODEL_CHOICES if name == model_name), None)
        about = f" (khoảng {size:,} MB)".replace(",", ".") if size else ""
        if not self._confirm(f"Mô hình “{model_name}” chưa có trên máy{about}.\n\n"
                             f"Cần kết nối Internet để tải về một lần, lưu tại:\n{self.models_dir}\n\nTải ngay?"):  # fmt: skip
            return False
        return self.download_model(model_name)

    def download_model(self, model_name: str) -> bool:
        dialog = QProgressDialog(f"Đang chuẩn bị tải mô hình {model_name}…", "Hủy", 0, 1000, self)
        dialog.setWindowTitle("Tải mô hình")
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        dialog.setMinimumDuration(0)
        dialog.setAutoClose(False)
        dialog.setAutoReset(False)
        dialog.setMinimumWidth(460)
        thread = QThread(self)
        worker = DownloadWorker(self._services.transcription, model_name)
        worker.moveToThread(thread)
        outcome: list[tuple[str, str, str]] = []

        thread.started.connect(worker.run)
        # Phải là phương thức của QObject: hàm lồng/lambda bị gọi ngay trong luồng tải → vẽ hộp thoại sai luồng → sập.
        worker.progress.connect(self._on_download_progress)
        worker.succeeded.connect(lambda: outcome.append(("ok", "", "")))
        worker.failed.connect(lambda m, d: outcome.append(("failed", m, d)))
        worker.cancelled.connect(lambda: outcome.append(("cancelled", "", "")))
        worker.done.connect(thread.quit)
        # Gọi trực tiếp ở luồng giao diện (lambda): nếu cancel là @Slot của worker, Qt sẽ xếp hàng sang luồng worker —
        # luồng đó đang bận chạy run() nên lệnh hủy chỉ tới khi tải xong. cancel() chỉ bật threading.Event nên an toàn.
        dialog.canceled.connect(lambda: worker.cancel())
        loop = QEventLoop(self)
        thread.finished.connect(loop.quit)
        self._download_dialog = dialog  # cho test bấm Hủy
        thread.start()
        dialog.show()
        loop.exec()
        dialog.close()
        thread.wait()
        worker.deleteLater()
        thread.deleteLater()
        self._download_dialog = None
        kind, message, detail = outcome[0] if outcome else ("failed", "Tải mô hình bị gián đoạn.", "")
        if kind == "ok":
            self._set_status(f"Đã tải mô hình {model_name}.")
            return True
        if kind == "cancelled":
            self._set_status("Đã hủy tải mô hình. Tệp đang tải dở sẽ được tải lại từ đầu ở lần sau.")
            return False
        self._show_error(message, detail)
        return False

    def _on_download_progress(self, fraction: float | None, message: str) -> None:
        dialog = self._download_dialog
        if dialog is None:
            return
        if fraction is None:
            dialog.setRange(0, 0)
        else:
            dialog.setRange(0, 1000)
            dialog.setValue(int(fraction * 1000))
        dialog.setLabelText(message)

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
            if self.export("srt", dst, check=False) is None:
                return False  # không xuất được bản lưu → không thay, tránh mất bản sửa
        return True

    # ---------------------------------------------------------------- nhập phụ đề SRT/VTT (v1.1, A4 — FR-17)

    def _ask_import_replace(self, edited_count: int, total: int) -> tuple[bool, bool]:
        """(tiếp tục?, xuất SRT trước?) — tách riêng để test thay thế."""
        dialog = RetranscribeDialog(edited_count, self, importing=True, total=total)
        dialog.exec()
        return dialog.accepted_choice, dialog.backup.isChecked()

    def import_subtitles_dialog(self) -> None:
        if self._ctx is None or self.is_running:
            return
        start = str(self._settings.value("last_subtitle_dir") or self._ctx.exports_dir)
        path, _ = QFileDialog.getOpenFileName(self, "Nhập phụ đề", start, IMPORT_FILTER)
        if path:
            self._settings.setValue("last_subtitle_dir", str(Path(path).parent))
            self.import_subtitles(Path(path))

    def import_subtitles(self, path: Path) -> bool:
        """Đọc tệp (hỏng → báo dòng lỗi đầu tiên, không đổi gì) → đã có phụ đề thì cảnh báo → thay toàn bộ (một bước
        hoàn tác) → chạy kiểm tra lỗi ngay."""
        if not self._editable():
            return False
        self._commit_pending_text()
        imported: list[list[Cue]] = []
        if not self._guard(lambda: imported.append(self._services.imports.read(path))):
            return False
        current = self._model.cues()
        if current:
            edited = sum(c.is_edited for c in current)
            proceed, backup = self._ask_import_replace(edited, len(current))
            if not proceed:
                return False
            if backup and self._ctx is not None:
                dst = self._services.export.backup_path(self._ctx, "srt", datetime.now())
                if self.export("srt", dst, check=False) is None:
                    return False
        if not self._editor.import_cues(current, imported[0], path.name):
            return False
        issues = self.revalidate_now()
        s = summarize(issues)
        self._set_status(f"Đã nhập {len(imported[0])} dòng từ {path.name} · {s.critical} lỗi nghiêm trọng, "
                         f"{s.warning} cảnh báo (Ctrl+Z để hoàn tác).")  # fmt: skip
        if s.critical:
            self._validation_dock.show()
        return True

    # ---------------------------------------------------------------- xuất video có phụ đề in sẵn (v1.1, A6 — FR-22)

    def export_video_dialog(self) -> None:
        if self._ctx is None or self.is_running or self._media_offline or not self.check_before_export():
            return
        default = self._services.video_export.default_path(self._ctx)
        path, _ = QFileDialog.getSaveFileName(self, "Xuất video có phụ đề", str(default), "Video MP4 (*.mp4)")
        if path:
            self.start_video_export(Path(path), check=False)

    def start_video_export(self, dst: Path, check: bool = True) -> bool:
        """Chạy nền: ffmpeg in phụ đề (kiểu ASS ở Cài đặt) vào hình. Lỗi nghiêm trọng → chặn như xuất SRT."""
        if self._ctx is None or self.is_running or self._media_offline:
            return False
        if check and not self.check_before_export():
            return False
        thread = QThread(self)
        worker = VideoExportWorker(self._services.video_export, self._ctx, dst, self.subtitle_style)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.progress.connect(self._on_progress)
        worker.succeeded.connect(self._on_video_exported)
        worker.failed.connect(self._on_video_failed)
        worker.cancelled.connect(self._on_video_cancelled)
        worker.done.connect(thread.quit)
        thread.finished.connect(self._on_thread_finished)
        self._thread, self._worker = thread, worker
        self._progress.setRange(0, 1000)
        self._progress.setValue(0)
        self._progress.show()
        self._cancel_btn.setEnabled(True)
        self._cancel_btn.setText("Hủy")
        self._cancel_btn.show()
        self._set_status("Đang chuẩn bị xuất video…")
        self._refresh()
        logger.info("Bắt đầu xuất video có phụ đề: %s", dst)
        thread.start()
        return True

    def _on_video_exported(self, out: Path) -> None:
        self._set_status(f"Đã xuất video có phụ đề: {out}")
        if not self._close_after_worker:
            self._show_exported(out, "Đã xuất video có phụ đề:")

    def _on_video_failed(self, message: str, detail: str) -> None:
        self._set_status("Xuất video thất bại. Không có tệp dở dang nào được giữ lại.")
        if not self._close_after_worker:
            self._show_error(message, detail)

    def _on_video_cancelled(self) -> None:
        self._set_status("Đã hủy xuất video. Không có tệp dở dang nào được giữ lại.")

    def _show_exported(self, out: Path, title: str) -> None:
        box = QMessageBox(QMessageBox.Icon.Information, APP_NAME, f"{title}\n{out}", QMessageBox.StandardButton.Ok, self)
        open_btn = box.addButton("Mở thư mục", QMessageBox.ButtonRole.ActionRole)
        box.exec()
        if box.clickedButton() is open_btn:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(out.parent)))

    def start_transcription(self, model_name: str, language: str | None) -> bool:
        if self._ctx is None or self.is_running or self._media_offline:
            return False
        self.stop_waveform()  # cùng ghi cache/audio.wav → không chạy song song
        thread = QThread(self)
        worker = TranscriptionWorker(self._services.transcription, self._ctx, model_name, language, self.vad_filter)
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
        logger.info("Bắt đầu tạo phụ đề: model=%s, language=%s, vad=%s", model_name, language, self.vad_filter)
        thread.start()
        return True

    def cancel_transcription(self) -> None:
        if self._worker is None:
            return
        self._worker.cancel()
        self._cancel_btn.setEnabled(False)
        self._cancel_btn.setText("Đang dừng…")
        if isinstance(self._worker, VideoExportWorker):
            self._set_status("Đang dừng xuất video…")
        else:
            self._set_status("Đang dừng… (có thể mất tới ~10 s với mô hình lớn)")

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
        if not self._video_panel.waveform.has_waveform:
            QTimer.singleShot(0, self.load_waveform)  # sau khi luồng nhận dạng kết thúc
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
        if self._ctx is None or not self.check_before_export():
            return
        default = self._services.export.default_path(self._ctx, fmt)
        path, _ = QFileDialog.getSaveFileName(self, f"Xuất {fmt.upper()}", str(default),
                                              f"Phụ đề {fmt.upper()} (*.{fmt})")  # fmt: skip
        if not path:
            return
        out = self.export(fmt, Path(path), check=False)
        if out is not None:
            box = QMessageBox(QMessageBox.Icon.Information, APP_NAME, f"Đã xuất phụ đề:\n{out}",
                              QMessageBox.StandardButton.Ok, self)  # fmt: skip
            open_btn = box.addButton("Mở thư mục", QMessageBox.ButtonRole.ActionRole)
            box.exec()
            if box.clickedButton() is open_btn:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(out.parent)))

    def export(self, fmt: str, dst: Path | None = None, check: bool = True) -> Path | None:
        """``check=False``: đã kiểm tra ở hộp thoại, hoặc bản lưu dự phòng trước khi nhận dạng lại (luôn xuất)."""
        if self._ctx is None or self.is_running:
            return None
        if check and not self.check_before_export():
            return None
        ctx = self._ctx
        result: list[Path] = []
        style = self.subtitle_style if fmt == "ass" else None
        if not self._guard(lambda: result.append(self._services.export.export(ctx, fmt, dst, style))):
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

    # ---------------------------------------------------------------- hộp thoại Cài đặt (v1.1, A2)

    @property
    def subtitle_style(self) -> SubtitleStyle:
        """Kiểu ASS / phụ đề in vào video (QSettings ``style/…``); giá trị hỏng → mặc định."""
        d = SubtitleStyle()
        v = self._settings.value
        try:
            return SubtitleStyle(
                font_name=str(v("style/font", d.font_name)), font_size=int(v("style/size", d.font_size)),
                primary_color=str(v("style/color", d.primary_color)),
                outline_color=str(v("style/outline_color", d.outline_color)),
                outline_width=float(v("style/outline", d.outline_width)), bold=_as_bool(v("style/bold"), d.bold),
            )  # fmt: skip
        except (TypeError, ValueError):
            logger.warning("Kiểu phụ đề trong cài đặt không hợp lệ, dùng mặc định")
            return d

    def _save_style(self, style: SubtitleStyle) -> None:
        for key, value in (("font", style.font_name), ("size", style.font_size), ("color", style.primary_color),
                           ("outline_color", style.outline_color), ("outline", style.outline_width),
                           ("bold", style.bold)):  # fmt: skip
            self._settings.setValue(f"style/{key}", value)

    @property
    def vad_filter(self) -> bool:
        return _as_bool(self._settings.value(VAD_KEY), True)

    def current_settings(self) -> SettingsValues:
        return SettingsValues(
            theme=self.theme_mode,
            models_dir=self.models_dir,
            models={key: self.model_for_language(None if key == "auto" else key) for key, _ in MODEL_LANGUAGES},
            vad_filter=self.vad_filter,
            rules=self._ctx.project.rules if self._ctx is not None else None,
            style=self.subtitle_style,
        )

    def settings_dialog(self) -> None:
        if self.is_running:
            return
        self._commit_pending_text()
        dialog = SettingsDialog(self.current_settings(), self._ctx.project.name if self._ctx else None, self)
        if dialog.exec() == SettingsDialog.DialogCode.Accepted:
            self.apply_settings(dialog.values())

    def apply_settings(self, values: SettingsValues) -> bool:
        """Lưu cài đặt; quy tắc mới → lưu vào dự án, nạp lại CPS và chạy lại kiểm tra lỗi ngay (không chia lại dòng)."""
        if self.is_running:
            return False
        if values.theme is not self.theme_mode:
            self.apply_theme_mode(values.theme)
        if values.models_dir != self.models_dir:
            self.set_models_dir(values.models_dir)
        for key, name in values.models.items():
            self._settings.setValue(_model_key(None if key == "auto" else key), name)
        self._settings.setValue(VAD_KEY, values.vad_filter)
        self._save_style(values.style)
        self._settings.sync()
        if values.rules is not None and self._ctx is not None and values.rules != self._ctx.project.rules:
            ctx, rules = self._ctx, values.rules
            if not self._guard(lambda: self._services.projects.update_rules(ctx, rules)):
                return False
            self._load_cues()
            self.revalidate_now()
            s = summarize(self._issues)
            self._set_status(f"Đã lưu quy tắc phụ đề · kiểm tra lại: {s.critical} lỗi nghiêm trọng, {s.warning} cảnh báo.")
        else:
            self._set_status("Đã lưu cài đặt.")
        return True

    # ================================================================ đóng cửa sổ

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (tên của Qt)
        if self.is_running:
            task = "xuất video" if isinstance(self._worker, VideoExportWorker) else "tạo phụ đề"
            if self._close_after_worker or self._confirm(f"Đang {task}. Hủy tác vụ và thoát?"):
                self._close_after_worker = True
                self.cancel_transcription()
                self._set_status("Đang hủy để thoát…")
            event.ignore()  # chờ worker dừng rồi tự đóng (_on_thread_finished)
            return
        self.stop_waveform()
        self._video_panel.set_source(None)
        self._settings.setValue("layout/hsplit", self._hsplit.saveState())
        self._settings.setValue("layout/vsplit", self._vsplit.saveState())
        if self._ctx is not None:
            self._ctx.close()
            self._ctx = None
        self._settings.sync()
        event.accept()
