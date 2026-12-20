"""Kiểm tra ràng buộc kiến trúc 4 lớp bằng cách đọc câu lệnh import (AST)."""

import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parent.parent / "app"

DOMAIN_FORBIDDEN = {"PySide6", "sqlite3", "subprocess", "faster_whisper", "ctranslate2", "app.infra", "app.services", "app.ui"}
SERVICES_FORBIDDEN = {"PySide6", "app.ui"}
INFRA_FORBIDDEN = {"PySide6", "app.services", "app.ui"}
# UI chỉ đi qua services (CLAUDE.md): không import infra, không import nơi lắp ráp, không tự gọi sqlite/ffmpeg/ASR.
UI_FORBIDDEN = {"app.infra", "app.bootstrap", "sqlite3", "subprocess", "faster_whisper"}


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module)
    return names


def _violations(layer: str, forbidden: set[str]) -> list[str]:
    found = []
    for py in (APP / layer).rglob("*.py"):
        for name in _imports(py):
            if any(name == f or name.startswith(f + ".") for f in forbidden):
                found.append(f"{py.relative_to(APP)} imports {name}")
    return found


@pytest.mark.parametrize(
    ("layer", "forbidden"),
    [("domain", DOMAIN_FORBIDDEN), ("services", SERVICES_FORBIDDEN), ("infra", INFRA_FORBIDDEN), ("ui", UI_FORBIDDEN)],
)
def test_layer_dependencies(layer: str, forbidden: set[str]) -> None:
    assert _violations(layer, forbidden) == []
