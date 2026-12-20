"""Điểm khởi động ứng dụng: ``python -m app`` (tùy chọn: đường dẫn thư mục dự án để mở ngay)."""

from __future__ import annotations

import logging
import os
import sys
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path
from types import TracebackType

APP_NAME = "SubStudio"


def log_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / APP_NAME / "logs"


def setup_logging(directory: Path | None = None) -> Path:
    """Ghi log ra tệp UTF-8 (console Windows cp1252 không in được tiếng Việt). Trả về đường dẫn tệp log."""
    directory = directory or log_dir()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "substudio.log"
    handler = RotatingFileHandler(path, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(threadName)s] %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    return path


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    log_path = setup_logging()
    logging.getLogger(__name__).info("Khởi động %s, log: %s", APP_NAME, log_path)

    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication, QMessageBox

    from app.bootstrap import DEFAULT_MODELS_DIR, build_services
    from app.ui.main_window import MainWindow

    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)

    def excepthook(et: type[BaseException], ev: BaseException, tb: TracebackType | None) -> None:
        logging.getLogger(__name__).critical("Lỗi chưa được xử lý:\n%s", "".join(traceback.format_exception(et, ev, tb)))
        QMessageBox.critical(None, APP_NAME, f"Đã xảy ra lỗi không mong muốn.\nChi tiết đã được ghi vào:\n{log_path}")

    sys.excepthook = excepthook

    window = MainWindow(build_services, QSettings(), DEFAULT_MODELS_DIR)
    window.show()
    if len(argv) > 1:
        window.open_project(Path(argv[1]))
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
