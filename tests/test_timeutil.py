import pytest

from app.domain.timeutil import seconds_to_ms


@pytest.mark.parametrize(
    ("value", "ms"),
    [
        (0, 0),
        (0.0, 0),
        (1.0005, 1001),  # float * 1000 sẽ cho 1000.4999… → sai nếu không dùng Decimal
        (1.0004, 1000),
        (2.5, 2500),
        ("25.367000", 25_367),
        (" 4.25 ", 4_250),
        (3723.004, 3_723_004),
    ],
)
def test_seconds_to_ms(value, ms: int) -> None:
    assert seconds_to_ms(value) == ms


@pytest.mark.parametrize("bad", ["N/A", "", "abc", "nan", "inf", -0.001, True])
def test_seconds_to_ms_invalid(bad) -> None:
    with pytest.raises((ValueError, TypeError)):
        seconds_to_ms(bad)
