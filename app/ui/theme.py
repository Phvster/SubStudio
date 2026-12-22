"""Chủ đề sáng/tối thống nhất (v1.1, A1): kiểu Fusion + bảng màu QPalette + QSS dùng chung, biểu tượng SVG tô màu.

* ``ThemeMode.SYSTEM`` theo chế độ màu của Windows (``QStyleHints.colorScheme``); đổi trong Cài đặt, lưu QSettings.
* Màu báo lỗi/cảnh báo lấy từ ``Theme`` — test kiểm tra tương phản ≥ 4,5:1 (WCAG AA) ở CẢ HAI chủ đề.
* Nhãn đổi màu theo trạng thái dùng thuộc tính động ``role`` (``muted``/``danger``/``title``) thay cho
  ``setStyleSheet("color: …")`` cố định → đổi chủ đề là đổi màu theo, không phải tìm từng widget.
* Chủ đề hiện hành lưu trong thuộc tính của ``QApplication`` (không dùng biến cấp module).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QGuiApplication, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication, QWidget

THEME_KEY = "ui/theme"
ICONS_DIR = Path(__file__).resolve().parent / "icons"  # SVG Lucide (ISC), xem THIRD_PARTY_LICENSES.txt
_APP_PROPERTY = "substudio_theme"


class ThemeMode(StrEnum):
    SYSTEM = "system"
    LIGHT = "light"
    DARK = "dark"


THEME_LABELS = {ThemeMode.SYSTEM: "Theo Windows", ThemeMode.LIGHT: "Sáng", ThemeMode.DARK: "Tối"}


@dataclass(frozen=True)
class Theme:
    name: str
    dark: bool
    window: str  # nền cửa sổ
    base: str  # nền ô nhập, bảng
    alt_base: str  # dòng xen kẽ
    surface: str  # nền thẻ, thanh công cụ
    text: str
    muted: str  # chữ phụ
    border: str
    button: str
    button_hover: str
    accent: str  # nút chính, viền ô đang chọn
    accent_text: str
    highlight: str  # dòng đang chọn trong bảng
    highlight_text: str
    danger: str  # chữ báo lỗi (đếm ký tự vượt, CPS cao, video mất)
    review_bg: str  # nền dòng "cần xem lại"
    review_fg: str
    critical_bg: str  # ô ✖ lỗi nghiêm trọng
    critical_fg: str
    warning_bg: str  # ô ⚠ cảnh báo
    warning_fg: str


LIGHT = Theme(
    name="light", dark=False,
    window="#f3f4f6", base="#ffffff", alt_base="#f7f8fa", surface="#ffffff",
    text="#1f2328", muted="#5b616e", border="#d0d4db", button="#ffffff", button_hover="#eef1f5",
    accent="#2563eb", accent_text="#ffffff", highlight="#dbe7fd", highlight_text="#1f2328",
    danger="#c62828", review_bg="#fff1c2", review_fg="#212121",
    critical_bg="#c62828", critical_fg="#ffffff", warning_bg="#ffe9a8", warning_fg="#212121",
)  # fmt: skip
DARK = Theme(
    name="dark", dark=True,
    window="#1c1d21", base="#24262b", alt_base="#2a2c32", surface="#2a2c32",
    text="#e6e7ea", muted="#a4a9b3", border="#3c3f47", button="#30333a", button_hover="#3a3e46",
    accent="#4c8dff", accent_text="#0b1020", highlight="#2f4a7a", highlight_text="#ffffff",
    danger="#ff8a80", review_bg="#4a3d12", review_fg="#f6e7b8",
    critical_bg="#c62828", critical_fg="#ffffff", warning_bg="#ffe9a8", warning_fg="#212121",
)  # fmt: skip


# ---------------------------------------------------------------- logic thuần (test không cần cửa sổ)


def _channel(c: int) -> float:
    v = c / 255
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast_ratio(a: str, b: str) -> float:
    """Tỉ lệ tương phản WCAG 2.x giữa hai màu ``#rrggbb``."""
    la, lb = sorted((relative_luminance(a), relative_luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def parse_mode(value: object) -> ThemeMode:
    try:
        return ThemeMode(str(value))
    except ValueError:
        return ThemeMode.SYSTEM


def resolve(mode: ThemeMode, system_dark: bool) -> Theme:
    if mode is ThemeMode.SYSTEM:
        return DARK if system_dark else LIGHT
    return DARK if mode is ThemeMode.DARK else LIGHT


def stylesheet(t: Theme) -> str:
    """QSS dùng chung. Khoảng cách và cỡ chữ đặt một chỗ để mọi màn hình đều nhau."""
    return f"""
QWidget {{ font-size: 10pt; }}
QMainWindow, QDialog {{ background: {t.window}; }}
QToolBar {{ background: {t.surface}; border: none; border-bottom: 1px solid {t.border}; padding: 4px 6px; spacing: 2px; }}
QToolBar::separator {{ background: {t.border}; width: 1px; margin: 6px 6px; }}
QToolButton {{ border: 1px solid transparent; border-radius: 6px; padding: 5px 8px; color: {t.text}; }}
QToolButton:hover {{ background: {t.button_hover}; border-color: {t.border}; }}
QToolButton:pressed, QToolButton:checked {{ background: {t.highlight}; }}
QToolButton:disabled {{ color: {t.muted}; }}
QToolButton::menu-indicator {{ subcontrol-position: right bottom; width: 8px; }}
QPushButton {{ background: {t.button}; color: {t.text}; border: 1px solid {t.border}; border-radius: 6px;
              padding: 5px 12px; min-height: 18px; }}
QPushButton:hover {{ background: {t.button_hover}; }}
QPushButton:checked {{ background: {t.highlight}; color: {t.highlight_text}; }}
QPushButton:disabled {{ color: {t.muted}; background: {t.window}; }}
QPushButton[role="primary"] {{ background: {t.accent}; color: {t.accent_text}; border-color: {t.accent}; font-weight: 600; }}
QPushButton[role="primary"]:hover {{ background: {t.accent}; border-color: {t.text}; }}
QPushButton[role="big"] {{ font-size: 12pt; padding: 14px 22px; text-align: left; }}
QLineEdit, QPlainTextEdit, QTextEdit, QComboBox {{
    background: {t.base}; color: {t.text}; border: 1px solid {t.border}; border-radius: 5px; padding: 4px 6px;
    selection-background-color: {t.accent}; selection-color: {t.accent_text}; }}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus {{
    border-color: {t.accent}; }}
/* Ô số: không đặt viền/đệm bằng QSS (làm hỏng nút tăng/giảm); Fusion tự vẽ theo bảng màu. */
QAbstractSpinBox {{ min-height: 22px; }}
QPlainTextEdit[role="cue"] {{ font-size: 12pt; }}
QTableView, QTableWidget, QListWidget {{ background: {t.base}; alternate-background-color: {t.alt_base};
    color: {t.text}; border: 1px solid {t.border}; border-radius: 6px; gridline-color: {t.border};
    selection-background-color: {t.highlight}; selection-color: {t.highlight_text}; }}
QHeaderView::section {{ background: {t.surface}; color: {t.muted}; border: none; border-bottom: 1px solid {t.border};
    padding: 5px 6px; font-weight: 600; }}
QDockWidget {{ titlebar-close-icon: none; }}
QDockWidget::title {{ background: {t.surface}; padding: 5px 8px; border-top: 1px solid {t.border}; }}
QStatusBar {{ background: {t.surface}; border-top: 1px solid {t.border}; color: {t.text}; }}
QStatusBar QLabel {{ padding: 0 6px; }}
QProgressBar {{ background: {t.base}; border: 1px solid {t.border}; border-radius: 4px; text-align: center;
    max-height: 14px; font-size: 8pt; color: {t.text}; }}
QProgressBar::chunk {{ background: {t.accent}; border-radius: 3px; }}
QSplitter::handle {{ background: {t.window}; }}
QSplitter::handle:horizontal {{ width: 6px; }}
QSplitter::handle:vertical {{ height: 6px; }}
QMenuBar {{ background: {t.surface}; color: {t.text}; }}
QMenuBar::item:selected {{ background: {t.button_hover}; }}
QMenu {{ background: {t.surface}; color: {t.text}; border: 1px solid {t.border}; }}
QMenu::item {{ padding: 5px 24px 5px 24px; }}
QMenu::item:selected {{ background: {t.highlight}; color: {t.highlight_text}; }}
QMenu::item:disabled {{ color: {t.muted}; }}
QToolTip {{ background: {t.surface}; color: {t.text}; border: 1px solid {t.border}; padding: 4px; }}
QLabel[role="muted"] {{ color: {t.muted}; }}
QLabel[role="danger"] {{ color: {t.danger}; }}
QLabel[role="title"] {{ font-size: 13pt; font-weight: 600; }}
QLabel[role="heading"] {{ font-size: 18pt; font-weight: 600; }}
QFrame[role="card"] {{ background: {t.surface}; border: 1px solid {t.border}; border-radius: 8px; }}
QFrame[role="card"]:hover {{ border-color: {t.accent}; }}
QFrame[role="card"] QLabel {{ background: transparent; }}
QWidget#welcome {{ background: {t.window}; }}
"""


# ---------------------------------------------------------------- áp dụng vào ứng dụng


def system_prefers_dark() -> bool:
    hints = QGuiApplication.styleHints()
    return hints is not None and hints.colorScheme() == Qt.ColorScheme.Dark


def palette(t: Theme) -> QPalette:
    p = QPalette()
    roles = {
        QPalette.ColorRole.Window: t.window, QPalette.ColorRole.WindowText: t.text,
        QPalette.ColorRole.Base: t.base, QPalette.ColorRole.AlternateBase: t.alt_base,
        QPalette.ColorRole.ToolTipBase: t.surface, QPalette.ColorRole.ToolTipText: t.text,
        QPalette.ColorRole.PlaceholderText: t.muted, QPalette.ColorRole.Text: t.text,
        QPalette.ColorRole.Button: t.button, QPalette.ColorRole.ButtonText: t.text,
        QPalette.ColorRole.BrightText: t.danger, QPalette.ColorRole.Highlight: t.highlight,
        QPalette.ColorRole.HighlightedText: t.highlight_text, QPalette.ColorRole.Link: t.accent,
        QPalette.ColorRole.Mid: t.border, QPalette.ColorRole.Dark: t.border, QPalette.ColorRole.Light: t.surface,
    }  # fmt: skip
    for role, color in roles.items():
        p.setColor(role, QColor(color))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText, QPalette.ColorRole.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor(t.muted))
    return p


def apply_theme(app: QApplication, t: Theme) -> None:
    app.setStyle("Fusion")
    app.setPalette(palette(t))
    app.setStyleSheet(stylesheet(t))
    app.setProperty(_APP_PROPERTY, t.name)


def current_theme() -> Theme:
    """Chủ đề đã áp dụng (mặc định Sáng khi chưa áp dụng, vd. trong test)."""
    app = QApplication.instance()
    name = app.property(_APP_PROPERTY) if app is not None else None
    return DARK if name == DARK.name else LIGHT


def set_role(widget: QWidget, role: str) -> None:
    """Đổi vai trò màu của widget (``muted``/``danger``/``title``…) rồi vẽ lại theo QSS."""
    if widget.property("role") == role:
        return
    widget.setProperty("role", role)
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)


_STROKE = re.compile(r'stroke="currentColor"')


def icon(name: str, color: str, size: int = 20) -> QIcon:
    """Biểu tượng SVG ``icons/<name>.svg`` tô màu ``color`` (bản thường) và màu mờ (bản bị tắt)."""
    svg = (ICONS_DIR / f"{name}.svg").read_text(encoding="utf-8")
    result = QIcon()
    for mode, stroke in ((QIcon.Mode.Normal, f'stroke="{color}"'),
                         (QIcon.Mode.Disabled, f'stroke="{color}" stroke-opacity="0.35"')):
        renderer = QSvgRenderer(QByteArray(_STROKE.sub(stroke, svg).encode("utf-8")))
        for scale in (1, 2):
            pix = QPixmap(QSize(size * scale, size * scale))
            pix.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pix)
            renderer.render(painter, QRectF(0, 0, size * scale, size * scale))
            painter.end()
            pix.setDevicePixelRatio(scale)
            result.addPixmap(pix, mode)
    return result

