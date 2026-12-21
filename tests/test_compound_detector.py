"""Tránh ngắt dòng giữa từ ghép tiếng Việt (Vòng 3, Phần D)."""

from __future__ import annotations

import builtins

import pytest

from app.domain.models import Segment, SegmentationRules, Word
from app.infra.nlp.compound_detector import UndertheseaCompoundDetector, glued_breaks_from_tokens
from app.services.editing_service import EditingService
from app.services.segmentation import build_cues, wrap_lines

TEXT = "khiến phần sau đầu đối thủ đập mạnh xuống thảm và chuyển đến một trung tâm cấp cứu"


def test_glued_breaks_maps_multi_syllable_tokens_to_break_indices() -> None:
    words = ["anh", "mất", "ý", "thức", "do", "tụ", "máu."]
    tokens = ["anh", "mất", "ý thức", "do", "tụ máu", "."]  # dấu câu bị tách riêng vẫn khớp theo vị trí ký tự
    assert glued_breaks_from_tokens(words, tokens) == {3, 6}


def test_glued_breaks_ignores_tokens_it_cannot_find() -> None:
    assert glued_breaks_from_tokens(["a", "b"], ["x y", "a"]) == set()
    assert glued_breaks_from_tokens([], []) == set()


class FakeDetector:
    def __init__(self, compounds: list[str]) -> None:
        self.compounds = compounds
        self.calls = 0

    def glued_breaks(self, words):
        self.calls += 1
        text, tokens, i = words, [], 0
        while i < len(text):
            pair = " ".join(text[i : i + 2])
            if pair.rstrip(".,") in self.compounds:
                tokens.append(pair)
                i += 2
            else:
                tokens.append(text[i])
                i += 1
        return glued_breaks_from_tokens(words, tokens)


def test_wrap_lines_avoids_splitting_compound() -> None:
    words = "Sekihara được đưa khỏi võ đài bằng cáng và chuyển đến một trung tâm cấp cứu".split()
    fake = FakeDetector(["võ đài", "trung tâm", "cấp cứu"])
    lines = wrap_lines(words, 42, 2, fake)
    top, bottom = lines[0].split(), lines[1].split()
    assert len(top) not in fake.glued_breaks(top + bottom)
    assert all(len(line) <= 42 for line in lines)


def test_wrap_lines_reproduces_real_case_doi_thu() -> None:
    """Ca thật từ clip vietnamese (small): "…đối | thủ đập mạnh rung thảm." → không còn cắt "đối thủ"."""
    words = "kiến phần sau đầu đối thủ đập mạnh rung thảm.".split()  # đúng cue đã lưu: "…đối\\nthủ đập…"
    before = wrap_lines(words, 42, 2)
    after = wrap_lines(words, 42, 2, FakeDetector(["đối thủ", "rung thảm"]))
    assert before[0].endswith("đối")  # lỗi ban đầu (đã ghi từ Vòng 1)
    assert not after[0].endswith("đối") and "đối thủ" in "\n".join(after).replace("\n", " ")


def test_wrap_lines_does_not_call_detector_when_one_line_fits() -> None:
    fake = FakeDetector(["đối thủ"])
    assert wrap_lines(["đối", "thủ"], 42, 2, fake) == ["đối thủ"]
    assert fake.calls == 0


def test_punctuation_still_beats_compound_penalty_when_balanced() -> None:
    words = "Theo Rizin, anh mất ý thức do tụ máu dưới màng cứng cấp tính".split()
    lines = wrap_lines(words, 42, 2, FakeDetector(["ý thức", "tụ máu", "cấp tính"]))
    assert all(len(line) <= 42 for line in lines)
    top, bottom = lines[0].split(), lines[1].split()
    assert not (top[-1] == "ý" or top[-1] == "tụ" or top[-1] == "cấp")


def _segments() -> list[Segment]:
    words, t = [], 0
    for j, w in enumerate(TEXT.split()):
        words.append(Word(j, t, t + 200, w, 0.9))
        t += 210
    return [Segment(0, 0, t, TEXT, -0.1, 0.0, 1.0, words)]


def test_build_cues_and_merge_use_detector_but_text_is_unchanged() -> None:
    rules = SegmentationRules()
    fake = FakeDetector(["đối thủ", "trung tâm", "cấp cứu", "xuống thảm"])
    plain = build_cues(_segments(), rules)
    with_compounds = build_cues(_segments(), rules, compounds=fake)
    flat = lambda cues: " ".join(c.text.replace("\n", " ") for c in cues)  # noqa: E731
    assert flat(plain) == flat(with_compounds) == TEXT  # chỉ đổi chỗ xuống dòng, không đổi chữ
    assert [(c.start_ms, c.end_ms) for c in plain] == [(c.start_ms, c.end_ms) for c in with_compounds]
    assert fake.calls > 0
    svc = EditingService(clock=lambda: 1, compounds=fake)
    assert svc._compounds is fake


def test_detector_disables_itself_when_library_missing(monkeypatch) -> None:
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name.startswith("underthesea"):
            raise ImportError("không có")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    d = UndertheseaCompoundDetector()
    assert not d.available and d.glued_breaks(["đối", "thủ"]) == set()


def test_detector_survives_tokenizer_errors() -> None:
    def boom(text: str) -> list[str]:
        raise RuntimeError("lỗi mô hình")

    assert UndertheseaCompoundDetector(boom).glued_breaks(["đối", "thủ"]) == set()


def test_real_underthesea_offline_detects_known_compounds() -> None:
    pytest.importorskip("underthesea")
    d = UndertheseaCompoundDetector()
    words = "chuyển đến một trung tâm cấp cứu ở tỉnh Chiba. Theo Rizin, anh mất ý thức".split()
    glued = d.glued_breaks(words)
    assert words.index("tâm") in glued and words.index("cứu") in glued  # "trung tâm", "cấp cứu"
    assert words.index("thức") in glued  # "ý thức"
    assert words.index("Theo") not in glued
