"""Cửa sổ chính (Vòng 1): dự án, nhập video, tạo phụ đề chạy nền, bảng phụ đề chỉ xem, xuất SRT/VTT."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths, Qt, QThread, QUrl
from PySide6.QtGui import QAction, QCloseEvent, QDesktopServices, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from app.domain.errors import AppError
from app.services.container import Services
from app.services.project_service import DB_NAME, ProjectContext
from app.services.transcription_service import TranscriptionResult
from app.ui.dialogs.new_project_dialog import NewProjectDialog
from app.ui.dialogs.transcribe_dialog import TranscribeDialog
from app.ui.formatting import format_decimal, media_summary
from app.ui.models.cue_table_model import COL_TEXT, CueTableModel
from app.ui.recent_projects import RecentProjects
from app.ui.workers import TranscriptionWorker

logger = logging.getLogger(__name__)

APP_NAME = "SubStudio"
VIDEO_FILTER = (
    "Video/âm thanh (*.mp4 *.mkv *.mov *.avi *.webm *.m4v *.wmv *.mp3 *.wav *.m4a *.flac *.aac *.ogg);;Tất cả tệp (*)"
)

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
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(COL_TEXT, QHeaderView.ResizeMode.Stretch)

        self._summary_label = QLabel()
        self._summary_label.setStyleSheet("color: gray;")

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addLayout(top)
        layout.addWidget(self._table, 1)
        layout.addWidget(self._summary_label)
        self.setCentralWidget(central)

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
        self._import_btn.setEnabled(ctx is not None and media is None and not running)
        self._import_btn.setToolTip("Mỗi dự án chỉ gắn một video. Muốn dùng video khác, hãy tạo dự án mới."
                                    if media is not None else "")  # fmt: skip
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
            return
        try:
            self._services.media.require_media(self._ctx)
        except AppError as exc:
            self._media_label.setText(f"{media_summary(media)}\n⚠ {exc.user_message}")
            self._media_label.setStyleSheet("color: #b00020;")
            return
        self._media_label.setText(media_summary(media))
        self._media_label.setStyleSheet("")

    def _load_cues(self) -> None:
        self._model.set_cues(self._ctx.repo.list_cues() if self._ctx else [])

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
        dialog = NewProjectDialog(self._default_location(), self)
        if dialog.exec() != NewProjectDialog.DialogCode.Accepted:
            return
        self._settings.setValue("last_location", str(dialog.location))
        if self.create_project(dialog.project_folder, dialog.project_name):
            self.import_video_dialog()  # mỗi dự án một video: hỏi luôn

    def create_project(self, folder: Path, name: str) -> bool:
        if self.is_running:
            return False
        result: list[ProjectContext] = []
        if not self._guard(lambda: result.append(self._services.projects.create_project(folder, name))):
            return False
        self._set_context(result[0])
        self._set_status(f"Đã tạo dự án tại {folder}")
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
        self._recent.add(ctx.folder)
        self._load_cues()
        self._refresh()
        self._show_media()

    # ================================================================ video

    def import_video_dialog(self) -> None:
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
        last_lang = self._settings.value("last_language")
        dialog = TranscribeDialog(
            self._services.transcription.is_model_downloaded,
            default_model=str(self._settings.value("last_model") or "small"),
            default_language=str(last_lang) if last_lang else None,
            has_existing_cues=self._model.rowCount() > 0,
            parent=self,
        )
        if dialog.exec() != TranscribeDialog.DialogCode.Accepted:
            return
        self._settings.setValue("last_model", dialog.model_name)
        self._settings.setValue("last_language", dialog.language or "")
        self.start_transcription(dialog.model_name, dialog.language)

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
        if self._ctx is not None:
            self._ctx.close()
            self._ctx = None
        self._settings.sync()
        event.accept()
