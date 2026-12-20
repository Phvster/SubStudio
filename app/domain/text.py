"""Chuẩn hóa văn bản (thuần Python, không phụ thuộc ngoài)."""

from __future__ import annotations

import re
import unicodedata

_WHITESPACE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    """Chuẩn hóa Unicode NFC, gộp mọi chuỗi khoảng trắng thành một dấu cách, bỏ khoảng trắng hai đầu."""
    return _WHITESPACE.sub(" ", unicodedata.normalize("NFC", text)).strip()
