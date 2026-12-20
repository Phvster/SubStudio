from pathlib import Path

import pytest

from app.domain.models import Cue, CueSource, Segment, SegmentationRules, Word
from app.infra.subtitles.srt_parser import parse_srt, read_srt
from app.infra.subtitles.srt_writer import SrtWriter
from app.infra.subtitles.vtt_writer import VttWriter
from app.services.segmentation import build_cues

CUES = [
    Cue(2, 5_000, 7_500, "Hamada quật Sekihara\nxuống sàn."),
    Cue(1, 1_330, 4_390, "Xin chào các bạn"),  # cố tình đặt sai thứ tự
]

SRT_EXPECTED = (
    "1\n00:00:01,330 --> 00:00:04,390\nXin chào các bạn\n"
    "\n"
    "2\n00:00:05,000 --> 00:00:07,500\nHamada quật Sekihara\nxuống sàn.\n"
)

VTT_EXPECTED = (
    "WEBVTT\n"
    "\n"
    "1\n00:00:01.330 --> 00:00:04.390\nXin chào các bạn\n"
    "\n"
    "2\n00:00:05.000 --> 00:00:07.500\nHamada quật Sekihara\nxuống sàn.\n"
)


def test_srt_render_golden() -> None:
    assert SrtWriter().render(CUES) == SRT_EXPECTED


def test_vtt_render_golden() -> None:
    assert VttWriter().render(CUES) == VTT_EXPECTED


def test_empty_cues_skipped_and_numbering_continuous() -> None:
    cues = [Cue(1, 0, 1000, "một"), Cue(2, 1000, 2000, "  \n "), Cue(3, 2000, 3000, "ba")]
    out = SrtWriter().render(cues)
    assert "1\n00:00:00,000" in out and "2\n00:00:02,000" in out and "3\n" not in out


def test_blank_lines_inside_text_removed() -> None:
    out = SrtWriter().render([Cue(1, 0, 1000, "dòng một\n\ndòng hai")])
    assert out == "1\n00:00:00,000 --> 00:00:01,000\ndòng một\ndòng hai\n"


def test_vtt_escapes_markup() -> None:
    out = VttWriter().render([Cue(1, 0, 1000, "A & B <3 --> C")])
    assert "A &amp; B &lt;3 --&gt; C" in out


def test_render_no_cues() -> None:
    assert SrtWriter().render([]) == ""
    assert VttWriter().render([]) == "WEBVTT\n"


@pytest.mark.parametrize("writer", [SrtWriter(), VttWriter()])
def test_write_utf8_no_bom_lf(writer, vn_dir: Path) -> None:
    path = vn_dir / "xuất" / f"phụ đề{writer.extension}"
    writer.write(CUES, path)
    data = path.read_bytes()
    assert not data.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" not in data
    assert "quật Sekihara" in data.decode("utf-8")
    assert not list(path.parent.glob("*.part"))


# ---------- đọc SRT ----------


def test_parse_srt_basic() -> None:
    cues = parse_srt(SRT_EXPECTED)
    assert [(c.start_ms, c.end_ms, c.text) for c in cues] == [
        (1_330, 4_390, "Xin chào các bạn"),
        (5_000, 7_500, "Hamada quật Sekihara\nxuống sàn."),
    ]
    assert all(c.source is CueSource.IMPORTED for c in cues)


def test_parse_srt_bom_crlf_missing_index_and_extra_blank_lines() -> None:
    text = "\ufeff1\r\n00:00:01,000 --> 00:00:02,000\r\nmột\r\n\r\n\r\n00:00:03,000 --> 00:00:04,000 X1:10\r\nhai\r\n"
    assert [(c.start_ms, c.text) for c in parse_srt(text)] == [(1000, "một"), (3000, "hai")]


def test_parse_srt_invalid_block() -> None:
    with pytest.raises(ValueError, match="thứ 2"):
        parse_srt("1\n00:00:01,000 --> 00:00:02,000\nmột\n\n2\nkhông có thời gian\n")


def test_parse_empty() -> None:
    assert parse_srt("") == [] and parse_srt("\ufeff \n") == []


# ---------- ghi rồi đọc lại ----------


def _fixture_segments() -> list[Segment]:
    text = ("Theo bảng điểm của Rizin, Hamada thắng knock-out kỹ thuật ở phút thứ tư giây năm mươi sáu hiệp ba. "
            "Sekihara được đưa khỏi võ đài bằng cáng và chuyển đến trung tâm cấp cứu.").split()  # fmt: skip
    words, t = [], 1330
    for i, w in enumerate(text):
        words.append(Word(i, t, t + 280, w, 0.9))
        t += 300
    return [Segment(0, words[0].start_ms, words[-1].end_ms, " ".join(text), -0.3, 0.01, 1.3, words)]


def test_srt_write_then_read_is_identical(vn_dir: Path) -> None:
    cues = build_cues(_fixture_segments(), SegmentationRules())
    path = vn_dir / "khứ hồi.srt"
    SrtWriter().write(cues, path)
    again = read_srt(path)
    assert [(c.start_ms, c.end_ms, c.text) for c in again] == [(c.start_ms, c.end_ms, c.text) for c in cues]
    SrtWriter().write(again, path)  # ghi lại lần hai: tệp giống hệt từng byte
    assert path.read_text(encoding="utf-8") == SrtWriter().render(cues)
