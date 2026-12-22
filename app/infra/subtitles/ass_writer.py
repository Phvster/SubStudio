"""Bộ ghi Advanced SubStation Alpha (.ass) với MỘT kiểu "Default" (v1.1, A5 — FR-15).

* Mốc ``H:MM:SS.cc`` (làm tròn về phần trăm giây, ``format_ass``); xuống dòng ``\\N``.
* ``{``/``}`` mở khối lệnh định dạng của ASS và ``\\`` mở mã điều khiển → đổi sang ký tự toàn độ rộng ``｛ ｝ ＼``
  để chữ của người dùng không bị hiểu thành lệnh (ASS không có cách thoát chuẩn cho các ký tự này).
* Màu ASS là ``&HAABBGGRR`` (alpha 00 = đục, thứ tự xanh-lục-đỏ ngược với ``#RRGGBB``).
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from app.domain.models import Cue, SubtitleStyle
from app.infra.subtitles.time_format import format_ass
from app.infra.subtitles.writer import prepare_cues, write_text_atomic

PLAY_RES = (1920, 1080)
_ESCAPES = str.maketrans({"{": "｛", "}": "｝", "\\": "＼"})


def ass_color(hex_rgb: str, alpha: int = 0) -> str:
    """``#RRGGBB`` → ``&HAABBGGRR``."""
    r, g, b = hex_rgb[1:3], hex_rgb[3:5], hex_rgb[5:7]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def escape_ass(text: str) -> str:
    return text.translate(_ESCAPES)


class AssWriter:
    """Cài đặt ``ISubtitleWriter``."""

    extension = ".ass"

    def __init__(self, style: SubtitleStyle | None = None) -> None:
        self.style = style or SubtitleStyle()

    def header(self) -> str:
        s = self.style
        style_line = ",".join(str(v) for v in (
            "Default", s.font_name, s.font_size, ass_color(s.primary_color), ass_color("#FF0000"),
            ass_color(s.outline_color), ass_color("#000000", 0x80), -1 if s.bold else 0, 0, 0, 0, 100, 100, 0, 0,
            1, f"{s.outline_width:g}", 0, 2, 60, 60, 50, 1,
        ))  # fmt: skip
        return (
            "[Script Info]\n"
            "; Tạo bởi SubStudio\n"
            "ScriptType: v4.00+\n"
            f"PlayResX: {PLAY_RES[0]}\nPlayResY: {PLAY_RES[1]}\n"
            "WrapStyle: 0\nScaledBorderAndShadow: yes\nYCbCr Matrix: None\n\n"
            "[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
            "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
            "MarginL, MarginR, MarginV, Encoding\n"
            f"Style: {style_line}\n\n"
            "[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        )

    def render(self, cues: Sequence[Cue]) -> str:
        events = [
            f"Dialogue: 0,{format_ass(cue.start_ms)},{format_ass(cue.end_ms)},Default,,0,0,0,,"
            + r"\N".join(escape_ass(line) for line in lines)
            for cue, lines in prepare_cues(cues)
        ]
        return self.header() + "".join(f"{e}\n" for e in events)

    def write(self, cues: Sequence[Cue], path: Path) -> None:
        write_text_atomic(path, self.render(cues))
