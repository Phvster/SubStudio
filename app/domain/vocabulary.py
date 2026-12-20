"""Từ điển dự án: tên riêng / thuật ngữ người dùng nhập để gợi ý cho bộ nhận dạng (Vòng 2, A3).

Logic thuần (không Qt/sqlite): tách chuỗi người dùng gõ thành danh sách mục, chuẩn hóa, bỏ trùng; dựng chuỗi gợi ý
cho faster-whisper.

Cách faster-whisper 1.2.1 dùng hai tham số (đọc ``WhisperModel.generate_segments``/``get_prompt``):

* ``hotwords`` được chèn vào phần prompt của MỌI cửa sổ 30 s (bị cắt ở ``max_length // 2`` = 224 token) → có tác dụng
  suốt video.
* ``initial_prompt`` chỉ đứng đầu ngữ cảnh "văn bản trước đó": cửa sổ sau đẩy nó ra (giữ 223 token cuối) và bị bỏ
  khi giải mã phải tăng nhiệt độ (``prompt_reset_on_temperature``) → chủ yếu ảnh hưởng các cửa sổ đầu.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum

from app.domain.text import normalize_text

MAX_TERM_CHARS = 60
# ~224 token tối đa cho hotwords; tiếng Việt/tên Nhật trung bình 2–4 ký tự/token → giữ chuỗi gợi ý ≤ 400 ký tự
# để không bị faster-whisper cắt mất mục ở cuối.
MAX_HINT_CHARS = 400

_SEPARATORS = re.compile(r"[,;\n\r\t]+")


class HintMode(StrEnum):
    """Cách truyền từ điển cho bộ nhận dạng."""

    NONE = "none"
    PROMPT = "prompt"  # chỉ initial_prompt
    HOTWORDS = "hotwords"  # chỉ hotwords
    BOTH = "both"


@dataclass(frozen=True)
class VocabularyHints:
    initial_prompt: str | None
    hotwords: str | None
    used_terms: tuple[str, ...]
    dropped_terms: tuple[str, ...]


def parse_terms(raw: str | Iterable[str]) -> list[str]:
    """Tách và chuẩn hóa: phân cách bằng dấu phẩy, chấm phẩy hoặc xuống dòng; NFC; gộp khoảng trắng;
    bỏ mục rỗng; bỏ trùng không phân biệt hoa thường (giữ lần xuất hiện đầu, giữ thứ tự).

    Mục dài hơn ``MAX_TERM_CHARS`` → ``ValueError`` (thường là người dùng dán nhầm cả đoạn văn).
    """
    pieces = _SEPARATORS.split(raw) if isinstance(raw, str) else [p for item in raw for p in _SEPARATORS.split(item)]
    terms: list[str] = []
    seen: set[str] = set()
    for piece in pieces:
        term = normalize_text(piece).strip(" .")
        if not term:
            continue
        if len(term) > MAX_TERM_CHARS:
            raise ValueError(f"Mục quá dài (>{MAX_TERM_CHARS} ký tự): {term[:30]}…")
        key = term.casefold()
        if key not in seen:
            seen.add(key)
            terms.append(term)
    return terms


def format_terms(terms: Sequence[str]) -> str:
    """Hiển thị lại để sửa: mỗi mục một dòng."""
    return "\n".join(terms)


def build_hints(terms: Sequence[str], mode: HintMode = HintMode.BOTH) -> VocabularyHints:
    """Dựng chuỗi gợi ý ``"Rizin, Sekihara, Hamada"`` (≤ ``MAX_HINT_CHARS``; mục không vừa bị bỏ, ghi lại)."""
    used: list[str] = []
    dropped: list[str] = []
    length = 0
    for term in terms:
        extra = len(term) + (2 if used else 0)
        if length + extra <= MAX_HINT_CHARS:
            used.append(term)
            length += extra
        else:
            dropped.append(term)
    text = ", ".join(used) or None
    prompt = f"{text}." if text and mode in (HintMode.PROMPT, HintMode.BOTH) else None
    hotwords = text if text and mode in (HintMode.HOTWORDS, HintMode.BOTH) else None
    return VocabularyHints(prompt, hotwords, tuple(used), tuple(dropped))
