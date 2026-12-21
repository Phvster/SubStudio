"""WER gộp phải là tổng lỗi / tổng từ, không phải trung bình các WER."""

from scripts.measure_summary import pooled


def test_pooled_is_weighted_by_reference_length() -> None:
    rows = [
        {"wer_s": "1", "wer_d": "0", "wer_i": "0", "wer_n": "10"},  # 10 %
        {"wer_s": "0", "wer_d": "0", "wer_i": "0", "wer_n": "90"},  # 0 %
    ]
    assert pooled(rows, "wer") == 0.01  # trung bình cộng sẽ là 5 %
