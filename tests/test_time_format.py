import pytest

from app.infra.subtitles.time_format import format_ass, format_srt, format_vtt, parse_srt_time

HOUR = 3_600_000


@pytest.mark.parametrize(
    ("ms", "srt", "vtt"),
    [
        (0, "00:00:00,000", "00:00:00.000"),
        (999, "00:00:00,999", "00:00:00.999"),
        (1000, "00:00:01,000", "00:00:01.000"),
        (59_999, "00:00:59,999", "00:00:59.999"),
        (3_599_999, "00:59:59,999", "00:59:59.999"),
        (3_723_004, "01:02:03,004", "01:02:03.004"),
        (10 * HOUR + 1, "10:00:00,001", "10:00:00.001"),
        (123 * HOUR + 45 * 60_000 + 6_789, "123:45:06,789", "123:45:06.789"),
    ],
)
def test_format_srt_and_vtt(ms: int, srt: str, vtt: str) -> None:
    assert format_srt(ms) == srt
    assert format_vtt(ms) == vtt


@pytest.mark.parametrize(
    ("ms", "ass"),
    [
        (0, "0:00:00.00"),
        (4, "0:00:00.00"),  # < 5 ms làm tròn xuống
        (5, "0:00:00.01"),  # đúng nửa làm tròn lên
        (994, "0:00:00.99"),
        (995, "0:00:01.00"),  # nhớ sang giây
        (3_723_004, "1:02:03.00"),
        (3_723_015, "1:02:03.02"),
        (59_995, "0:01:00.00"),  # nhớ sang phút
        (HOUR - 5, "1:00:00.00"),  # nhớ sang giờ
        (12 * HOUR + 34 * 60_000 + 56_789, "12:34:56.79"),
    ],
)
def test_format_ass_rounds_to_centiseconds(ms: int, ass: str) -> None:
    assert format_ass(ms) == ass


@pytest.mark.parametrize("fmt", [format_srt, format_vtt, format_ass])
def test_negative_rejected(fmt) -> None:
    with pytest.raises(ValueError):
        fmt(-1)


@pytest.mark.parametrize("fmt", [format_srt, format_vtt, format_ass])
@pytest.mark.parametrize("bad", [1.5, "100", True, None])
def test_non_int_rejected(fmt, bad) -> None:
    with pytest.raises(TypeError):
        fmt(bad)


@pytest.mark.parametrize(
    ("text", "ms"),
    [
        ("00:00:00,000", 0),
        ("00:00:00,999", 999),
        ("01:02:03,004", 3_723_004),
        ("10:00:00,001", 10 * HOUR + 1),
        ("123:45:06,789", 123 * HOUR + 45 * 60_000 + 6_789),
        ("01:02:03.004", 3_723_004),  # dấu chấm kiểu VTT
        ("00:00:01,5", 1_500),  # phần lẻ thiếu chữ số
        ("00:00:01,05", 1_050),
        ("  00:00:02,000 \r", 2_000),  # khoảng trắng / CR thừa
    ],
)
def test_parse_srt_time(text: str, ms: int) -> None:
    assert parse_srt_time(text) == ms


@pytest.mark.parametrize(
    "text",
    ["", "00:00:00", "00:60:00,000", "00:00:60,000", "00:00:00,1234", "-00:00:01,000", "aa:bb:cc,ddd"],
)
def test_parse_srt_time_invalid(text: str) -> None:
    with pytest.raises(ValueError):
        parse_srt_time(text)


@pytest.mark.parametrize("ms", [0, 1, 999, 1000, 59_999, 3_723_004, 10 * HOUR + 1, 99 * HOUR + 3_599_999])
def test_srt_and_vtt_round_trip(ms: int) -> None:
    assert parse_srt_time(format_srt(ms)) == ms
    assert parse_srt_time(format_vtt(ms)) == ms
