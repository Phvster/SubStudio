"""Nơi lắp ráp (composition root): tạo các service với cài đặt infra thật.

Chỉ ``app/main.py`` và script dòng lệnh import tệp này; lớp giao diện nhận ``Services`` qua tham số.
"""

from __future__ import annotations

from pathlib import Path

from app.infra.asr.faster_whisper_engine import FasterWhisperEngine
from app.infra.media.ffmpeg_adapter import FfmpegAdapter
from app.infra.media.ffprobe_adapter import FfprobeAdapter
from app.services.container import Services
from app.services.export_service import ExportService
from app.services.media_service import MediaService
from app.services.project_service import ProjectService
from app.services.transcription_service import TranscriptionService

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODELS_DIR = PROJECT_ROOT / "models"  # quyết định 14

__all__ = ["DEFAULT_MODELS_DIR", "PROJECT_ROOT", "Services", "build_services"]


def build_services(models_dir: Path = DEFAULT_MODELS_DIR) -> Services:
    media = MediaService(FfprobeAdapter(), FfmpegAdapter())
    engine = FasterWhisperEngine(models_dir=models_dir)
    return Services(
        projects=ProjectService(),
        media=media,
        transcription=TranscriptionService(media, engine),
        export=ExportService(),
    )
