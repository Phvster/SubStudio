import random
import unicodedata

import pytest

from app.domain.models import Cue, CueSource, Segment, SegmentationRules, Word
from app.services.segmentation import build_cues, count_violations, wrap_lines

R = SegmentationRules()


def mk_seg(idx: int, spec: list[tuple], text: str | None = None) -> Segment:
    """spec: [(chữ, start_ms, end_ms[, xác suất]), ...]"""
    words = [Word(i, s, e, t, p[0] if p else 0.9) for i, (t, s, e, *p) in enumerate(spec)]
    return Segment(
        idx=idx,
        start_ms=words[0].start_ms if words else 0,
        end_ms=words[-1].end_ms if words else 0,
        text=text if text is not None else " ".join(w.text for w in words),
        avg_logprob=-0.3,
        no_speech_prob=0.01,
        compression_ratio=1.4,
        words=words,
    )


def flow(texts: list[str], start: int = 0, dur: int = 300, gap: int = 0) -> list[tuple]:
    """Các từ nối tiếp nhau, mỗi từ ``dur`` ms, cách nhau ``gap`` ms."""
    out, t = [], start
    for w in texts:
        out.append((w, t, t + dur))
        t += dur + gap
    return out


def all_text(cues: list[Cue]) -> str:
    return " ".join(c.text.replace("\n", " ") for c in cues)


def assert_invariants(cues: list[Cue], rules: SegmentationRules = R, check_gap: bool = True) -> None:
    for c in cues:
        assert c.start_ms < c.end_ms, c
        assert len(c.lines) <= rules.max_lines, c
        assert all(len(line) <= rules.max_chars_per_line for line in c.lines), c
        assert c.source is CueSource.AI and c.id is None
    for a, b in zip(cues, cues[1:]):
        assert a.end_ms <= b.start_ms, (a, b)  # không chồng lấn
        if check_gap:
            assert b.start_ms - a.end_ms >= rules.min_gap_ms, (a, b)


# ---------- cơ bản ----------


def test_empty_input() -> None:
    assert build_cues([], R) == []
    assert build_cues([mk_seg(0, [], text="")], R) == []


def test_single_short_word_extended_to_min_duration() -> None:
    cues = build_cues([mk_seg(0, [("Chào.", 1000, 1300)])], R)
    assert len(cues) == 1
    assert (cues[0].start_ms, cues[0].end_ms, cues[0].text) == (1000, 1833, "Chào.")


def test_segments_are_not_modified() -> None:
    seg = mk_seg(0, flow(["một", "hai", "ba"]))
    before = (seg.text, [(w.start_ms, w.end_ms, w.text) for w in seg.words])
    build_cues([seg], R)
    assert (seg.text, [(w.start_ms, w.end_ms, w.text) for w in seg.words]) == before


# ---------- 4 điều kiện ngắt ----------


def test_break_on_pause() -> None:
    cues = build_cues([mk_seg(0, [("xin", 0, 400), ("chào", 900, 1300)])], R)  # lặng 500 ms
    assert [c.text for c in cues] == ["xin", "chào"]


def test_no_break_on_short_pause() -> None:
    cues = build_cues([mk_seg(0, [("xin", 0, 400), ("chào", 899, 1300)])], R)  # lặng 499 ms
    assert [c.text for c in cues] == ["xin chào"]


def test_break_on_characters() -> None:
    words = [f"từ{i:02d}" for i in range(30)]  # 30 từ × 4 ký tự, 30 × 200 ms = 6 s < 7 s
    cues = build_cues([mk_seg(0, flow(words, dur=200))], R)
    assert len(cues) >= 2
    assert all_text(cues) == " ".join(words)
    assert_invariants(cues)


def test_break_on_max_duration() -> None:
    words = [f"w{i}" for i in range(20)]  # mỗi từ 1 s, chữ rất ngắn
    cues = build_cues([mk_seg(0, flow(words, dur=1000))], R)
    assert len(cues) >= 3
    assert all(c.duration_ms <= R.max_duration_ms for c in cues)
    assert all_text(cues) == " ".join(words)


def test_break_after_sentence_end_when_long_enough() -> None:
    cues = build_cues([mk_seg(0, [("Xin", 0, 500), ("chào.", 500, 1000), ("Hôm", 1000, 1300), ("nay", 1300, 1600)])], R)
    assert [c.text for c in cues] == ["Xin chào.", "Hôm nay"]


