"""Tự kiểm tra bản cài đặt (Vòng 3, E1): ``SubStudio.exe --self-check <tệp kết quả.json> [video]``.

Dùng khi thử bản đóng gói trên "máy sạch" (không cần thao tác giao diện): thư mục ứng dụng/mô hình, ffmpeg/ffprobe ĐI
KÈM (không dùng PATH), tạo dự án SQLite (schema.sql trong gói), tách từ tiếng Việt, tệp VAD của faster-whisper,
QtMultimedia (plugin FFmpeg) mở được video và giải mã khung hình đầu. Nếu models\ đã có tiny/base/small thì nhận dạng
thật cả video (CTranslate2 + VAD + ngắt câu); chưa có thì bỏ qua bước này. Không dùng mạng.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any


def _run(name: str, fn: Callable[[], Any], results: dict[str, Any]) -> None:
    t = time.perf_counter()
    try:
        value = fn()
        results[name] = {"ok": True, "value": value, "ms": round((time.perf_counter() - t) * 1000)}
    except Exception as exc:  # noqa: BLE001 — báo cáo mọi lỗi
        results[name] = {"ok": False, "error": repr(exc), "trace": traceback.format_exc(limit=4)}


def _tools() -> dict[str, str]:
    from app.infra.media._proc import NO_WINDOW_FLAGS, resolve_executable

    out = {}
    for tool in ("ffmpeg", "ffprobe"):
        path = resolve_executable(tool)
        version = subprocess.run([path, "-hide_banner", "-version"], capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", creationflags=NO_WINDOW_FLAGS, timeout=30)  # fmt: skip
        out[tool] = f"{path} | {version.stdout.splitlines()[0] if version.stdout else '?'}"
    return out


def _project(video: Path | None) -> dict[str, Any]:
    from app.bootstrap import build_services

    services = build_services()
    with tempfile.TemporaryDirectory(prefix="substudio thử ") as tmp:
        info: dict[str, Any] = {}
        if video is not None:
            media = services.media.probe_for_import(video)
            ctx = services.projects.create_project(Path(tmp) / "Dự án thử", "Dự án thử", media)
            info["media"] = f"{media.duration_ms} ms, {media.width}x{media.height}, {media.video_codec}/{media.audio_codec}"
            audio = services.media.ensure_audio(ctx)
            info["audio_wav_bytes"] = audio.stat().st_size
            info["schema_version"] = ctx.project.schema_version
            info["asr"] = _asr(services, ctx)
            ctx.close()
        return info


_ASR_CHECK_MODELS = ("tiny", "base", "small")  # mô hình nhỏ nhất ĐÃ có trong models\ — kiểm tra nhanh CTranslate2


def _asr(services: Any, ctx: Any) -> dict[str, Any] | str:
    """Nhận dạng thật cả video bằng mô hình nhỏ nhất đã tải (không tải mới — self-check không dùng mạng)."""
    model = next((m for m in _ASR_CHECK_MODELS if services.transcription.is_model_downloaded(m)), None)
    if model is None:
        return f"bỏ qua: chưa có mô hình nào trong {', '.join(_ASR_CHECK_MODELS)}"
    result = services.transcription.run(ctx, model, None)
    if not result.cues:
        raise RuntimeError(f"Mô hình {model} không trả phụ đề nào")
    return {
        "model": model,
        "language": result.run.language,
        "cues": len(result.cues),
        "timings_ms": result.timings_ms,
        "first_cue": result.cues[0].text,
    }


def _compounds() -> list[int]:
    from app.infra.nlp.compound_detector import UndertheseaCompoundDetector

    from underthesea import word_tokenize  # gọi thẳng để lỗi (thiếu dữ liệu khi đóng gói…) lộ ra, không bị nuốt

    sentence = "chuyển đến một trung tâm cấp cứu"
    word_tokenize(sentence)
    breaks = sorted(UndertheseaCompoundDetector().glued_breaks(sentence.split()))
    if not breaks:  # "trung tâm", "cấp cứu" phải được nhận là từ ghép
        raise RuntimeError("bộ tách từ không nhận ra từ ghép nào")
    return breaks


def _vad_asset() -> str:
    import faster_whisper

    asset = Path(faster_whisper.__file__).parent / "assets" / "silero_vad_v6.onnx"
    import onnxruntime  # noqa: F401 — VAD chạy bằng onnxruntime

    if not asset.is_file():
        raise FileNotFoundError(asset)
    return f"{asset.name} {asset.stat().st_size} B"


def _player(video: Path) -> dict[str, Any]:
    from PySide6.QtCore import QCoreApplication, QUrl
    from PySide6.QtMultimedia import QMediaPlayer, QVideoSink

    player = QMediaPlayer()
    sink = QVideoSink()
    player.setVideoSink(sink)
    frames: list[int] = []
    sink.videoFrameChanged.connect(lambda f: frames.append(f.startTime()))
    player.setSource(QUrl.fromLocalFile(str(video)))
    player.play()
    deadline = time.perf_counter() + 10
    while time.perf_counter() < deadline and len(frames) < 10:
        QCoreApplication.processEvents()
        time.sleep(0.01)
    player.stop()
    if not frames:
        raise RuntimeError(f"Không giải mã được khung hình nào: {player.errorString()}")
    return {"frames": len(frames), "status": str(player.mediaStatus())}


def run_self_check(out: Path, video: Path | None) -> int:
    from app.infra import runtime
    from app.bootstrap import DEFAULT_MODELS_DIR

    results: dict[str, Any] = {
        "frozen": runtime.is_frozen(),
        "app_dir": str(runtime.app_dir()),
        "models_dir": str(DEFAULT_MODELS_DIR),
        "python": sys.version.split()[0],
    }
    _run("tools", _tools, results)
    _run("project_and_audio", lambda: _project(video), results)
    _run("compound_detector", _compounds, results)
    _run("vad_asset", _vad_asset, results)
    if video is not None:
        _run("qt_multimedia", lambda: _player(video), results)
    ok = all(v.get("ok", True) for v in results.values() if isinstance(v, dict))
    results["all_ok"] = ok
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if ok else 1
