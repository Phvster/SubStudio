"""Tạo/mở dự án. Mỗi dự án là một thư mục: project.db, cache/audio.wav, exports/."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from app.domain.errors import AppError
from app.domain.models import Project, SegmentationRules
from app.infra.storage.repository import IProjectRepository
from app.infra.storage.sqlite_repository import SCHEMA_VERSION, SqliteProjectRepository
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

    def create_project(self, folder: Path, name: str, rules: SegmentationRules | None = None) -> ProjectContext:
        """Tạo dự án trong ``folder`` (chưa có hoặc chưa chứa dự án nào)."""
        folder = Path(folder)
        name = name.strip()
        if not name:
            raise AppError("Hãy nhập tên dự án.", detail="name rỗng")
        if folder.exists() and not folder.is_dir():
            raise AppError(f"Đường dẫn không phải thư mục: {folder}", detail="folder không phải thư mục")
        if (folder / DB_NAME).exists():
            raise AppError("Thư mục này đã chứa một dự án. Hãy chọn thư mục khác hoặc mở dự án đó.",
                           detail=f"{folder / DB_NAME} đã tồn tại")  # fmt: skip
        try:
            for sub in (folder, folder / "cache", folder / "exports"):
                sub.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise AppError(f"Không tạo được thư mục dự án: {folder}", detail=repr(exc)) from exc
        now = self._clock()
        project = Project(None, name, now, now, rules or SegmentationRules(), SCHEMA_VERSION)
        repo = SqliteProjectRepository.create(folder / DB_NAME, project)
        return ProjectContext(folder, repo)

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
