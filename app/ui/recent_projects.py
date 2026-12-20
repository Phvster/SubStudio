"""Danh sách dự án gần đây: logic thuần + lưu bằng QSettings."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QSettings

RECENT_KEY = "recent_projects"
RECENT_LIMIT = 8


def _same_path(a: str, b: str) -> bool:
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


def normalize_list(value: object) -> list[str]:
    """QSettings trả về None, một chuỗi (khi danh sách có 1 phần tử) hoặc list — đưa về list[str]."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value else []
    if isinstance(value, (list, tuple)):
        return [str(v) for v in value if v]
    return []


def push_recent(items: list[str], path: str, limit: int = RECENT_LIMIT) -> list[str]:
    """Đưa ``path`` lên đầu, bỏ bản trùng (không phân biệt hoa thường trên Windows), giữ tối đa ``limit``."""
    rest = [p for p in items if not _same_path(p, path)]
    return [path, *rest][:limit]


def remove_recent(items: list[str], path: str) -> list[str]:
    return [p for p in items if not _same_path(p, path)]


class RecentProjects:
    """Bọc QSettings cho danh sách dự án gần đây."""

    def __init__(self, settings: QSettings) -> None:
        self._settings = settings

    def items(self) -> list[str]:
        return normalize_list(self._settings.value(RECENT_KEY))

    def add(self, folder: Path) -> None:
        self._save(push_recent(self.items(), str(folder)))

    def remove(self, folder: str) -> None:
        self._save(remove_recent(self.items(), folder))

    def clear(self) -> None:
        self._save([])

    def _save(self, items: list[str]) -> None:
        self._settings.setValue(RECENT_KEY, items)
        self._settings.sync()
