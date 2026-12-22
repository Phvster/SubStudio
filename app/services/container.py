"""Gói các service mà giao diện dùng (giao diện chỉ thấy lớp dịch vụ, không thấy infra)."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.services.editing_service import EditingService
from app.services.export_service import ExportService
from app.services.import_service import ImportService
from app.services.media_service import MediaService
from app.services.project_service import ProjectService
from app.services.transcription_service import TranscriptionService
from app.services.validation import ValidationService
from app.services.video_export_service import VideoExportService


@dataclass(frozen=True)
class Services:
    projects: ProjectService
    media: MediaService
    transcription: TranscriptionService
    export: ExportService
    editing: EditingService = field(default_factory=EditingService)
    validation: ValidationService = field(default_factory=ValidationService)
    imports: ImportService = field(default_factory=ImportService)
    video_export: VideoExportService = field(default_factory=VideoExportService)
