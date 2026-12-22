"""Nhập SRT/VTT (v1.1, A4 — FR-17): bộ đọc, báo dòng lỗi đầu tiên, ImportService."""

from pathlib import Path

import pytest

from app.domain.errors import AppError
from app.domain.models import CueSource
from app.infra.subtitles.reader import decode_subtitle_bytes, read_subtitle_file
from app.infra.subtitles.srt_parser import SubtitleParseError, parse_srt
from app.infra.subtitles.srt_writer import SrtWriter
from app.infra.subtitles.vtt_parser import parse_vtt, parse_vtt_time
from app.infra.subtitles.vtt_writer import VttWriter
from app.services.import_service import ImportService

VTT = """WEBVTT - bản thử
Kind: captions

NOTE đây là ghi chú
nhiều dòng

STYLE
::cue { color: yellow }

câu-1
00:00:01.330 --> 00:00:04.130 align:center line:90%
Tự cố xảy ra khi <b>hiệp 3</b> chỉ còn 9 giây,

02:05.000 --> 02:07.500
<v Bình luận viên>A &amp; B &lt;3
dòng hai
"""


def test_parse_vtt_skips_header_notes_ids_settings_and_tags() -> None:
    cues = parse_vtt(VTT)
    assert [(c.start_ms, c.end_ms, c.text) for c in cues] == [
        (1330, 4130, "Tự cố xảy ra khi hiệp 3 chỉ còn 9 giây,"),
        (125_000, 127_500, "A & B <3\ndòng hai"),
    ]
    assert all(c.source is CueSource.IMPORTED for c in cues)
    assert parse_vtt_time("1:02:03.004") == 3_723_004


def test_vtt_round_trip_with_writer() -> None:
    from app.domain.models import Cue

    original = [Cue(1, 1000, 2500, "a < b & c\nhai"), Cue(2, 3000, 4000, "ba")]
    assert [(c.start_ms, c.end_ms, c.text) for c in parse_vtt(VttWriter().render(original))] == \
        [(c.start_ms, c.end_ms, c.text) for c in original]  # fmt: skip


def test_vtt_without_header_reports_line() -> None:
    with pytest.raises(SubtitleParseError, match="Dòng 2: .*WEBVTT") as info:
        parse_vtt("\n00:00:01.000 --> 00:00:02.000\nx\n")
    assert info.value.line == 2  # dòng không trống đầu tiên


def test_srt_reports_first_bad_line() -> None:
    text = "1\n00:00:01,000 --> 00:00:02,000\nmột\n\n\n2\n00:00:03,000 -> 00:00:04,000\nhai\n"
    with pytest.raises(SubtitleParseError) as info:
        parse_srt(text)
    assert info.value.line == 7 and str(info.value).startswith("Dòng 7: khối phụ đề thứ 2")
    with pytest.raises(SubtitleParseError, match="Dòng 2: mốc thời gian không hợp lệ"):
        parse_srt("1\n00:00:01,000 --> 00:99:02,000\nmột\n")
    with pytest.raises(SubtitleParseError, match="Dòng 6: thời điểm kết thúc phải sau"):
        parse_vtt("WEBVTT\n\n00:01.000 --> 00:02.000\na\n\n00:03.000 --> 00:03.000\nb\n")


def test_decode_falls_back_to_cp1258() -> None:
    assert decode_subtitle_bytes("\ufeffxin chào".encode("utf-8")) == "xin chào"
    assert decode_subtitle_bytes("đơn ư".encode("cp1258")) == "đơn ư"


def test_read_subtitle_file_by_extension(vn_dir: Path) -> None:
    from app.domain.models import Cue

    srt = vn_dir / "phụ đề cũ.SRT"
    SrtWriter().write([Cue(1, 0, 900, "một")], srt)
    assert [c.text for c in read_subtitle_file(srt)] == ["một"]


def test_import_service_errors_are_vietnamese(vn_dir: Path) -> None:
    svc = ImportService()
    with pytest.raises(AppError, match=r"\.srt hoặc \.vtt"):
        svc.read(vn_dir / "a.ass")
    with pytest.raises(AppError, match="Không đọc được tệp"):
        svc.read(vn_dir / "không có.srt")
    bad = vn_dir / "hỏng.vtt"
    bad.write_text("WEBVTT\n\n00:00:01.000 --> 00:00:02\nx\n", encoding="utf-8")
    with pytest.raises(AppError, match="Dòng 3: mốc thời gian không hợp lệ"):
        svc.read(bad)
    empty = vn_dir / "rỗng.srt"
    empty.write_text("\n\n", encoding="utf-8")
    with pytest.raises(AppError, match="không có dòng phụ đề nào"):
        svc.read(empty)


def test_import_service_normalizes_and_sorts(vn_dir: Path) -> None:
    import unicodedata

    f = vn_dir / "ngược.srt"
    nfd = unicodedata.normalize("NFD", "Việt   Nam")
    f.write_text(f"2\n00:00:05,000 --> 00:00:06,000\nsau\n\n1\n00:00:01,000 --> 00:00:02,000\n{nfd}\n", encoding="utf-8")
    cues = ImportService().read(f)
    assert [c.text for c in cues] == ["Việt Nam", "sau"]
    assert cues[0].text == unicodedata.normalize("NFC", "Việt Nam")
