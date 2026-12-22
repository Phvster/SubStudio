"""Chụp ảnh giao diện cho báo cáo/duyệt (v1.1): màn hình khởi động, biên tập (sáng/tối) và bộ hình Chương 4–5.

Dựng dự án mẫu trong thư mục tạm từ ``samples/vietnamese.substudio`` (kết quả nhận dạng thật), liên kết tới
``samples/vietnamese_crop.mkv``; QSettings riêng (tệp .ini tạm) → không đụng cài đặt thật, ảnh không lộ đường dẫn máy.

    python scripts/chup_giao_dien.py [thư_mục_ra]      (mặc định docs/screenshots/v1.1)
    python scripts/chup_giao_dien.py [thư_mục_ra] --full   (thêm Hình 4.14, 5.2–5.7, Cài đặt, Tìm/thay, xuất video;
                                                            chạy nhận dạng thật bằng turbo trong ``models/``)
Toạ độ 5 vùng của Hình 4.14 ghi vào ``vung_h4_14.json`` (docs/report/h4_14_chu_thich.py đọc lại).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QPoint, QSettings  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel, QWidget  # noqa: E402

from app.bootstrap import DEFAULT_MODELS_DIR, build_services  # noqa: E402
from app.ui.dialogs.new_project_dialog import NewProjectDialog  # noqa: E402
from app.ui.dialogs.settings_dialog import SettingsDialog  # noqa: E402
from app.ui.dialogs.transcribe_dialog import TranscribeDialog  # noqa: E402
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


def region(w: QWidget, child: QWidget) -> list[int]:
    p = child.mapTo(w, QPoint(0, 0))
    return [p.x(), p.y(), p.x() + child.width() - 1, p.y() + child.height() - 1]


def wait_for(cond, seconds: float) -> bool:  # type: ignore[no-untyped-def]
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if cond():
            return True
        pump(0.05)
    return False


def full_set(w: MainWindow, out: Path, tmp: Path, base: Path) -> None:
    """Bộ hình báo cáo v1.1. Mọi thanh trạng thái đặt chữ trung tính; trường đường dẫn chỉ hiện phần đuôi."""
    status = "Đã mở dự án “Bản tin thử”"
    # Hình 4.14: màn hình biên tập (ảnh v11_bien_tap_sang.png) + toạ độ 5 vùng
    regions = {"1": region(w, w.video_panel), "2": region(w, w._table), "3": region(w, w.cue_editor),
               "4": region(w, w._validation_dock), "5": region(w, w.statusBar())}  # fmt: skip
    (out / "vung_h4_14.json").write_text(json.dumps(regions), encoding="utf-8")
    w._validation_dock.hide()
    pump(0.3)

    # Hình 5.2: hộp thoại Dự án mới. Thư mục dài → ô chỉ hiện đuôi đường dẫn (không lộ thư mục máy).
    vids = base.parent / "Video thử"
    vids.mkdir(parents=True)
    clip = vids / "bản tin hôm nay.mkv"
    shutil.copyfile(SAMPLES / "vietnamese_crop.mkv", clip)
    dlg = NewProjectDialog(base, w)
    dlg.set_video(clip)
    dlg.show()
    pump(0.5)
    for label in dlg.findChildren(QLabel):  # dòng "Dự án sẽ được tạo tại: <đường dẫn đầy đủ>" → che phần đầu
        if str(tmp) in label.text():
            label.setText(label.text().replace(str(tmp), "…"))
    pump(0.3)
    dlg.grab().save(str(out / "h5_02_du-an-moi.png"))
    dlg.reject()

    # Hình 5.3: hộp thoại cấu hình nhận dạng
    td = TranscribeDialog(w._services.transcription.is_model_downloaded, w.model_for_language, default_language="vi",
                          has_existing_cues=True, parent=w)  # fmt: skip
    td.show()
    pump(0.5)
    td.grab().save(str(out / "h5_03_cau-hinh-nhan-dang.png"))
    td.reject()

    # Hình 5.5: phát video, phụ đề chồng lên hình, dòng đang phát được chọn
    cue = w.cue_model.cue_at(2)
    w.go_to_cue(cue.id)
    w.video_panel.seek((cue.start_ms + cue.end_ms) // 2)
    pump(1.5)
    w._set_status(status)
    pump(0.2)
    w.grab().save(str(out / "h5_06_phat-dong-bo.png"))

    # Hình 5.6: sau khi sửa một dòng (sửa lỗi nhận dạng có trong dữ liệu mẫu)
    fixes = [("độc ao", "nốc ao"), ("trọng cài", "trọng tài"), ("bên bảng", "biên bản"), ("Tự cố", "Sự cố")]
    target = next(((c, a, b) for c in w.cue_model.cues() for a, b in fixes if a in c.text), None)
    if target is not None:
        c, a, b = target
        w.go_to_cue(c.id)
        pump(0.4)
        w.cue_editor.text.setPlainText(c.text.replace(a, b))
        w.cue_editor.commit_text()
        pump(0.6)
        w._set_status(f"Đã lưu dòng {w.cue_model.cues().index(next(x for x in w.cue_model.cues() if x.id == c.id)) + 1}")
        pump(0.2)
        w.grab().save(str(out / "h5_07b_sau-khi-sua.png"))

    # Hình 5.7: lỗi nghiêm trọng (xóa hết chữ một dòng) + bảng kiểm tra
    c2 = w.cue_model.cue_at(1)
    w.go_to_cue(c2.id)
    pump(0.3)
    w.cue_editor.text.setPlainText("")
    w.cue_editor.commit_text()
    w._validation_dock.show()
    pump(1.0)
    w._set_status(status)
    pump(0.2)
    w.grab().save(str(out / "h5_09_loi-nghiem-trong.png"))
    w.undo()
    pump(0.5)
    w._validation_dock.hide()

    # Cài đặt (v1.1): thẻ Quy tắc phụ đề
    sd = SettingsDialog(w.current_settings(), w.context.project.name if w.context else None, w)
    sd.tabs.setCurrentIndex(3)
    sd.show()
    pump(0.5)
    sd.grab().save(str(out / "v11_cai_dat_quy_tac.png"))
    sd.tabs.setCurrentIndex(0)
    pump(0.3)
    sd.grab().save(str(out / "v11_cai_dat_chung.png"))
    sd.reject()

    # Tìm và thay thế (v1.1)
    w.open_find(True)
    w.find_bar.find_edit.setText("Sekihara")
    w.find_bar.replace_edit.setText("Sekihara (S.)")
    pump(0.6)
    w.find_next(True)
    pump(0.6)
    w._set_status(status)
    pump(0.2)
    w.grab().save(str(out / "v11_tim_thay.png"))
    w.find_bar.close()
    pump(0.3)

    # Xuất video có phụ đề (v1.1): tiến trình ở thanh trạng thái + một khung hình của tệp MP4
    w._show_exported = lambda *a, **k: None  # type: ignore[method-assign]  # không mở hộp thoại chặn
    mp4 = tmp / "xuất" / "bản tin có phụ đề.mp4"
    assert w.start_video_export(mp4, check=False)
    wait_for(lambda: w._progress.value() >= 350, 60)
    w.grab().save(str(out / "v11_dang_xuat_video.png"))
    wait_for(lambda: not w.is_running, 120)
    if mp4.exists():
        cue = w.cue_model.cue_at(1)
        at = f"{(cue.start_ms + cue.end_ms) / 2000:.2f}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", at, "-i", str(mp4), "-frames:v", "1",
                        str(out / "v11_khung_hinh_hardsub.png")], check=True)  # fmt: skip

    # Hình 5.4: tiến trình khi nhận dạng thật (turbo, tiếng Việt)
    w._set_status(status)
    assert w.start_transcription("large-v3-turbo", "vi")
    wait_for(lambda: w._progress.maximum() > 0 and w._progress.value() >= 400, 120)
    pump(0.3)
    w.grab().save(str(out / "h5_04_tien-trinh.png"))
    wait_for(lambda: not w.is_running, 180)
    pump(0.5)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = Path(args[0]) if args else ROOT / "docs" / "screenshots" / "v1.1"
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("SubStudio")
    tmp = Path(tempfile.mkdtemp(prefix="substudio_chup_"))
    # Thư mục tên dài: ô đường dẫn trong hộp thoại chỉ hiện phần đuôi, không lộ thư mục tạm của máy.
    base = tmp / "Dữ liệu thử nghiệm của đồ án SubStudio — tháng 12" / "Dự án của tôi"
    base.mkdir(parents=True)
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
    if "--full" in sys.argv:
        full_set(w, out, tmp, base)
    w.close()
    pump(0.3)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"Đã lưu ảnh vào {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
