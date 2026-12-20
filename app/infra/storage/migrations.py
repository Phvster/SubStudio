"""Nâng cấp lược đồ CSDL dự án theo ``PRAGMA user_version``.

Mỗi bước ``vN → vN+1`` chạy trong MỘT giao dịch (lỗi → ROLLBACK, tệp giữ nguyên phiên bản cũ). Trước khi nâng cấp,
tệp gốc được sao lưu thành ``project.db.v<N>.bak`` (API backup của SQLite) để người dùng quay lại được.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

logger = logging.getLogger(__name__)

# Khóa = phiên bản ĐÍCH. Kết quả phải tương đương schema.sql (test so sánh cột, khóa ngoại, chỉ mục).
MIGRATIONS: dict[int, str] = {
    2: """
CREATE TABLE vocabulary_term (
    id          INTEGER PRIMARY KEY,
    project_id  INTEGER NOT NULL REFERENCES project (id) ON DELETE CASCADE,
    position    INTEGER NOT NULL CHECK (position >= 0),
    term        TEXT    NOT NULL CHECK (length(term) > 0),
    UNIQUE (project_id, position)
);
""",
    3: """
ALTER TABLE cue ADD COLUMN edited_at INTEGER;
CREATE TABLE edit_log (
    id          INTEGER PRIMARY KEY,
    project_id  INTEGER NOT NULL REFERENCES project (id) ON DELETE CASCADE,
    at_ms       INTEGER NOT NULL,
    action      TEXT    NOT NULL CHECK (action IN ('do', 'undo', 'redo')),
    command     TEXT    NOT NULL,
    cue_count   INTEGER NOT NULL CHECK (cue_count >= 0)
);
""",
}


def backup_path(db_path: Path, version: int) -> Path:
    return db_path.with_name(f"{db_path.name}.v{version}.bak")


def migrate(conn: sqlite3.Connection, db_path: Path, current: int, target: int) -> int:
    """Nâng ``conn`` (autocommit, ``isolation_level=None``) từ ``current`` lên ``target``. Trả về phiên bản mới."""
    if current >= target:
        return current
    backup = backup_path(db_path, current)
    if not backup.exists():
        dest = sqlite3.connect(str(backup))
        try:
            conn.backup(dest)
        finally:
            dest.close()
        logger.info("Đã sao lưu dự án trước khi nâng cấp lược đồ: %s", backup)
    for version in range(current + 1, target + 1):
        sql = MIGRATIONS[version]
        try:
            conn.execute("BEGIN IMMEDIATE")
            for statement in (s.strip() for s in sql.split(";")):
                if statement:
                    conn.execute(statement)
            conn.execute("UPDATE project SET schema_version = ?", (version,))
            conn.execute(f"PRAGMA user_version = {version}")  # PRAGMA này tham gia giao dịch
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
        logger.info("Đã nâng lược đồ %s lên v%d", db_path, version)
    return target