def test_no_sentence_break_when_too_short() -> None:
    cues = build_cues([mk_seg(0, [("Vâng.", 0, 300), ("Được", 300, 600)])], R)  # 300 ms < 833 ms
    assert [c.text for c in cues] == ["Vâng. Được"]


@pytest.mark.parametrize("ending", ['nhé."', "nhé!", "nhé?", "nhé…", "nhé.)"])
def test_sentence_end_variants(ending: str) -> None:
    cues = build_cues([mk_seg(0, [("Đi", 0, 500), (ending, 500, 1000), ("Sau", 1000, 1300)])], R)
    assert len(cues) == 2


def test_forced_break_backs_off_to_comma() -> None:
    first = ["Khi", "trận", "đấu", "sắp", "kết", "thúc", "ở", "hiệp", "ba", "của", "giải", "đấu", "lớn,"]
    rest = ["võ", "sĩ", "Hamada", "tung", "đòn", "quyết", "định", "khiến", "đối", "thủ", "ngã", "xuống", "sàn"]
    cues = build_cues([mk_seg(0, flow(first + rest, dur=150))], R)
    assert cues[0].text.replace("\n", " ").endswith("lớn,")
    assert_invariants(cues)


def test_glued_tokens_joined_without_space() -> None:
    spec = [("the", 0, 200), ("both", 200, 400), ("-European", 400, 800, 0.3), ("conflict", 800, 1200)]
    cues = build_cues([mk_seg(0, spec, text="the both-European conflict")], R)
    assert [c.text for c in cues] == ["the both-European conflict"]
    assert cues[0].needs_review  # xác suất thấp của phần ghép vẫn được giữ


def test_glue_falls_back_to_space_when_text_does_not_match() -> None:
    cues = build_cues([mk_seg(0, [("xin", 0, 300), ("chào", 300, 600)], text="khác hẳn")], R)
    assert [c.text for c in cues] == ["xin chào"]


def test_glued_unit_never_split_across_lines() -> None:
    words = ["aaaaaaaaaa"] * 4 + ["bbbbbbbbbb", "-cccccc"]  # "bbbbbbbbbb-cccccc" là một đơn vị
    text = " ".join(words[:5]) + words[5]
    cues = build_cues([mk_seg(0, flow(words, dur=100), text=text)], R)
    assert any("bbbbbbbbbb-cccccc" in line for c in cues for line in c.lines)


# ---------- B3: chống cue mồ côi (mốc từng từ THẬT của samples/vietnamese.mkv, mô hình small) ----------

REAL_CHIBA = [
    ("giây.", 23590, 23890), ("Sekihara", 24490, 24970), ("được", 24970, 25210), ("đưa", 25210, 25510),
    ("khỏi", 25510, 25670), ("vô", 25670, 25830), ("đài", 25830, 26010), ("bằng", 26010, 26210),
    ("cáng", 26210, 26550), ("và", 26550, 26670), ("chuyển", 26670, 26890), ("đến", 26890, 27010),
    ("một", 27010, 27150), ("trung", 27150, 27330), ("tâm", 27330, 27510), ("cấp", 27510, 27710),
    ("cứu", 27710, 27990), ("ở", 27990, 28110), ("tỉnh", 28110, 28290), ("Chiba.", 28290, 28590),
    ("Theo", 28590, 29370), ("Rijin,", 29370, 29850),
]
REAL_PHAU_THUAT = [
    ("ánh", 30110, 30210), ("mất", 30210, 30350), ("ý", 30350, 30470), ("thức", 30470, 30650),
    ("do", 30650, 30830), ("tụi", 30830, 31030), ("máu", 31030, 31230), ("giới", 31230, 31410),
    ("màng", 31410, 31730), ("cứng", 31730, 31930), ("cấp", 31930, 32130), ("tính", 32130, 32350),
    ("và", 32350, 32530), ("được", 32530, 32710), ("phẫu", 32710, 33030), ("thuật", 33030, 33230),
    ("khẳng", 33230, 33450), ("cấp.", 33450, 33630), ("Tình", 34230, 34370), ("trạng", 34370, 34590),
]  # fmt: skip


def _sentence_of(cues: list[Cue], word: str) -> str:
    return next(c.text.replace("\n", " ") for c in cues if word in c.text.replace("\n", " ").split())


