"""Chủ đề sáng/tối (v1.1, A1): tương phản màu, chọn chủ đề, biểu tượng, tóm tắt dự án cho màn hình khởi động."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.domain.models import MediaFile, Project, ProjectSummary  # noqa: E402
from app.infra.storage.sqlite_repository import SqliteProjectRepository, read_summary  # noqa: E402
from app.ui.formatting import recent_card_lines  # noqa: E402
from app.ui.theme import DARK, ICONS_DIR, LIGHT, ThemeMode, contrast_ratio, icon, parse_mode, resolve, stylesheet  # noqa: E402

THEMES = [LIGHT, DARK]


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])  # type: ignore[return-value]


def test_contrast_ratio_reference_values() -> None:
    assert contrast_ratio("#000000", "#ffffff") == pytest.approx(21.0)
    assert contrast_ratio("#777777", "#ffffff") == pytest.approx(4.48, abs=0.01)
    assert contrast_ratio("#123456", "#123456") == pytest.approx(1.0)


@pytest.mark.parametrize("t", THEMES, ids=lambda t: t.name)
def test_status_colors_keep_aa_contrast(t) -> None:
    """✖ đỏ, ⚠ vàng, chữ đỏ báo lỗi và chữ phụ: ≥ 4,5:1 ở CẢ HAI chủ đề."""
    pairs = {
        "✖ nghiêm trọng": (t.critical_fg, t.critical_bg),
        "⚠ cảnh báo": (t.warning_fg, t.warning_bg),
        "dòng cần xem lại": (t.review_fg, t.review_bg),
        "chữ đỏ trên nền bảng": (t.danger, t.base),
        "chữ đỏ trên dòng xen kẽ": (t.danger, t.alt_base),
        "chữ đỏ trên nền cửa sổ": (t.danger, t.window),
        "CPS đỏ trên dòng cần xem lại": (t.danger, t.review_bg),
        "chữ thường": (t.text, t.base),
        "chữ phụ trên nền cửa sổ": (t.muted, t.window),
        "chữ phụ trên thẻ": (t.muted, t.surface),
        "dòng đang chọn": (t.highlight_text, t.highlight),
        "nút chính": (t.accent_text, t.accent),
    }
    low = {k: round(contrast_ratio(a, b), 2) for k, (a, b) in pairs.items() if contrast_ratio(a, b) < 4.5}
    assert low == {}


def test_resolve_and_parse_mode() -> None:
    assert resolve(ThemeMode.SYSTEM, system_dark=True) is DARK
    assert resolve(ThemeMode.SYSTEM, system_dark=False) is LIGHT
    assert resolve(ThemeMode.DARK, system_dark=False) is DARK
    assert resolve(ThemeMode.LIGHT, system_dark=True) is LIGHT
    assert parse_mode("dark") is ThemeMode.DARK
    assert parse_mode(None) is ThemeMode.SYSTEM and parse_mode("tím") is ThemeMode.SYSTEM


@pytest.mark.parametrize("t", THEMES, ids=lambda t: t.name)
def test_stylesheet_uses_theme_colors(t) -> None:
    qss = stylesheet(t)
    assert t.danger in qss and t.window in qss
    assert qss.count("{") == qss.count("}")


def test_all_icons_render(qapp) -> None:
    names = sorted(p.stem for p in ICONS_DIR.glob("*.svg"))
    assert {"file-plus", "folder-open", "captions", "undo-2", "redo-2", "list-checks", "download"} <= set(names)
    for name in names:
        pix = icon(name, "#e6e7ea").pixmap(20, 20)
        assert not pix.isNull()
        assert pix.toImage().pixelColor(10, 10).alpha() >= 0  # vẽ được, không lỗi SVG


def _make_project(folder: Path, cues: int = 0) -> None:
    from app.domain.models import Cue, CueSource

    media = MediaFile(Path("D:/Phim/bản tin hôm nay.mkv"), 10, 1, 41_317, 1920, 1080, 60.0, "h264", "aac", True)
    project = Project(None, "Bản tin thử", 1_000, 1_766_400_000_000)
    repo = SqliteProjectRepository.create(folder / "project.db", project, media)
    if cues:
        from app.domain.models import TranscriptionRun

        run = repo.start_run(TranscriptionRun(None, "fake", "small", "vi", {}, "running", 1))
        repo.complete_run(run, [], [Cue(None, i * 1000, i * 1000 + 900, f"câu {i}", CueSource.AI) for i in range(cues)])
    repo.close()


def test_read_summary_is_read_only_and_handles_vietnamese_path(vn_dir: Path) -> None:
    folder = vn_dir / "Dự án của tôi" / "Bản tin thử"
    _make_project(folder, cues=3)
    db = folder / "project.db"
    before = db.stat().st_mtime_ns
    s = read_summary(db)
    assert s == ProjectSummary(folder, "Bản tin thử", 1_766_400_000_000, "bản tin hôm nay.mkv", 41_317, 3)
    assert db.stat().st_mtime_ns == before
    assert not (folder / "project.db-journal").exists()


def test_read_summary_returns_none_for_missing_or_foreign(tmp_path: Path) -> None:
    assert read_summary(tmp_path / "không có" / "project.db") is None
    junk = tmp_path / "project.db"
    junk.write_bytes(b"not a database" * 100)
    assert read_summary(junk) is None
    other = tmp_path / "khac.db"
    sqlite3.connect(other).execute("CREATE TABLE x (a)").connection.close()
    assert read_summary(other) is None  # user_version = 0 → không phải dự án


def test_recent_card_lines() -> None:
    s = ProjectSummary(Path("x"), "Bản tin", 1_766_400_000_000, "a.mkv", 41_317, 13)
    title, detail, date = recent_card_lines(s)
    assert title == "Bản tin" and detail == "a.mkv — 0:41 · 13 phụ đề" and date.startswith("Sửa lần cuối: ")
    empty = ProjectSummary(Path("x"), "Mới", 0, None, None, 0)
    assert recent_card_lines(empty)[1] == "Chưa có video · chưa có phụ đề"
