"""Tạo/mở dự án. Mỗi dự án là một thư mục: project.db, cache/audio.wav, exports/."""

from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path

from app.domain.errors import AppError
from app.domain.models import MediaFile, Project, ProjectSummary, SegmentationRules
from app.domain.vocabulary import parse_terms
from app.infra.storage.repository import IProjectRepository
from app.infra.storage.sqlite_repository import SCHEMA_VERSION, SqliteProjectRepository, read_summary
from app.services.common import Clock, epoch_ms

logger = logging.getLogger(__name__)

DB_NAME = "project.db"


@dataclass
class ProjectContext:
    """Một dự án đang mở: thư mục + kho dữ liệu."""

    folder: Path
    repo: IProjectRepository

    @property
    def project(self) -> Project:
        return self.repo.get_project()

    @property
    def db_path(self) -> Path:
        return self.folder / DB_NAME

    @property
    def cache_dir(self) -> Path:
        return self.folder / "cache"

    @property
    def audio_path(self) -> Path:
        return self.cache_dir / "audio.wav"

    @property
    def exports_dir(self) -> Path:
        return self.folder / "exports"

    def close(self) -> None:
        self.repo.close()


class ProjectService:
    def __init__(self, clock: Clock = epoch_ms) -> None:
        self._clock = clock

    def create_project(
        self, folder: Path, name: str, media: MediaFile, rules: SegmentationRules | None = None
    ) -> ProjectContext:
        """Tạo dự án trong ``folder`` gắn sẵn video ``media`` (đã probe, đã kiểm tra có âm thanh).

        Vòng 2 (B2): không còn dự án rỗng — dự án và video được ghi trong cùng một giao dịch; mọi lỗi
        giữa chừng đều dọn sạch những gì vừa tạo (thư mục mới tạo bị xóa, thư mục có sẵn trở lại như cũ).
        """
        folder = Path(folder)
        name = name.strip()
        if not name:
            raise AppError("Hãy nhập tên dự án.", detail="name rỗng")
        if not media.has_audio:
            raise AppError("Video này không có âm thanh nên không thể tạo phụ đề.", detail=f"{media.path}: has_audio=False")
        if folder.exists() and not folder.is_dir():
            raise AppError(f"Đường dẫn không phải thư mục: {folder}", detail="folder không phải thư mục")
        if (folder / DB_NAME).exists():
            raise AppError("Thư mục này đã chứa một dự án. Hãy chọn thư mục khác hoặc mở dự án đó.",
                           detail=f"{folder / DB_NAME} đã tồn tại")  # fmt: skip
        created = [p for p in (folder, folder / "cache", folder / "exports") if not p.exists()]
        try:
            for sub in (folder, folder / "cache", folder / "exports"):
                sub.mkdir(parents=True, exist_ok=True)
            now = self._clock()
            project = Project(None, name, now, now, rules or SegmentationRules(), SCHEMA_VERSION)
            repo = SqliteProjectRepository.create(folder / DB_NAME, project, media)
        except BaseException as exc:
            self._cleanup(created)
            if isinstance(exc, OSError):
                raise AppError(f"Không tạo được thư mục dự án: {folder}", detail=repr(exc)) from exc
            raise
        logger.info("Đã tạo dự án %r với video %s", name, media.path)
        return ProjectContext(folder, repo)

    @staticmethod
    def _cleanup(created: list[Path]) -> None:
        """Xóa các thư mục do lần tạo hỏng này sinh ra (thư mục cha trước, nên xóa cả cây)."""
        for path in created:
            if path.exists():
                shutil.rmtree(path, ignore_errors=True)
                logger.info("Dọn thư mục dự án tạo dở: %s", path)

    def open_project(self, folder: Path) -> ProjectContext:
        """Mở dự án. Chấp nhận đường dẫn thư mục dự án hoặc tệp project.db bên trong."""
        folder = Path(folder)
        if folder.is_file() and folder.name == DB_NAME:
            folder = folder.parent
        if not (folder / DB_NAME).is_file():
            raise AppError(f"Không tìm thấy dự án trong thư mục: {folder}", detail=f"thiếu {DB_NAME}")
        repo = SqliteProjectRepository.open(folder / DB_NAME)
        for sub in (folder / "cache", folder / "exports"):
            sub.mkdir(exist_ok=True)
        logger.info("Đã mở dự án %s", folder)
        return ProjectContext(folder, repo)

    def update_rules(self, ctx: ProjectContext, rules: SegmentationRules) -> Project:
        """Lưu quy tắc phụ đề của dự án (v1.1, A2). KHÔNG chia lại cue: quy tắc mới dùng cho kiểm tra lỗi ngay và cho
        lần nhận dạng sau."""
        project = ctx.project
        if project.rules == rules:
            return project
        project.rules = rules
        project.updated_at = self._clock()
        try:
            ctx.repo.update_project(project)
        except Exception as exc:
            raise AppError("Không lưu được quy tắc phụ đề.", detail=repr(exc)) from exc
        logger.info("Đã đổi quy tắc phụ đề: %s", rules)
        return project

    def summarize(self, folder: Path) -> ProjectSummary | None:
        """Tóm tắt cho màn hình khởi động (v1.1); không mở dự án, không ghi gì vào tệp."""
        return read_summary(Path(folder) / DB_NAME)

    # ------------------------------------------------------------ từ điển dự án (Vòng 2, A3)

    def get_vocabulary(self, ctx: ProjectContext) -> list[str]:
        return ctx.repo.get_vocabulary()

    def set_vocabulary(self, ctx: ProjectContext, raw: str | list[str]) -> list[str]:
        """Chuẩn hóa (tách theo dấu phẩy/xuống dòng, bỏ trùng) rồi lưu. Trả về danh sách đã lưu."""
        try:
            terms = parse_terms(raw)
        except ValueError as exc:
            raise AppError(f"Từ điển không hợp lệ. {exc}", detail=repr(exc)) from exc
        ctx.repo.set_vocabulary(terms)
        ctx.repo.touch(self._clock())
        logger.info("Đã lưu từ điển dự án: %d mục", len(terms))
        return terms
