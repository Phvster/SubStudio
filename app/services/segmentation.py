"""Phân đoạn phụ đề: gom Word (kết quả AI) thành Cue theo SegmentationRules.

Thuần Python, không phụ thuộc Qt/sqlite — test được độc lập.

Thuật toán tham lam, ba bước:
1. Gom từ (word) thành nhóm. Trước khi thêm một từ vào nhóm, ``_should_break`` quyết định có ngắt không:
   (1) không còn xếp vừa ``max_lines`` dòng × ``max_chars_per_line`` ký tự; (2) khoảng lặng ≥ ``pause_ms``;
   (3) vượt ``max_duration_ms``; (4) từ trước kết thúc câu và nhóm đã đủ ``min_duration_ms``.
   Với (1) và (3) (ngắt "bắt buộc"), chấm điểm mọi điểm ngắt ứng viên (``_best_forced_cut``): thưởng sau dấu câu
   và trước liên từ/giới từ; phạt nếu phần còn lại tới hết câu quá ngắn (cue mồ côi như "thuật khẩn cấp.").
2. Ngắt dòng: tối đa ``max_lines`` dòng, ưu tiên dòng dưới dài hơn (hình kim tự tháp) và ngắt sau dấu câu.
3. Chỉnh thời gian: kéo dài tới ``min_duration_ms`` nếu còn chỗ, giữ ``min_gap_ms`` với cue sau,
   không chồng lấn, không vượt thời lượng video.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from app.domain.models import Cue, CueSource, Segment, SegmentationRules

LOW_PROBABILITY = 0.5  # ngưỡng tạm cho needs_review (chỉnh ở Vòng 3)

_SENTENCE_END = (".", "?", "!", "…", "。", "？", "！")
_CLAUSE_END = (",", ";", ":", "，", "、")
_TRAILING_CLOSERS = "\"'”’)]»"


@dataclass(frozen=True)
class _Token:
    """Một từ kèm chỉ số segment chứa nó."""

    text: str
    start_ms: int
    end_ms: int
    probability: float
    segment_idx: int


class _Break(Enum):
    NONE = 0
    CHARS = 1  # (1) không xếp vừa số dòng/ký tự
    PAUSE = 2  # (2) khoảng lặng
    DURATION = 3  # (3) quá dài
    SENTENCE = 4  # (4) hết câu


def _strip_closers(text: str) -> str:
    return text.rstrip(_TRAILING_CLOSERS)


def _ends_sentence(text: str) -> bool:
    return _strip_closers(text).endswith(_SENTENCE_END)


def _ends_clause(text: str) -> bool:
    return _strip_closers(text).endswith(_CLAUSE_END)


# ---------------------------------------------------------------- bước 0: trải phẳng từ


def _glue_flags(seg_text: str, words: Sequence[str]) -> list[bool]:
    """``True`` nếu từ thứ i viết dính vào từ trước trong văn bản segment (``both`` + ``-European``).

    Word đã được chuẩn hóa nên mất dấu cách đầu; dò lại vị trí từng từ trong ``seg.text`` để biết.
    Không dò được thì coi như có dấu cách.
    """
    flags: list[bool] = []
    pos = 0
    prev_end: int | None = None
    for w in words:
        j = seg_text.find(w, pos)
        if j < 0:
            flags.append(False)
            prev_end = None
            continue
        flags.append(prev_end is not None and j == prev_end)
        pos = prev_end = j + len(w)
    return flags


def _tokens_from_segment(seg: Segment) -> list[_Token]:
    if seg.words:
        words = [w for w in seg.words if w.text]
        tokens: list[_Token] = []
        for w, glued in zip(words, _glue_flags(seg.text, [w.text for w in words]), strict=True):
            if glued and tokens:  # ghép thành một đơn vị: không bao giờ ngắt cue/dòng giữa hai phần
                prev = tokens[-1]
                tokens[-1] = _Token(
                    prev.text + w.text, prev.start_ms, max(prev.end_ms, w.end_ms),
                    min(prev.probability, w.probability), prev.segment_idx,
                )  # fmt: skip
            else:
                tokens.append(_Token(w.text, w.start_ms, w.end_ms, w.probability, seg.idx))
        return tokens
    # Dự phòng khi segment không có word timestamps: chia đều thời gian theo độ dài chữ.
    parts = seg.text.split()
    if not parts:
        return []
    total_chars = sum(len(p) for p in parts)
    span = seg.end_ms - seg.start_ms
    tokens = []
    acc = 0
    for p in parts:
        t0 = seg.start_ms + span * acc // total_chars
        acc += len(p)
        t1 = seg.start_ms + span * acc // total_chars
        tokens.append(_Token(p, t0, t1, 1.0, seg.idx))
    return tokens


# ---------------------------------------------------------------- bước 1: gom nhóm


def _count_lines(words: Sequence[str], max_chars: int) -> int:
    """Số dòng tối thiểu khi xếp tham lam (tối ưu cho bài toán số dòng). Từ dài hơn max_chars chiếm riêng 1 dòng."""
    lines, current = 0, 0
    for w in words:
        if current == 0:
            lines, current = lines + 1, len(w)
        elif current + 1 + len(w) <= max_chars:
            current += 1 + len(w)
        else:
            lines, current = lines + 1, len(w)
    return lines


def _fits(words: Sequence[str], rules: SegmentationRules) -> bool:
    return _count_lines(words, rules.max_chars_per_line) <= rules.max_lines


def _should_break(group: Sequence[_Token], token: _Token, rules: SegmentationRules) -> _Break:
    """Có nên ngắt cue trước ``token`` không (``group`` khác rỗng)."""
    last = group[-1]
    if not _fits([t.text for t in group] + [token.text], rules):
        return _Break.CHARS
    if token.start_ms - last.end_ms >= rules.pause_ms:
        return _Break.PAUSE
    if token.end_ms - group[0].start_ms > rules.max_duration_ms:
        return _Break.DURATION
    if _ends_sentence(last.text) and last.end_ms - group[0].start_ms >= rules.min_duration_ms:
        return _Break.SENTENCE
    return _Break.NONE


# Từ thường đứng ĐẦU một cụm (liên từ, giới từ): ngắt ngay TRƯỚC chúng đọc tự nhiên hơn.
# Không đưa "đến, từ, sau, trước, theo, ra, vào" vì tiếng Việt hay dùng chúng làm bổ ngữ cho động từ ("chuyển đến").
_BREAK_BEFORE = frozenset(
    "và nhưng hoặc hay thì mà khi để của ở tại với cho rằng nên vì do lúc nếu tuy "
    "and but or so because when while with to of in on at for from that which who if as".split()
)

# Trọng số chấm điểm điểm ngắt (điểm càng thấp càng tốt).
_W_AFTER_SENTENCE = -10.0  # ngắt ngay sau dấu kết câu
_W_AFTER_CLAUSE = -6.0  # ngắt sau dấu phẩy/chấm phẩy/hai chấm
_W_BEFORE_FUNCTION_WORD = -3.0  # ngắt trước "và", "ở", "and"…
_W_ORPHAN_TAIL = 8.0  # phần còn lại tới hết câu quá ngắn → sẽ thành cue mồ côi
_W_TIGHT_GAP = 2.0  # khoảng lặng tại điểm ngắt nhỏ hơn hẳn trung bình của nhóm
_W_WIDE_GAP = -2.0  # khoảng lặng tại điểm ngắt lớn hơn hẳn trung bình
_W_PER_WORD_MOVED = 0.3  # mỗi từ bị đẩy sang cue sau (ưu tiên cue đầy hơn khi các yếu tố khác ngang nhau)
_ORPHAN_MAX_WORDS = 2
_ORPHAN_MAX_CHARS = 15
_TAIL_LOOKAHEAD = 12  # chỉ dò dấu kết câu trong 12 từ tới
_MIN_HEAD_SHARE = 0.4  # phần đầu (cue được chốt) phải chiếm ≥ 40 % số ký tự của nhóm


def _tail_to_sentence_end(tokens: Sequence[_Token], start: int) -> tuple[int, int] | None:
    """Số từ và số ký tự từ ``tokens[start]`` tới hết câu (kể cả từ có dấu kết câu).

    None nếu không thấy dấu kết câu trong ``_TAIL_LOOKAHEAD`` từ (coi như phần còn lại đủ dài).
    """
    words, chars = 0, -1
    for t in tokens[start : start + _TAIL_LOOKAHEAD]:
        words, chars = words + 1, chars + 1 + len(t.text)
        if _ends_sentence(t.text):
            return words, chars
    return None


def _score_cut(tokens: Sequence[_Token], group: Sequence[int], k: int, mean_gap: float) -> float:
    """Điểm của việc chốt ``group[:k]`` thành một cue; phần ``group[k:]`` (và từ đang xét) sang cue sau."""
    prev = tokens[group[k - 1]]
    nxt_idx = group[k] if k < len(group) else group[-1] + 1
    score = _W_PER_WORD_MOVED * (len(group) - k)
    if _ends_sentence(prev.text):
        score += _W_AFTER_SENTENCE
    elif _ends_clause(prev.text):
        score += _W_AFTER_CLAUSE
    if nxt_idx < len(tokens):
        nxt = tokens[nxt_idx]
        if _strip_closers(nxt.text).lower().strip("\"'“‘(") in _BREAK_BEFORE:
            score += _W_BEFORE_FUNCTION_WORD
        if not _ends_sentence(prev.text):
            tail = _tail_to_sentence_end(tokens, nxt_idx)
            if tail is not None and (tail[0] <= _ORPHAN_MAX_WORDS or tail[1] <= _ORPHAN_MAX_CHARS):
                score += _W_ORPHAN_TAIL
        gap = nxt.start_ms - prev.end_ms
        if mean_gap > 0 and gap < 0.5 * mean_gap:
            score += _W_TIGHT_GAP
        elif gap > max(2 * mean_gap, 100):
            score += _W_WIDE_GAP
    return score


def _best_forced_cut(tokens: Sequence[_Token], group: Sequence[int]) -> int:
    """Chọn điểm ngắt khi buộc phải ngắt (đầy ký tự/thời lượng). Trả về k: chốt ``group[:k]``.

    Ứng viên: mọi k mà phần đầu chiếm ≥ 40 % số ký tự của nhóm (k = len(group) là ngắt ngay trước từ đang xét).
    Bằng điểm → chọn k lớn hơn (cue đầy hơn).
    """
    lengths = [len(tokens[i].text) + 1 for i in group]
    total = sum(lengths)
    gaps = [tokens[b].start_ms - tokens[a].end_ms for a, b in zip(group, group[1:])]
    mean_gap = sum(max(g, 0) for g in gaps) / len(gaps) if gaps else 0.0
    best_k, best_score = len(group), math.inf
    head = 0
    for k in range(1, len(group) + 1):
        head += lengths[k - 1]
        if head < _MIN_HEAD_SHARE * total and k < len(group):
            continue
        score = _score_cut(tokens, group, k, mean_gap)
        if score <= best_score:
            best_k, best_score = k, score
    return best_k


def _group_tokens(tokens: Sequence[_Token], rules: SegmentationRules) -> list[list[_Token]]:
    groups: list[list[int]] = []
    group: list[int] = []  # chỉ số trong ``tokens``
    for ti, token in enumerate(tokens):
        while group:
            reason = _should_break([tokens[i] for i in group], token, rules)
            if reason is _Break.NONE:
                break
            k = _best_forced_cut(tokens, group) if reason in (_Break.CHARS, _Break.DURATION) else len(group)
            groups.append(group[:k])
            group = group[k:]  # xét lại phần còn lại với từ hiện tại
        group.append(ti)
    if group:
        groups.append(group)
    return [[tokens[i] for i in g] for g in groups]


# ---------------------------------------------------------------- bước 2: ngắt dòng

# Phạt khi điểm ngắt dòng cắt đôi một từ ghép ("đối | thủ"); lớn hơn lệch độ dài do dời ngắt sang một âm tiết bên cạnh
# (~2×(3–5 ký tự)), nhỏ hơn thưởng ngắt sau dấu câu (12) cộng lệch nhỏ — Vòng 3, Phần D.
COMPOUND_PENALTY = 10


class ICompoundDetector(Protocol):
    def glued_breaks(self, words: Sequence[str]) -> set[int]:
        """Các chỉ số k mà ngắt giữa ``words[k-1]`` và ``words[k]`` sẽ cắt đôi một từ ghép."""
        ...



def wrap_lines(
    words: Sequence[str], max_chars: int, max_lines: int, compounds: ICompoundDetector | None = None
) -> list[str]:
    """Ngắt danh sách từ thành tối đa ``max_lines`` dòng.

    Một dòng nếu vừa. Hai dòng: chọn điểm ngắt sao cho cả hai dòng ≤ max_chars, cân đối, ưu tiên dòng dưới
    dài hơn và ngắt sau dấu câu, tránh cắt đôi từ ghép (nếu có ``compounds``). Nhiều hơn hai dòng: xếp tham lam.
    """
    words = [w for w in words if w]
    if not words:
        return [""]
    one_line = " ".join(words)
    if len(one_line) <= max_chars or max_lines == 1 or len(words) == 1:
        return [one_line]
    if max_lines > 2:
        return _wrap_greedy(words, max_chars)

    glued = compounds.glued_breaks(words) if compounds is not None else set()
    best: tuple[float, int] | None = None
    for k in range(1, len(words)):
        top, bottom = " ".join(words[:k]), " ".join(words[k:])
        overflow = max(len(top) - max_chars, 0) + max(len(bottom) - max_chars, 0)
        score = overflow * 1000 + abs(len(top) - len(bottom))
        if len(top) > len(bottom):
            score += 4  # ưu tiên dòng dưới dài hơn
        if _ends_sentence(words[k - 1]) or _ends_clause(words[k - 1]):
            score -= 12  # ưu tiên ngắt sau dấu câu trừ khi hai dòng lệch quá nhiều
        if k in glued:
            score += COMPOUND_PENALTY
        if best is None or score < best[0]:
            best = (score, k)
    assert best is not None
    k = best[1]
    return [" ".join(words[:k]), " ".join(words[k:])]


def _wrap_greedy(words: Sequence[str], max_chars: int) -> list[str]:
    lines: list[list[str]] = []
    for w in words:
        if lines and len(" ".join(lines[-1] + [w])) <= max_chars:
            lines[-1].append(w)
        else:
            lines.append([w])
    return [" ".join(line) for line in lines]


# ---------------------------------------------------------------- bước 3: thời gian


def _adjust_timing(
    spans: list[tuple[int, int]], rules: SegmentationRules, media_duration_ms: int | None
) -> list[tuple[int, int]]:
    """Ưu tiên: không chồng lấn > giữ min_gap > kéo dài tới min_duration. Luôn bảo đảm end > start."""
    limit_media = media_duration_ms if media_duration_ms and media_duration_ms > 0 else math.inf
    out: list[list[int]] = []
    # Lượt 1: start tăng dần, không chồng lấn với cue trước, end > start, trong thời lượng video.
    for start, end in spans:
        if out:
            start = max(start, out[-1][1])
        if limit_media is not math.inf:
            start = min(start, int(limit_media) - 1)
            end = min(end, int(limit_media))
        end = max(end, start + 1)
        out.append([start, end])
    # Lượt 2: kéo dài tới min_duration trong giới hạn min_gap; rút ngắn nếu khoảng cách < min_gap.
    for i, (start, end) in enumerate(out):
        hard = out[i + 1][0] if i + 1 < len(out) else limit_media
        soft = hard - rules.min_gap_ms if i + 1 < len(out) else limit_media
        target = max(end, start + rules.min_duration_ms)
        new_end = min(target, soft)
        if new_end <= start:  # không giữ được min_gap mà vẫn có thời lượng dương → chỉ bảo đảm không chồng lấn
            new_end = min(max(end, start + 1), hard)
        out[i][1] = int(new_end)
    return [(s, e) for s, e in out]


# ---------------------------------------------------------------- hàm chính


def build_cues(
    segments: Sequence[Segment],
    rules: SegmentationRules,
    media_duration_ms: int | None = None,
    segment_ids: Mapping[int, int] | None = None,
    low_probability: float = LOW_PROBABILITY,
    compounds: ICompoundDetector | None = None,
) -> list[Cue]:
    """Tạo danh sách Cue từ các Segment của AI. Không sửa ``segments`` (quy ước 3).

    ``segment_ids``: ánh xạ ``Segment.idx`` → id trong CSDL. Thiếu thì ``Cue.segment_id`` mang ``Segment.idx``.
    ``Cue.segment_id`` là segment chứa từ ĐẦU TIÊN của cue (quyết định 5).
    """
    tokens = [t for seg in sorted(segments, key=lambda s: (s.start_ms, s.idx)) for t in _tokens_from_segment(seg)]
    groups = _group_tokens(tokens, rules)
    spans = _adjust_timing([(g[0].start_ms, g[-1].end_ms) for g in groups], rules, media_duration_ms)

    cues: list[Cue] = []
    for group, (start, end) in zip(groups, spans, strict=True):
        first_seg = group[0].segment_idx
        lines = wrap_lines([t.text for t in group], rules.max_chars_per_line, rules.max_lines, compounds)
        cues.append(
            Cue(
                id=None,
                start_ms=start,
                end_ms=end,
                text="\n".join(lines),
                source=CueSource.AI,
                segment_id=segment_ids.get(first_seg, first_seg) if segment_ids else first_seg,
                needs_review=any(t.probability < low_probability for t in group),
            )
        )
    return cues


def count_violations(cues: Sequence[Cue], rules: SegmentationRules) -> dict[str, int]:
    """Đếm cue vi phạm từng quy tắc — chỉ để ĐO (trước/sau phân đoạn), chưa phải ValidationService (Vòng 3)."""
    result = {
        "line_too_long": 0,
        "too_many_lines": 0,
        "too_short": 0,
        "too_long": 0,
        "gap_too_small": 0,
        "overlap": 0,
        "cps_high": 0,
        "any": 0,
    }
    ordered = sorted(cues, key=lambda c: c.start_ms)
    for i, cue in enumerate(ordered):
        flags = {
            "line_too_long": any(len(line) > rules.max_chars_per_line for line in cue.lines),
            "too_many_lines": len(cue.lines) > rules.max_lines,
            "too_short": cue.duration_ms < rules.min_duration_ms,
            "too_long": cue.duration_ms > rules.max_duration_ms,
            "cps_high": cue.cps > rules.max_cps,
            "overlap": False,
            "gap_too_small": False,
        }
        if i + 1 < len(ordered):
            gap = ordered[i + 1].start_ms - cue.end_ms
            flags["overlap"] = gap < 0
            flags["gap_too_small"] = 0 <= gap < rules.min_gap_ms
        for key, hit in flags.items():
            result[key] += int(hit)
        # cps_high chỉ để tham khảo ở Vòng 1 (quyết định 8), không tính vào "any".
        result["any"] += int(any(hit for key, hit in flags.items() if key != "cps_high"))
    return result