def test_b3_chiba_not_pushed_to_next_cue() -> None:
    """Vòng 1: "…cấp cứu ở tỉnh | Chiba. Theo Rijin…" — đuôi câu bị đẩy sang đầu cue sau."""
    cues = build_cues([mk_seg(0, REAL_CHIBA)], R)
    chiba_cue = _sentence_of(cues, "Chiba.")
    assert chiba_cue.endswith("tỉnh Chiba.")  # "Chiba." không đứng đầu cue
    assert not chiba_cue.startswith("Chiba.")
    assert "Theo" not in chiba_cue.split()  # câu mới bắt đầu cue mới
    assert_invariants(cues)


def test_b3_phau_thuat_not_orphaned() -> None:
    """Vòng 1: "…và được phẫu | thuật khẳng cấp." — cue mồ côi 833 ms."""
    cues = build_cues([mk_seg(0, REAL_CHIBA + REAL_PHAU_THUAT)], R)  # cần đủ ngữ cảnh phía trước mới tái hiện
    tail = _sentence_of(cues, "cấp.")
    assert "phẫu thuật khẳng cấp." in tail and len(tail.split()) > 3
    assert all(c.duration_ms >= 1000 for c in cues if "Tình" not in c.text and "giây." not in c.text)
    assert_invariants(cues)


def test_b3_prefers_break_before_conjunction() -> None:
    words = ["aaaaaa"] * 6 + ["và"] + ["bbbbbb"] * 7 + ["cuối."]  # 15 từ, đầy ký tự trước "cuối."
    cues = build_cues([mk_seg(0, flow(words, dur=150))], R)
    assert cues[1].text.replace("\n", " ").startswith("và")


def test_b3_never_cuts_before_forty_percent() -> None:
    words = ["Ừ,"] + [f"từ{i:02d}" for i in range(25)] + ["xong."]  # dấu phẩy rất sớm: không được cắt ở đó
    cues = build_cues([mk_seg(0, flow(words, dur=150))], R)
    assert cues[0].text != "Ừ,"
    assert_invariants(cues)


# ---------- ngắt dòng ----------


def test_wrap_single_line_when_fits() -> None:
    assert wrap_lines(["Xin", "chào", "các", "bạn"], 42, 2) == ["Xin chào các bạn"]


def test_wrap_prefers_bottom_heavy() -> None:
    lines = wrap_lines(["aaaa"] * 9, 42, 2)  # 44 ký tự: chia 4/5 từ
    assert [len(x) for x in lines] == [19, 24]


def test_wrap_prefers_break_after_punctuation() -> None:
    words = "For the first time since the Cold War, the prospect of a conflict".split()
    lines = wrap_lines(words, 42, 2)
    assert lines == ["For the first time since the Cold War,", "the prospect of a conflict"]


def test_wrap_counts_vietnamese_characters_not_bytes() -> None:
    words = unicodedata.normalize("NFC", "Hamada quật Sekihara xuống sàn rung thảm").split()
    assert wrap_lines(words, 42, 2) == ["Hamada quật Sekihara xuống sàn rung thảm"]  # 40 ký tự


def test_wrap_greedy_for_more_than_two_lines() -> None:
    assert wrap_lines(["aaa", "bbb", "ccc"], 7, 3) == ["aaa bbb", "ccc"]


def test_overlong_single_word_kept_whole_on_its_own_line() -> None:
    long_word = "https://example.com/" + "x" * 40  # 60 ký tự, không thể ngắt
    cues = build_cues([mk_seg(0, flow(["Xem", long_word, "nhé"], dur=500))], R)
    assert any(long_word in c.lines for c in cues)  # không bị cắt đôi, đứng riêng một dòng
    assert all(len(c.lines) <= R.max_lines for c in cues)
    assert all_text(cues) == f"Xem {long_word} nhé"


# ---------- thời gian ----------


def test_min_gap_kept_between_adjacent_cues() -> None:
    words = [f"từ{i:02d}" for i in range(30)]
    cues = build_cues([mk_seg(0, flow(words, dur=200))], R)  # các từ sát nhau (khoảng cách 0)
    for a, b in zip(cues, cues[1:]):
        assert b.start_ms - a.end_ms >= R.min_gap_ms


def test_extension_limited_by_next_cue() -> None:
    cues = build_cues([mk_seg(0, [("A.", 0, 200), ("B", 700, 900)])], R)  # lặng 500 → 2 cue
    assert cues[0].end_ms == 700 - R.min_gap_ms
    assert cues[1].end_ms == 900 + (R.min_duration_ms - 200)


