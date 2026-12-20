"""Gói các service mà giao diện dùng (giao diện chỉ thấy lớp dịch vụ, không thấy infra)."""

from __future__ import annotations

from dataclasses import dataclass

from app.services.export_service import ExportService
from app.services.media_service import MediaService
from app.services.project_service import ProjectService
from app.services.transcription_service import TranscriptionService


@dataclass(frozen=True)
class Services:
    projects: ProjectService
    media: MediaService
    transcription: TranscriptionService
    export: ExportService
