"""Nơi lắp ráp (composition root): tạo các service với cài đặt infra thật.

Chỉ ``app/main.py`` và script dòng lệnh import tệp này; lớp giao diện nhận ``Services`` qua tham số.
"""

from __future__ import annotations

from pathlib import Path  # noqa: F401 — kiểu của tham số build_services

from app.infra.asr.faster_whisper_engine import FasterWhisperEngine
from app.infra.media.ffmpeg_adapter import FfmpegAdapter
from app.infra.media.ffprobe_adapter import FfprobeAdapter
from app.infra.nlp.compound_detector import UndertheseaCompoundDetector
from app.infra.runtime import app_dir
from app.services.container import Services
from app.services.editing_service import EditingService
from app.services.export_service import ExportService
from app.services.media_service import MediaService
from app.services.project_service import ProjectService
from app.services.transcription_service import TranscriptionService

# Mã nguồn: thư mục gốc repo; bản đóng gói: thư mục chứa SubStudio.exe (Vòng 3, E1). Không dùng ổ C (quyết định 14).
PROJECT_ROOT = app_dir()
DEFAULT_MODELS_DIR = PROJECT_ROOT / "models"

__all__ = ["DEFAULT_MODELS_DIR", "PROJECT_ROOT", "Services", "build_services"]


def build_services(models_dir: Path = DEFAULT_MODELS_DIR) -> Services:
    media = MediaService(FfprobeAdapter(), FfmpegAdapter())
    engine = FasterWhisperEngine(models_dir=models_dir)
    compounds = UndertheseaCompoundDetector()  # nạp trễ; thiếu thư viện → tự tắt
    return Services(
        projects=ProjectService(),
        media=media,
        transcription=TranscriptionService(media, engine, compounds=compounds),
        export=ExportService(),
        editing=EditingService(compounds=compounds),
    )