def test_overlapping_word_times_do_not_create_overlapping_cues() -> None:
    cues = build_cues([mk_seg(0, [("Xong", 0, 1000), ("rồi.", 1000, 2000), ("Tiếp", 1900, 2500)])], R)
    assert len(cues) == 2
    assert_invariants(cues, check_gap=False)


def test_zero_length_words() -> None:
    cues = build_cues([mk_seg(0, [("a", 500, 500), ("b", 500, 500)])], R)
    assert_invariants(cues)


def test_not_beyond_media_duration() -> None:
    cues = build_cues([mk_seg(0, [("cuối", 9800, 9900)])], R, media_duration_ms=10_000)
    assert cues[0].end_ms == 10_000
    cues = build_cues([mk_seg(0, [("lố", 9500, 10_600)])], R, media_duration_ms=10_000)
    assert cues[0].end_ms == 10_000


# ---------- needs_review, segment_id, dự phòng ----------


def test_needs_review_on_low_probability_word() -> None:
    cues = build_cues([mk_seg(0, [("rõ", 0, 400, 0.9), ("ràng.", 400, 1000, 0.9), ("mờ", 1000, 1400, 0.49)])], R)
    assert [c.needs_review for c in cues] == [False, True]


def test_segment_id_is_segment_of_first_word() -> None:
    s0 = mk_seg(0, [("Một", 0, 300), ("hai", 300, 600)])
    s1 = mk_seg(1, [("ba", 600, 900), ("bốn.", 900, 1200)])
    cues = build_cues([s0, s1], R)
    assert len(cues) == 1 and cues[0].segment_id == 0
    assert build_cues([s1, s0], R, segment_ids={0: 101, 1: 102})[0].segment_id == 101


def test_segment_without_words_falls_back_to_text() -> None:
    seg = Segment(0, 1000, 3000, "xin chào các bạn", -0.3, 0.01, 1.4, words=[])
    cues = build_cues([seg], R)
    assert [c.text for c in cues] == ["xin chào các bạn"]
    assert (cues[0].start_ms, cues[0].end_ms) == (1000, 3000)


# ---------- dữ liệu ngẫu nhiên có kiểm soát: bất biến luôn đúng ----------


def _random_segments(seed: int) -> list[Segment]:
    rng = random.Random(seed)
    vocab = ["một", "hai", "ba", "Hamada", "Sekihara", "xuống", "sàn,", "thảm.", "giây?", "trận", "đấu", "kỹ", "thuật"]
    segs, t = [], 0
    for idx in range(40):
        spec = []
        for _ in range(rng.randint(3, 25)):
            dur = rng.randint(100, 700)
            spec.append((rng.choice(vocab), t, t + dur, rng.random()))
            t += dur + rng.choice([0, 0, 20, 100, 300, 600, 1500])
        segs.append(mk_seg(idx, spec))
    return segs


@pytest.mark.parametrize("seed", range(5))
def test_invariants_on_random_input(seed: int) -> None:
    segs = _random_segments(seed)
    cues = build_cues(segs, R, media_duration_ms=segs[-1].end_ms + 200)
    assert_invariants(cues)
    assert all(c.duration_ms <= R.max_duration_ms for c in cues)
    assert all_text(cues) == " ".join(w.text for s in segs for w in s.words)  # không mất / đảo từ
    # Cue ngắn hơn min_duration chỉ được phép khi đã kéo dài hết mức (bị cue sau chặn).
    for a, b in zip(cues, cues[1:]):
        if a.duration_ms < R.min_duration_ms:
            assert a.end_ms == b.start_ms - R.min_gap_ms, (a, b)
    v = count_violations(cues, R)
    assert v["any"] == v["too_short"]


def test_count_violations_before_and_after() -> None:
    words = flow(("Theo bảng điểm Hamada thắng knock-out kỹ thuật ở phút thứ tư giây năm mươi sáu hiệp ba "
                  "khi trận đấu chỉ còn bốn giây").split(), dur=600)  # fmt: skip
    seg = mk_seg(0, words)
    raw = [Cue(None, seg.start_ms, seg.end_ms, seg.text)]  # dùng thẳng segment của AI làm phụ đề
    before = count_violations(raw, R)
    assert before["too_long"] == 1 and before["line_too_long"] == 1 and before["any"] == 1
    assert count_violations(build_cues([seg], R), R)["any"] == 0
