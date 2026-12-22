"""Chụp ảnh giao diện cho báo cáo/duyệt (v1.1): màn hình khởi động, biên tập (sáng), biên tập (tối).

Dựng dự án mẫu trong thư mục tạm từ ``samples/vietnamese.substudio`` (kết quả nhận dạng thật), liên kết tới
``samples/vietnamese_crop.mkv``; QSettings riêng (tệp .ini tạm) → không đụng cài đặt thật, ảnh không lộ đường dẫn máy.

    python scripts/chup_giao_dien.py [thư_mục_ra]      (mặc định docs/screenshots/v1.1)
"""

from __future__ import annotations

import shutil
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QSettings  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.bootstrap import DEFAULT_MODELS_DIR, build_services  # noqa: E402
from app.ui.main_window import MainWindow  # noqa: E402
from app.ui.theme import ThemeMode  # noqa: E402

SAMPLES = ROOT / "samples"
SIZE = (1440, 900)


def pump(seconds: float) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.01)


def make_project(base: Path, folder_name: str, name: str, video: Path, updated_at: int) -> Path:
    """Chép dự án mẫu, đổi tên và trỏ tới ``video`` (cập nhật đường dẫn, kích thước, thời lượng thật)."""
    folder = base / folder_name
    shutil.copytree(SAMPLES / "vietnamese.substudio", folder, ignore=shutil.ignore_patterns("*.bak", "audio.wav"))
    services = build_services(DEFAULT_MODELS_DIR)
    media = services.media.probe(video)
    with sqlite3.connect(folder / "project.db") as c:
        c.execute("UPDATE project SET name = ?, updated_at = ?", (name, updated_at))
        c.execute("UPDATE media_file SET path = ?, file_size = ?, mtime = ?, duration_ms = ?, width = ?, height = ?",
                  (str(media.path), media.file_size, media.mtime, media.duration_ms, media.width, media.height))  # fmt: skip
    return folder


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "screenshots" / "v1.1"
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("SubStudio")
    tmp = Path(tempfile.mkdtemp(prefix="substudio_chup_"))
    base = tmp / "Dự án của tôi"
    base.mkdir()
    day = 86_400_000
    now = int(time.time() * 1000)
    main_project = make_project(base, "Bản tin thử", "Bản tin thử", SAMPLES / "vietnamese_crop.mkv", now - 3_600_000)
    others = [
        make_project(base, "Phỏng vấn miền Bắc", "Phỏng vấn miền Bắc", SAMPLES / "north.mkv", now - 2 * day),
        make_project(base, "Giọng miền Trung", "Giọng miền Trung", SAMPLES / "central.mkv", now - 5 * day),
        make_project(base, "English lecture", "English lecture", SAMPLES / "english.mkv", now - 9 * day),
    ]
    settings = QSettings(str(tmp / "settings.ini"), QSettings.Format.IniFormat)
    settings.setValue("recent_projects", [str(p) for p in [main_project, *others]])
    settings.setValue("ui/theme", ThemeMode.LIGHT.value)

    w = MainWindow(build_services, settings, DEFAULT_MODELS_DIR)
    w.resize(*SIZE)
    w.show()
    pump(1.0)
    w.grab().save(str(out / "v11_khoi_dong.png"))

    assert w.open_project(main_project)
    w._set_status("Đã mở dự án “Bản tin thử”")
    w._validation_dock.show()
    pump(1.5)
    w.go_to_cue(w.cue_model.cue_at(1).id)  # dòng 2: có cờ ⚠ và CPS
    pump(2.0)
    w._set_status("Đã mở dự án “Bản tin thử”")
    pump(0.3)
    w.grab().save(str(out / "v11_bien_tap_sang.png"))
    w.apply_theme_mode(ThemeMode.DARK)
    pump(1.0)
    w.grab().save(str(out / "v11_bien_tap_toi.png"))
    w.apply_theme_mode(ThemeMode.LIGHT)
    pump(0.2)
    w.close()
    pump(0.3)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"Đã lưu ảnh vào {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
