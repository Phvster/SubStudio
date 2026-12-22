"""Kho lưu trữ dự án trên SQLite (một tệp project.db cho mỗi dự án)."""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from types import TracebackType

from app.domain.errors import AppError
from app.domain.models import (
    Cue,
    CueSource,
    MediaFile,
    Project,
    ProjectSummary,
    RunStatus,
    Segment,
    SegmentationRules,
    TranscriptionRun,
    Word,
)

from app.infra.runtime import resource_path
from app.infra.storage.migrations import migrate

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 3  # v2 (Vòng 2): vocabulary_term · v3 (Vòng 2): cue.edited_at, edit_log
_SCHEMA_FILE = resource_path("app", "infra", "storage", "schema.sql")  # sys._MEIPASS khi chạy bản đóng gói

_NOT_A_PROJECT = "Tệp này không phải tệp dự án SubStudio hoặc đã bị hỏng."


class SqliteProjectRepository:
    """Cài đặt ``IProjectRepository``.

    Kết nối dùng được từ luồng worker (``check_same_thread=False``); mọi thao tác được khóa bằng ``RLock``.
    Giao dịch quản lý tường minh (``BEGIN IMMEDIATE`` … ``COMMIT``/``ROLLBACK``).
    """

    def __init__(self, conn: sqlite3.Connection, db_path: Path) -> None:
        self._conn = conn
        self._db_path = db_path
        self._lock = threading.RLock()
        self._project_id = self._load_project_id()

    # ------------------------------------------------------------ mở / tạo

    @staticmethod
    def _connect(db_path: Path) -> sqlite3.Connection:
        conn = sqlite3.connect(str(db_path), isolation_level=None, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @classmethod
    def create(cls, db_path: Path, project: Project, media: MediaFile | None = None) -> SqliteProjectRepository:
        """Tạo tệp CSDL mới, ghi dự án (và video nếu có) trong MỘT giao dịch. Tệp đã tồn tại → AppError."""
        db_path = Path(db_path)
        if db_path.exists():
            raise AppError("Thư mục này đã chứa một dự án.", detail=f"{db_path} đã tồn tại")
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = cls._connect(db_path)
        try:
            conn.executescript("BEGIN;\n" + _SCHEMA_FILE.read_text(encoding="utf-8") + "\nCOMMIT;")
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            r = project.rules
            conn.execute("BEGIN")
            cur = conn.execute(
                """INSERT INTO project (name, created_at, updated_at, schema_version, max_chars_per_line, max_lines,
                       min_duration_ms, max_duration_ms, max_cps, min_gap_ms, pause_ms)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (project.name, project.created_at, project.updated_at, SCHEMA_VERSION, r.max_chars_per_line,
                 r.max_lines, r.min_duration_ms, r.max_duration_ms, r.max_cps, r.min_gap_ms, r.pause_ms),
            )  # fmt: skip
            if media is not None:
                cls._insert_media(conn, int(cur.lastrowid or 0), media)
            conn.execute("COMMIT")
        except Exception:
            conn.close()
            db_path.unlink(missing_ok=True)
            raise
        logger.info("Đã tạo dự án %r tại %s", project.name, db_path)
        return cls(conn, db_path)

    @classmethod
    def open(cls, db_path: Path) -> SqliteProjectRepository:
        """Mở dự án có sẵn; kiểm tra phiên bản lược đồ; run còn ``running`` (app bị tắt ngang) → ``failed``."""
        db_path = Path(db_path)
        if not db_path.is_file():
            raise AppError(f"Không tìm thấy tệp dự án: {db_path}", detail="db_path.is_file() == False")
        try:
            conn = cls._connect(db_path)
            version = conn.execute("PRAGMA user_version").fetchone()[0]
        except sqlite3.DatabaseError as exc:
            raise AppError(_NOT_A_PROJECT, detail=repr(exc)) from exc
        if version > SCHEMA_VERSION:
            conn.close()
            raise AppError(
                "Dự án được tạo bởi phiên bản SubStudio mới hơn. Hãy cập nhật ứng dụng.",
                detail=f"user_version={version} > {SCHEMA_VERSION}",
            )
        if version < 1:
            conn.close()
            raise AppError(_NOT_A_PROJECT, detail=f"user_version={version}")
        if version < SCHEMA_VERSION:
            try:
                migrate(conn, db_path, version, SCHEMA_VERSION)
            except (sqlite3.DatabaseError, OSError) as exc:
                conn.close()
                raise AppError(
                    "Không nâng cấp được dự án lên phiên bản mới. Dự án vẫn giữ nguyên như cũ.",
                    detail=f"migrate v{version}->v{SCHEMA_VERSION}: {exc!r}",
                ) from exc
        try:
            repo = cls(conn, db_path)
        except (sqlite3.DatabaseError, AppError):
            conn.close()
            raise
        repo._fail_stale_runs()
        return repo

    def _load_project_id(self) -> int:
        try:
            row = self._conn.execute("SELECT id FROM project ORDER BY id LIMIT 1").fetchone()
        except sqlite3.DatabaseError as exc:
            raise AppError(_NOT_A_PROJECT, detail=repr(exc)) from exc
        if row is None:
            raise AppError(_NOT_A_PROJECT, detail="bảng project rỗng")
        return int(row["id"])

    def _fail_stale_runs(self) -> None:
        with self._tx() as c:
            n = c.execute("UPDATE transcription_run SET status = 'failed' WHERE status = 'running'").rowcount
        if n:
            logger.warning("Đánh dấu %d run 'running' còn sót (ứng dụng bị tắt ngang) thành 'failed'", n)

    @property
    def db_path(self) -> Path:
        return self._db_path

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def __enter__(self) -> SqliteProjectRepository:
        return self

    def __exit__(self, et: type[BaseException] | None, ev: BaseException | None, tb: TracebackType | None) -> None:
        self.close()

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        """Một giao dịch: lỗi bất kỳ → ROLLBACK toàn bộ."""
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                yield self._conn
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise
            self._conn.execute("COMMIT")

    # ------------------------------------------------------------ project

    def get_project(self) -> Project:
        with self._lock:
            r = self._conn.execute("SELECT * FROM project WHERE id = ?", (self._project_id,)).fetchone()
        rules = SegmentationRules(
            max_chars_per_line=r["max_chars_per_line"], max_lines=r["max_lines"],
            min_duration_ms=r["min_duration_ms"], max_duration_ms=r["max_duration_ms"], max_cps=r["max_cps"],
            min_gap_ms=r["min_gap_ms"], pause_ms=r["pause_ms"],
        )  # fmt: skip
        return Project(r["id"], r["name"], r["created_at"], r["updated_at"], rules, r["schema_version"])

    def update_project(self, project: Project) -> None:
        r = project.rules
        with self._tx() as c:
            c.execute(
                """UPDATE project SET name = ?, updated_at = ?, max_chars_per_line = ?, max_lines = ?,
                       min_duration_ms = ?, max_duration_ms = ?, max_cps = ?, min_gap_ms = ?, pause_ms = ?
                   WHERE id = ?""",
                (project.name, project.updated_at, r.max_chars_per_line, r.max_lines, r.min_duration_ms,
                 r.max_duration_ms, r.max_cps, r.min_gap_ms, r.pause_ms, self._project_id),
            )  # fmt: skip

    def touch(self, now_ms: int) -> None:
        with self._tx() as c:
            c.execute("UPDATE project SET updated_at = ? WHERE id = ?", (now_ms, self._project_id))

    # ------------------------------------------------------------ media

    def get_media(self) -> MediaFile | None:
        with self._lock:
            r = self._conn.execute("SELECT * FROM media_file WHERE project_id = ?", (self._project_id,)).fetchone()
        if r is None:
            return None
        return MediaFile(
            path=Path(r["path"]), file_size=r["file_size"], mtime=r["mtime"], duration_ms=r["duration_ms"],
            width=r["width"], height=r["height"], fps=r["fps"], video_codec=r["video_codec"],
            audio_codec=r["audio_codec"], has_audio=bool(r["has_audio"]),
        )  # fmt: skip

    @staticmethod
    def _insert_media(c: sqlite3.Connection, project_id: int, media: MediaFile) -> None:
        c.execute(
            """INSERT INTO media_file (project_id, path, file_size, mtime, duration_ms, width, height, fps,
                   video_codec, audio_codec, has_audio) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (project_id, str(media.path), media.file_size, media.mtime, media.duration_ms,
             media.width, media.height, media.fps, media.video_codec, media.audio_codec, int(media.has_audio)),
        )  # fmt: skip

    def set_media(self, media: MediaFile) -> None:
        try:
            with self._tx() as c:
                self._insert_media(c, self._project_id, media)
        except sqlite3.IntegrityError as exc:
            if "media_file.project_id" in str(exc):
                raise AppError(
                    "Dự án này đã có video. Muốn dùng video khác, hãy tạo dự án mới.", detail=repr(exc)
                ) from exc
            raise

    def relink_media(self, path: Path, file_size: int, mtime: int, now_ms: int) -> None:
        with self._tx() as c:
            cur = c.execute("UPDATE media_file SET path = ?, file_size = ?, mtime = ? WHERE project_id = ?",
                            (str(path), file_size, mtime, self._project_id))  # fmt: skip
            if cur.rowcount != 1:
                raise AppError("Dự án chưa có video để liên kết lại.", detail="media_file trống")
            c.execute("UPDATE project SET updated_at = ? WHERE id = ?", (now_ms, self._project_id))

    # ------------------------------------------------------------ từ điển dự án

    def get_vocabulary(self) -> list[str]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT term FROM vocabulary_term WHERE project_id = ? ORDER BY position", (self._project_id,)
            ).fetchall()
        return [r["term"] for r in rows]

    def set_vocabulary(self, terms: Sequence[str]) -> None:
        with self._tx() as c:
            c.execute("DELETE FROM vocabulary_term WHERE project_id = ?", (self._project_id,))
            c.executemany(
                "INSERT INTO vocabulary_term (project_id, position, term) VALUES (?, ?, ?)",
                [(self._project_id, i, t) for i, t in enumerate(terms)],
            )

    # ------------------------------------------------------------ run

    @staticmethod
    def _row_to_run(r: sqlite3.Row) -> TranscriptionRun:
        return TranscriptionRun(
            id=r["id"], engine=r["engine"], model_name=r["model_name"], language=r["language"],
            params=json.loads(r["params_json"] or "{}"), status=RunStatus(r["status"]), started_at=r["started_at"],
            finished_at=r["finished_at"], elapsed_ms=r["elapsed_ms"],
        )  # fmt: skip

    def start_run(self, run: TranscriptionRun) -> TranscriptionRun:
        with self._tx() as c:
            cur = c.execute(
                """INSERT INTO transcription_run (project_id, engine, model_name, language, params_json, status,
                       started_at) VALUES (?, ?, ?, ?, ?, 'running', ?)""",
                (self._project_id, run.engine, run.model_name, run.language,
                 json.dumps(run.params, ensure_ascii=False, sort_keys=True), run.started_at),
            )  # fmt: skip
            run_id = int(cur.lastrowid or 0)
        run.id, run.status = run_id, RunStatus.RUNNING
        return run

    def _update_run(self, c: sqlite3.Connection, run: TranscriptionRun) -> None:
        if run.id is None:
            raise ValueError("run chưa có id (chưa start_run)")
        c.execute(
            """UPDATE transcription_run SET status = ?, language = ?, params_json = ?, finished_at = ?, elapsed_ms = ?
               WHERE id = ? AND project_id = ?""",
            (run.status.value, run.language, json.dumps(run.params, ensure_ascii=False, sort_keys=True),
             run.finished_at, run.elapsed_ms, run.id, self._project_id),
        )  # fmt: skip

    def finish_run(self, run: TranscriptionRun, status: RunStatus) -> None:
        if status not in (RunStatus.CANCELLED, RunStatus.FAILED):
            raise ValueError("finish_run chỉ dùng cho cancelled/failed; lần chạy thành công dùng complete_run")
        run.status = status
        with self._tx() as c:
            self._update_run(c, run)

    def complete_run(self, run: TranscriptionRun, segments: Sequence[Segment], cues: Sequence[Cue]) -> list[Cue]:
        saved: list[Cue] = []
        previous_status = run.status
        run.status = RunStatus.DONE
        try:
            with self._tx() as c:
                self._update_run(c, run)
                idx_to_id: dict[int, int] = {}
                for seg in segments:
                    cur = c.execute(
                        """INSERT INTO segment (run_id, idx, start_ms, end_ms, text, avg_logprob, no_speech_prob,
                               compression_ratio) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (run.id, seg.idx, seg.start_ms, seg.end_ms, seg.text, seg.avg_logprob, seg.no_speech_prob,
                         seg.compression_ratio),
                    )  # fmt: skip
                    seg_id = int(cur.lastrowid or 0)
                    idx_to_id[seg.idx] = seg_id
                    c.executemany(
                        "INSERT INTO word (segment_id, idx, start_ms, end_ms, text, probability) VALUES (?, ?, ?, ?, ?, ?)",
                        [(seg_id, w.idx, w.start_ms, w.end_ms, w.text, w.probability) for w in seg.words],
                    )
                # Nhận dạng lại: thay toàn bộ cue (quyết định 4). Segment/word của run cũ được giữ.
                c.execute("DELETE FROM cue WHERE project_id = ?", (self._project_id,))
                for cue in cues:
                    seg_db_id = idx_to_id.get(cue.segment_id) if cue.segment_id is not None else None
                    cur = c.execute(
                        """INSERT INTO cue (project_id, run_id, segment_id, start_ms, end_ms, text, source, needs_review)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (self._project_id, run.id, seg_db_id, cue.start_ms, cue.end_ms, cue.text, cue.source.value,
                         int(cue.needs_review)),
                    )  # fmt: skip
                    saved.append(
                        Cue(int(cur.lastrowid or 0), cue.start_ms, cue.end_ms, cue.text, cue.source, seg_db_id,
                            cue.needs_review)
                    )  # fmt: skip
        except sqlite3.Error as exc:
            run.status = previous_status
            logger.exception("Lưu kết quả nhận dạng thất bại, đã rollback")
            raise AppError("Không lưu được kết quả nhận dạng vào dự án.", detail=repr(exc)) from exc
        except BaseException:
            run.status = previous_status
            raise
        return saved

    def list_runs(self) -> list[TranscriptionRun]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM transcription_run WHERE project_id = ? ORDER BY started_at, id", (self._project_id,)
            ).fetchall()
        return [self._row_to_run(r) for r in rows]

    def get_segments(self, run_id: int) -> list[Segment]:
        with self._lock:
            seg_rows = self._conn.execute("SELECT * FROM segment WHERE run_id = ? ORDER BY idx", (run_id,)).fetchall()
            word_rows = self._conn.execute(
                """SELECT w.* FROM word w JOIN segment s ON s.id = w.segment_id
                   WHERE s.run_id = ? ORDER BY w.segment_id, w.idx""",
                (run_id,),
            ).fetchall()
        words: dict[int, list[Word]] = {}
        for w in word_rows:
            words.setdefault(w["segment_id"], []).append(
                Word(w["idx"], w["start_ms"], w["end_ms"], w["text"], w["probability"])
            )
        return [
            Segment(s["idx"], s["start_ms"], s["end_ms"], s["text"], s["avg_logprob"], s["no_speech_prob"],
                    s["compression_ratio"], words.get(s["id"], []))
            for s in seg_rows
        ]  # fmt: skip

    # ------------------------------------------------------------ cue

    @staticmethod
    def _row_to_cue(r: sqlite3.Row) -> Cue:
        return Cue(r["id"], r["start_ms"], r["end_ms"], r["text"], CueSource(r["source"]), r["segment_id"],
                   bool(r["needs_review"]), r["edited_at"])  # fmt: skip

    def list_cues(self) -> list[Cue]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM cue WHERE project_id = ? ORDER BY start_ms, id", (self._project_id,)
            ).fetchall()
        return [self._row_to_cue(r) for r in rows]

    # ------------------------------------------------------------ biên tập (Vòng 2, C3)

    def apply_cue_changes(
        self, delete_ids: Sequence[int], upserts: Sequence[Cue], log: tuple[int, str, str] | None = None
    ) -> list[Cue]:
        """Trong MỘT giao dịch: xóa các cue ``delete_ids``, ghi ``upserts`` (id None → thêm mới; có id → ghi đè đúng id
        đó, kể cả khi dòng đã bị xóa — dùng cho hoàn tác), và một dòng ``edit_log`` ``(at_ms, action, command)``.

        ``run_id`` của cue suy ra từ ``segment_id`` (segment thuộc lần chạy nào). Segment/word không bị chạm tới.
        Trả về ``upserts`` theo đúng thứ tự, đã có id.
        """
        saved: list[Cue] = []
        with self._tx() as c:
            if delete_ids:
                c.executemany("DELETE FROM cue WHERE project_id = ? AND id = ?",
                              [(self._project_id, i) for i in delete_ids])  # fmt: skip
            for cue in upserts:
                values = (self._project_id, cue.segment_id, cue.segment_id, cue.start_ms, cue.end_ms, cue.text,
                          cue.source.value, int(cue.needs_review), cue.edited_at)  # fmt: skip
                if cue.id is None:
                    cur = c.execute(
                        """INSERT INTO cue (project_id, run_id, segment_id, start_ms, end_ms, text, source,
                               needs_review, edited_at)
                           VALUES (?, (SELECT run_id FROM segment WHERE id = ?), ?, ?, ?, ?, ?, ?, ?)""",
                        values,
                    )
                    new_id = int(cur.lastrowid or 0)
                else:
                    c.execute(
                        """INSERT OR REPLACE INTO cue (id, project_id, run_id, segment_id, start_ms, end_ms, text,
                               source, needs_review, edited_at)
                           VALUES (?, ?, (SELECT run_id FROM segment WHERE id = ?), ?, ?, ?, ?, ?, ?, ?)""",
                        (cue.id, *values),
                    )
                    new_id = cue.id
                saved.append(Cue(new_id, cue.start_ms, cue.end_ms, cue.text, cue.source, cue.segment_id,
                                 cue.needs_review, cue.edited_at))  # fmt: skip
            if log is not None:
                at_ms, action, command = log
                c.execute(
                    "INSERT INTO edit_log (project_id, at_ms, action, command, cue_count) VALUES (?, ?, ?, ?, ?)",
                    (self._project_id, at_ms, action, command, len(set(delete_ids)) + len(upserts)),
                )
                c.execute("UPDATE project SET updated_at = ? WHERE id = ?", (at_ms, self._project_id))
        return saved

    def get_cue_words(self, cue: Cue) -> list[tuple[int, Word]]:
        """Các từ AI (kèm id segment) thuộc lần chạy sinh ra ``cue`` và bắt đầu trong ``[start_ms, end_ms)``."""
        if cue.segment_id is None:
            return []
        with self._lock:
            rows = self._conn.execute(
                """SELECT w.segment_id, w.idx, w.start_ms, w.end_ms, w.text, w.probability
                   FROM word w JOIN segment s ON s.id = w.segment_id
                   WHERE s.run_id = (SELECT run_id FROM segment WHERE id = ?)
                     AND w.start_ms >= ? AND w.start_ms < ?
                   ORDER BY w.start_ms, s.idx, w.idx""",
                (cue.segment_id, cue.start_ms, cue.end_ms),
            ).fetchall()
        return [(r["segment_id"], Word(r["idx"], r["start_ms"], r["end_ms"], r["text"], r["probability"]))
                for r in rows]  # fmt: skip

    def list_edit_log(self) -> list[tuple[int, str, str, int]]:
        """``(at_ms, action, command, cue_count)`` theo thời gian."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT at_ms, action, command, cue_count FROM edit_log WHERE project_id = ? ORDER BY at_ms, id",
                (self._project_id,),
            ).fetchall()
        return [(r["at_ms"], r["action"], r["command"], r["cue_count"]) for r in rows]


def read_summary(db_path: Path) -> ProjectSummary | None:
    """Đọc tên, video, thời lượng, ngày sửa của dự án ở chế độ CHỈ ĐỌC (không nâng cấp, không sửa run dở).

    Trả ``None`` nếu tệp không tồn tại, không phải dự án hoặc của phiên bản mới hơn — thẻ dự án gần đây chỉ cần bỏ qua.
    """
    db_path = Path(db_path)
    if not db_path.is_file():
        return None
    try:
        conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
    except sqlite3.DatabaseError:
        return None
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if not 1 <= version <= SCHEMA_VERSION:
            return None
        row = conn.execute("SELECT id, name, updated_at FROM project ORDER BY id LIMIT 1").fetchone()
        if row is None:
            return None
        media = conn.execute("SELECT path, duration_ms FROM media_file WHERE project_id = ?", (row[0],)).fetchone()
        count = conn.execute("SELECT COUNT(*) FROM cue WHERE project_id = ?", (row[0],)).fetchone()[0]
    except sqlite3.DatabaseError as exc:
        logger.info("Không đọc được tóm tắt dự án %s: %r", db_path, exc)
        return None
    finally:
        conn.close()
    return ProjectSummary(
        folder=db_path.parent, name=str(row[1]), updated_at=int(row[2]),
        video_name=Path(media[0]).name if media else None, duration_ms=int(media[1]) if media else None,
        cue_count=int(count),
    )  # fmt: skip
