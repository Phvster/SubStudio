"""Phát hiện điểm ngắt rơi vào GIỮA một từ ghép tiếng Việt ("đối | thủ") — Vòng 3, Phần D.

Dùng ``underthesea.word_tokenize`` (Apache-2.0; mô hình CRF nằm sẵn trong gói, chạy offline — đã thử với mạng bị chặn).
Thư viện chỉ được nạp ở lần dùng đầu (mất ~0,5 s). Không cài, hoặc lỗi khi chạy → tự tắt (trả tập rỗng), phân đoạn vẫn chạy
như trước. Chỉ dùng để TÍNH ĐIỂM PHẠT khi chọn chỗ ngắt dòng; không bao giờ đổi văn bản.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Sequence

logger = logging.getLogger(__name__)

Tokenizer = Callable[[str], list[str]]


def glued_breaks_from_tokens(words: Sequence[str], segmented: Sequence[str]) -> set[int]:
    """Từ danh sách từ ``words`` (cách nhau bằng dấu cách) và kết quả tách từ ``segmented`` của cùng văn bản,
    trả tập chỉ số k mà ngắt giữa ``words[k-1]`` và ``words[k]`` sẽ cắt đôi một từ ghép.

    So khớp theo vị trí ký tự nên không cần hai cách tách trùng số lượng (dấu câu bị tách riêng vẫn đúng).
    """
    text = " ".join(words)
    # vị trí ký tự của dấu cách đứng TRƯỚC words[k] → chỉ số k
    space_to_k: dict[int, int] = {}
    pos = 0
    for k, w in enumerate(words):
        if k:
            space_to_k[pos - 1] = k
        pos += len(w) + 1
    result: set[int] = set()
    cursor = 0
    for token in segmented:
        if not token:
            continue
        found = text.find(token, cursor)
        if found < 0:
            continue  # thư viện đổi chữ (hiếm) → bỏ qua từ này, không đoán
        end = found + len(token)
        if " " in token:
            for i in range(found, end):
                if text[i] == " " and i in space_to_k:
                    result.add(space_to_k[i])
        cursor = end
    return result


class UndertheseaCompoundDetector:
    """``glued_breaks(words) -> set[int]``; xem ``glued_breaks_from_tokens``."""

    def __init__(self, tokenizer: Tokenizer | None = None) -> None:
        self._tokenizer = tokenizer
        self._disabled = False
        self._lock = threading.Lock()  # phân đoạn chạy trong luồng nhận dạng, gộp/tách chạy ở luồng giao diện

    @property
    def available(self) -> bool:
        return self._get() is not None

    def _get(self) -> Tokenizer | None:
        if self._tokenizer is None and not self._disabled:
            try:
                from underthesea import word_tokenize  # nạp trễ: ~0,5 s
            except Exception:  # noqa: BLE001 — thiếu thư viện / lỗi nạp mô hình → tắt
                logger.warning("Không dùng được underthesea; ngắt dòng không xét từ ghép.", exc_info=True)
                self._disabled = True
                return None
            self._tokenizer = word_tokenize
        return self._tokenizer

    def glued_breaks(self, words: Sequence[str]) -> set[int]:
        if len(words) < 2:
            return set()
        with self._lock:
            tokenizer = self._get()
            if tokenizer is None:
                return set()
            try:
                segmented = tokenizer(" ".join(words))
            except Exception:  # noqa: BLE001
                logger.warning("Tách từ lỗi; bỏ qua cho dòng này.", exc_info=True)
                return set()
        return glued_breaks_from_tokens(words, segmented)
