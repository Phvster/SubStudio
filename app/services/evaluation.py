"""Đo chất lượng nhận dạng: WER (theo từ) và CER (theo ký tự) bằng khoảng cách Levenshtein tự cài.

Thuần Python, không phụ thuộc thư viện ngoài. Dùng cho scripts/measure.py và Chương 5.

Quy ước:
- Chuẩn hóa trước khi so (``normalize_for_wer``): NFC, chữ thường, dấu câu → khoảng trắng, gộp khoảng trắng.
  KHÔNG đổi chữ số ↔ chữ ("3" ≠ "ba") — bản chép chuẩn phải viết theo cách người nói đọc.
- CER tính trên chuỗi ký tự đã chuẩn hóa, BỎ khoảng trắng (chỉ đo sai chữ, không đo sai tách từ).
- Tỷ lệ = (S + D + I) / N, N = số đơn vị của bản tham chiếu; có thể > 1 khi chèn nhiều.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

_SPACES = re.compile(r"\s+")


def normalize_for_wer(text: str) -> str:
    """NFC, chữ thường, thay mọi dấu câu/ký hiệu bằng khoảng trắng, gộp khoảng trắng."""
    text = unicodedata.normalize("NFC", text).lower()
    chars = [" " if unicodedata.category(ch)[0] in ("P", "S") else ch for ch in text]
    return _SPACES.sub(" ", "".join(chars)).strip()


@dataclass(frozen=True)
class ErrorStats:
    """Kết quả so khớp: thay thế S, xóa D, chèn I trên N đơn vị tham chiếu."""

    substitutions: int
    deletions: int
    insertions: int
    reference_length: int

    @property
    def errors(self) -> int:
        return self.substitutions + self.deletions + self.insertions

    @property
    def hits(self) -> int:
        return self.reference_length - self.substitutions - self.deletions

    @property
    def rate(self) -> float:
        return self.errors / self.reference_length


class Op(Enum):
    MATCH = "="
    SUB = "S"
    DEL = "D"
    INS = "I"


@dataclass(frozen=True)
class AlignedPair:
    op: Op
    ref: str | None
    hyp: str | None


def _counts(ref: Sequence[str], hyp: Sequence[str]) -> ErrorStats:
    """DP Levenshtein lưu (chi phí, S, D, I) theo hàng — bộ nhớ O(len(hyp)), dùng được cho CER chuỗi dài.

    Khi bằng chi phí, ưu tiên: khớp/thay thế > xóa > chèn (giống jiwer/sclite).
    """
    if not ref:
        raise ValueError("Bản tham chiếu rỗng: không tính được tỷ lệ lỗi")
    prev = [(j, 0, 0, j) for j in range(len(hyp) + 1)]  # hàng 0: chèn j đơn vị
    for i in range(1, len(ref) + 1):
        cur = [(i, 0, i, 0)]  # cột 0: xóa i đơn vị
        r = ref[i - 1]
        for j in range(1, len(hyp) + 1):
            dc, ds, dd, di = prev[j - 1]
            diag = (dc, ds, dd, di) if r == hyp[j - 1] else (dc + 1, ds + 1, dd, di)
            uc, us, ud, ui = prev[j]
            up = (uc + 1, us, ud + 1, ui)  # xóa ref[i-1]
            lc, ls, ld, li = cur[j - 1]
            left = (lc + 1, ls, ld, li + 1)  # chèn hyp[j-1]
            best = diag
            if up[0] < best[0]:
                best = up
            if left[0] < best[0]:
                best = left
            cur.append(best)
        prev = cur
    _, s, d, ins = prev[-1]
    return ErrorStats(s, d, ins, len(ref))


def align(ref: Sequence[str], hyp: Sequence[str]) -> list[AlignedPair]:
    """Căn hàng đầy đủ (có truy vết) — dùng cho danh sách từ (ngắn); để liệt kê lỗi trong báo cáo."""
    n, m = len(ref), len(hyp)
    dist = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dist[i][0] = i
    for j in range(m + 1):
        dist[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            dist[i][j] = min(dist[i - 1][j - 1] + cost, dist[i - 1][j] + 1, dist[i][j - 1] + 1)
    pairs: list[AlignedPair] = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and dist[i][j] == dist[i - 1][j - 1] + (0 if ref[i - 1] == hyp[j - 1] else 1):
            op = Op.MATCH if ref[i - 1] == hyp[j - 1] else Op.SUB
            pairs.append(AlignedPair(op, ref[i - 1], hyp[j - 1]))
            i, j = i - 1, j - 1
        elif i > 0 and dist[i][j] == dist[i - 1][j] + 1:
            pairs.append(AlignedPair(Op.DEL, ref[i - 1], None))
            i -= 1
        else:
            pairs.append(AlignedPair(Op.INS, None, hyp[j - 1]))
            j -= 1
    pairs.reverse()
    return pairs


def wer(reference: str, hypothesis: str) -> ErrorStats:
    """Tỷ lệ lỗi theo từ (sau chuẩn hóa)."""
    return _counts(normalize_for_wer(reference).split(), normalize_for_wer(hypothesis).split())


def cer(reference: str, hypothesis: str) -> ErrorStats:
    """Tỷ lệ lỗi theo ký tự (sau chuẩn hóa, bỏ khoảng trắng)."""
    return _counts(list(normalize_for_wer(reference).replace(" ", "")),
                   list(normalize_for_wer(hypothesis).replace(" ", "")))  # fmt: skip


def word_errors(reference: str, hypothesis: str) -> list[AlignedPair]:
    """Các cặp từ sai (bỏ cặp khớp) — để in "tham chiếu → nhận dạng" trong báo cáo."""
    pairs = align(normalize_for_wer(reference).split(), normalize_for_wer(hypothesis).split())
    return [p for p in pairs if p.op is not Op.MATCH]
