import random
import unicodedata

import pytest

from app.services.evaluation import Op, align, cer, normalize_for_wer, wer, word_errors


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Sự cố xảy ra, khi hiệp 3...", "sự cố xảy ra khi hiệp 3"),
        ("knock-out \"kỹ thuật\"!", "knock out kỹ thuật"),
        (unicodedata.normalize("NFD", "TIẾNG Việt"), "tiếng việt"),
        ("  a\t\nb  ", "a b"),
        ("Giá 1.000 đồng (khoảng $0,04)", "giá 1 000 đồng khoảng 0 04"),
    ],
)
def test_normalize_for_wer(raw: str, expected: str) -> None:
    assert normalize_for_wer(raw) == expected


def test_wer_identical_after_normalization() -> None:
    s = wer("Xin chào, các bạn!", "xin   chào các bạn")
    assert (s.substitutions, s.deletions, s.insertions, s.reference_length, s.rate) == (0, 0, 0, 4, 0.0)


def test_wer_hand_computed_vietnamese() -> None:
    # Ref: sự cố xảy ra khi hiệp ba (7 từ). Hyp: tự cố giải ra khi hiệp (6 từ)
    # Căn hàng: sự→tự (S), cố=cố, xảy→giải (S), ra=ra, khi=khi, hiệp=hiệp, ba→∅ (D) ⇒ S=2, D=1, I=0, WER = 3/7
    s = wer("Sự cố xảy ra khi hiệp ba", "Tự cố giải ra khi hiệp")
    assert (s.substitutions, s.deletions, s.insertions, s.reference_length) == (2, 1, 0, 7)
    assert s.rate == pytest.approx(3 / 7)
    assert s.hits == 4


def test_wer_insertions() -> None:
    # Ref: a b (2). Hyp: a x b y ⇒ I=2, WER = 2/2 = 1.0
    s = wer("a b", "a x b y")
    assert (s.substitutions, s.deletions, s.insertions) == (0, 0, 2)
    assert s.rate == 1.0


def test_wer_empty_hypothesis_is_all_deletions() -> None:
    s = wer("một hai ba", "")
    assert (s.deletions, s.rate) == (3, 1.0)


def test_wer_empty_reference_raises() -> None:
    with pytest.raises(ValueError):
        wer("  ...  ", "abc")


def test_cer_hand_computed() -> None:
    # "khiến" → "kiến": xóa 'h' ⇒ D=1, N=5
    s = cer("khiến", "kiến")
    assert (s.substitutions, s.deletions, s.insertions, s.reference_length) == (0, 1, 0, 5)
    # "trọng tài" → "trọng cài": t→c ⇒ S=1, N=8 (không tính khoảng trắng)
    s = cer("trọng tài", "trọng cài")
    assert (s.substitutions, s.reference_length) == (1, 8)


def test_cer_ignores_word_boundaries() -> None:
    assert cer("Seki Hara", "Sekihara").errors == 0


def test_word_errors_listing() -> None:
    errs = word_errors("trọng tài Akira Shibata can thiệp", "trọng cài Akira Sibata can thiệp")
    assert [(e.op, e.ref, e.hyp) for e in errs] == [(Op.SUB, "tài", "cài"), (Op.SUB, "shibata", "sibata")]


def _naive(ref: list[str], hyp: list[str]) -> int:
    d = list(range(len(hyp) + 1))
    for i in range(1, len(ref) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(hyp) + 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (ref[i - 1] != hyp[j - 1]))
    return d[-1]


@pytest.mark.parametrize("seed", range(20))
def test_counts_match_alignment_and_reference_distance(seed: int) -> None:
    rng = random.Random(seed)
    vocab = ["a", "b", "c", "d"]
    ref = [rng.choice(vocab) for _ in range(rng.randint(1, 15))]
    hyp = [rng.choice(vocab) for _ in range(rng.randint(0, 15))]
    stats = wer(" ".join(ref), " ".join(hyp))
    pairs = align(ref, hyp)
    assert stats.errors == _naive(ref, hyp)
    assert sum(p.op is not Op.MATCH for p in pairs) == stats.errors
    assert [p.ref for p in pairs if p.ref is not None] == ref
    assert [p.hyp for p in pairs if p.hyp is not None] == hyp
    assert stats.substitutions + stats.deletions + stats.hits == len(ref)
