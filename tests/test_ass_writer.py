"""Xuất ASS kiểu mặc định (v1.1, A5 — FR-15)."""

from pathlib import Path

import pytest

from app.domain.models import Cue, SubtitleStyle
from app.infra.subtitles.ass_writer import AssWriter, ass_color, escape_ass

CUES = [Cue(2, 4_590, 9_050, "Hamada quật Sekihara xuống sàn\nkhiến phần sau đầu"),
        Cue(1, 1_334, 4_126, "Tự cố {xảy} ra \\N khi")]  # fmt: skip


def test_ass_color_is_aabbggrr() -> None:
    assert ass_color("#FFFFFF") == "&H00FFFFFF"
    assert ass_color("#112233") == "&H00332211"
    assert ass_color("#000000", 0x80) == "&H80000000"


def test_render_default_style_and_events() -> None:
    text = AssWriter().render(CUES)
    assert text.startswith("[Script Info]\n")
    assert "ScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\n" in text
    assert "Style: Default,Arial,60,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,3,0,2,60,60,50,1\n" in text
    events = [line for line in text.splitlines() if line.startswith("Dialogue:")]
    assert events == [
        "Dialogue: 0,0:00:01.33,0:00:04.13,Default,,0,0,0,,Tự cố ｛xảy｝ ra ＼N khi",  # sắp theo giờ; lệnh bị vô hiệu
        r"Dialogue: 0,0:00:04.59,0:00:09.05,Default,,0,0,0,,Hamada quật Sekihara xuống sàn\Nkhiến phần sau đầu",
    ]


def test_custom_style_and_escape() -> None:
    st = SubtitleStyle("Segoe UI", 72, "#FFFF00", "#202020", 2.5, bold=True)
    assert "Style: Default,Segoe UI,72,&H0000FFFF,&H000000FF,&H00202020,&H80000000,-1,0,0,0,100,100,0,0,1,2.5,0,2," \
        in AssWriter(st).header()  # fmt: skip
    assert escape_ass("a{b}c\\d") == "a｛b｝c＼d"


@pytest.mark.parametrize("bad", [dict(font_size=4), dict(primary_color="red"), dict(outline_width=11), dict(font_name=" ")])
def test_style_validation(bad: dict) -> None:
    with pytest.raises(ValueError):
        SubtitleStyle(**bad)


def test_write_utf8_with_vietnamese_path(vn_dir: Path) -> None:
    out = vn_dir / "phụ đề.ass"
    AssWriter().write(CUES, out)
    assert "Sekihara" in out.read_text(encoding="utf-8") and not out.read_bytes().startswith(b"\xef\xbb\xbf")
