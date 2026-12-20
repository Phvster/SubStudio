"""Đọc thông tin tệp media bằng ffprobe."""

from __future__ import annotations

import json
import logging
import subprocess
from fractions import Fraction
from pathlib import Path
from typing import Any

from app.domain.errors import AppError
from app.domain.models import MediaFile
from app.domain.timeutil import seconds_to_ms
from app.infra.media._proc import NO_WINDOW_FLAGS, resolve_executable

logger = logging.getLogger(__name__)

_PROBE_TIMEOUT_S = 30
_UNREADABLE_MSG = "Không đọc được tệp này. Tệp có thể bị hỏng hoặc không phải video/âm thanh."


class FfprobeAdapter:
    """Gọi ``ffprobe`` và chuyển kết quả JSON thành ``MediaFile``."""

    def __init__(self, executable: str = "ffprobe") -> None:
        self._executable = executable

    def probe(self, path: Path) -> MediaFile:
        """Đọc thông tin tệp. Video không có luồng âm thanh vẫn trả về (``has_audio=False``)."""
        path = Path(path)
        if not path.is_file():
            raise AppError(f"Không tìm thấy tệp: {path}", detail="path.is_file() == False")
        exe = resolve_executable(self._executable)
        args = [exe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)]
        logger.debug("ffprobe: %s", args)
        try:
            proc = subprocess.run(
                args,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=_PROBE_TIMEOUT_S,
                creationflags=NO_WINDOW_FLAGS,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise AppError("Đọc thông tin tệp quá lâu, đã dừng.", detail=f"ffprobe timeout {_PROBE_TIMEOUT_S}s") from exc
        except OSError as exc:
            raise AppError("Không chạy được ffprobe.", detail=repr(exc)) from exc

        if proc.returncode != 0:
            logger.warning("ffprobe lỗi (%s) với %s: %s", proc.returncode, path, proc.stderr.strip())
            raise AppError(_UNREADABLE_MSG, detail=f"ffprobe exit {proc.returncode}: {proc.stderr.strip()}")
        try:
            data = json.loads(proc.stdout or "{}")
        except json.JSONDecodeError as exc:
            raise AppError(_UNREADABLE_MSG, detail=f"JSON không hợp lệ: {exc}") from exc

        stat = path.stat()
        return parse_probe_json(data, path.resolve(), stat.st_size, stat.st_mtime_ns // 1_000_000)


def _parse_rate(value: object) -> float | None:
    """``"60/1"`` → 60.0; ``"30000/1001"`` → 29.97; ``"0/0"``/thiếu → None."""
    if not isinstance(value, str) or not value:
        return None
    try:
        rate = Fraction(value)
    except (ValueError, ZeroDivisionError):
        return None
    return round(float(rate), 3) if rate > 0 else None


def _duration_ms(fmt: dict[str, Any], streams: list[dict[str, Any]]) -> int | None:
    candidates = [fmt.get("duration")] + [s.get("duration") for s in streams]
    for raw in candidates:
        if raw in (None, "", "N/A"):
            continue
        try:
            ms = seconds_to_ms(raw)
        except (TypeError, ValueError):
            continue
        if ms > 0:
            return ms
    return None


def parse_probe_json(data: dict[str, Any], path: Path, file_size: int, mtime: int) -> MediaFile:
    """Chuyển JSON của ffprobe thành MediaFile. Tách riêng để test không cần ffprobe."""
    streams: list[dict[str, Any]] = data.get("streams") or []
    fmt: dict[str, Any] = data.get("format") or {}

    # Bỏ qua ảnh bìa (attached_pic) — mp3/mkv hay chứa ảnh bìa dưới dạng luồng "video".
    video = next(
        (
            s
            for s in streams
            if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")
        ),
        None,
    )
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)

    if video is None and audio is None:
        raise AppError(_UNREADABLE_MSG, detail="Không có luồng video hay âm thanh nào")

    duration = _duration_ms(fmt, streams)
    if duration is None:
        raise AppError("Không xác định được thời lượng của tệp.", detail=f"format={fmt!r}")

    fps = None
    if video is not None:
        fps = _parse_rate(video.get("avg_frame_rate")) or _parse_rate(video.get("r_frame_rate"))

    return MediaFile(
        path=path,
        file_size=file_size,
        mtime=mtime,
        duration_ms=duration,
        width=int(video["width"]) if video and video.get("width") else None,
        height=int(video["height"]) if video and video.get("height") else None,
        fps=fps,
        video_codec=video.get("codec_name") if video else None,
        audio_codec=audio.get("codec_name") if audio else None,
        has_audio=audio is not None,
    )
