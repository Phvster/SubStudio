"""Tìm và thay thế trong nội dung phụ đề (v1.1, A3 — FR-18). Thuần Python, so khớp trên văn bản NFC.

* Không phân biệt hoa thường mặc định (``re.IGNORECASE`` xử lý cả chữ có dấu: "Đ" ↔ "đ").
* "Khớp nguyên từ": hai bên không phải chữ/số (``\\w`` Unicode) — "an" không khớp trong "bàn" hay "an toàn" thì khớp.
* Chuỗi thay thế là chữ thường, không hiểu ``\\1``/``\\n`` kiểu biểu thức chính quy.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.models import Cue


@dataclass(frozen=True)
class SearchOptions:
    case_sensitive: bool = False
    whole_word: bool = False


@dataclass(frozen=True)
class TextMatch:
    cue_id: int | None
    start: int  # vị trí ký tự trong ``cue.text`` (NFC)
    end: int


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def compile_pattern(query: str, options: SearchOptions) -> re.Pattern[str] | None:
    query = nfc(query)
    if not query:
        return None
    body = re.escape(query)
    if options.whole_word:
        body = rf"(?<!\w){body}(?!\w)"
    return re.compile(body, 0 if options.case_sensitive else re.IGNORECASE)


def find_matches(cues: Sequence[Cue], query: str, options: SearchOptions) -> list[TextMatch]:
    """Mọi chỗ khớp, theo thứ tự các cue được truyền vào (thứ tự bảng) rồi theo vị trí trong cue."""
    pattern = compile_pattern(query, options)
    if pattern is None:
        return []
    return [TextMatch(c.id, m.start(), m.end()) for c in cues for m in pattern.finditer(nfc(c.text))]


def replace_all_in_text(text: str, query: str, replacement: str, options: SearchOptions) -> tuple[str, int]:
    pattern = compile_pattern(query, options)
    if pattern is None:
        return text, 0
    repl = nfc(replacement)
    return pattern.subn(lambda _m: repl, nfc(text))


def replace_at(text: str, start: int, end: int, replacement: str) -> str:
    text = nfc(text)
    return text[:start] + nfc(replacement) + text[end:]


def next_match_index(count: int, current: int | None, forward: bool) -> int | None:
    """Chỉ số kết quả kế tiếp/trước, vòng lại từ đầu/cuối."""
    if count == 0:
        return None
    if current is None:
        return 0 if forward else count - 1
    return (current + (1 if forward else -1)) % count
