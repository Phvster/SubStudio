"""Đối tượng giả cho test lớp dịch vụ (không cần ffmpeg, không cần mô hình)."""

from __future__ import annotations

import threading
import time
import wave
from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.domain.errors import AppError, OperationCancelled
from app.domain.models import MediaFile, Segment, Word
from app.infra.asr.base import AsrInfo


def make_segments(n: int = 3, words_per_seg: int = 4, start: int = 0, prefix: str = "từ") -> list[Segment]:
    segs, t = [], start
    for i in range(n):
        words = []
        for j in range(words_per_seg):
            words.append(Word(j, t, t + 250, f"{prefix}{i}{j}" + ("." if j == words_per_seg - 1 else ""), 0.9))
            t += 260
        segs.append(Segment(i, words[0].start_ms, words[-1].end_ms, " ".join(w.text for w in words), -0.2, 0.01, 1.3, words))
        t += 600  # lặng giữa các segment
    return segs


class FakeProbe:
    def __init__(self, has_audio: bool = True, duration_ms: int = 60_000) -> None:
        self.has_audio = has_audio
        self.duration_ms = duration_ms
        self.calls = 0

    def probe(self, path: Path) -> MediaFile:
        self.calls += 1
        path = Path(path)
        if not path.is_file():
            raise AppError(f"Không tìm thấy tệp: {path}")
        st = path.stat()
        return MediaFile(path.resolve(), st.st_size, st.st_mtime_ns // 1_000_000, self.duration_ms, 640, 360, 25.0,
                         "h264", "aac" if self.has_audio else None, self.has_audio)  # fmt: skip


class FakeExtractor:
    """Ghi một WAV 16 kHz mono ngắn; đếm số lần gọi."""

    def __init__(self) -> None:
        self.calls = 0

    def extract_audio(self, src, dst, on_progress=None, should_cancel=None, duration_ms=None) -> None:
        self.calls += 1
        if should_cancel is not None and should_cancel():
            raise OperationCancelled()
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(dst), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(16_000)
            w.writeframes(b"\x00\x00" * 1600)
        if on_progress is not None:
            on_progress(0.5)
            on_progress(1.0)


class FakeAsrEngine:
    """IAsrEngine giả: trả các segment cho trước; có thể hủy hoặc lỗi sau ``fail_after`` segment."""

    name = "fake-asr"

    def __init__(
        self,
        segments: list[Segment] | None = None,
        language: str = "vi",
        fail_after: int | None = None,
        on_each: Callable[[int], None] | None = None,
    ) -> None:
        self.segments = segments if segments is not None else make_segments()
        self.language = language
        self.fail_after = fail_after
        self.on_each = on_each
        self.loaded: list[str] = []
        self.transcribe_calls: list[dict[str, Any]] = []
        self.downloaded = []
        self.download_error = None
        self.download_delay = 0.0

    def params(self) -> dict[str, Any]:
        return {"device": "cpu", "compute_type": "int8"}

    def is_downloaded(self, model_name: str) -> bool:
        return model_name in ("tiny", "small") or model_name in self.downloaded

    downloaded: list[str] = []  # ghi đè theo đối tượng trong __init__
    download_error: Exception | None = None

    def download(self, model_name, on_progress=None, should_cancel=None) -> None:
        total = 4_000_000
        for done in range(0, total + 1, 1_000_000):
            if self.download_delay:
                import time

                time.sleep(self.download_delay)
            if on_progress:
                on_progress(done, total)
            if should_cancel and should_cancel():
                from app.domain.errors import OperationCancelled

                raise OperationCancelled()
            if self.download_error is not None and done >= 2_000_000:
                raise self.download_error
        self.downloaded.append(model_name)

    def load(self, model_name: str) -> None:
        self.loaded.append(model_name)

    def transcribe(self, audio_path, language, on_segment=None, should_cancel=None, *, model_name="small",
                   initial_prompt=None, hotwords=None, vad_filter=True):  # fmt: skip
        self.transcribe_calls.append({"audio": Path(audio_path), "language": language, "model": model_name,
                                      "initial_prompt": initial_prompt, "hotwords": hotwords,
                                      "vad_filter": vad_filter})  # fmt: skip
        extra = {k: v for k, v in (("initial_prompt", initial_prompt), ("hotwords", hotwords)) if v}
        out: list[Segment] = []
        end = self.segments[-1].end_ms if self.segments else 1
        for i, seg in enumerate(self.segments):
            if self.fail_after is not None and i >= self.fail_after:
                raise AppError("Nhận dạng giọng nói thất bại giữa chừng.", detail="lỗi giả")
            out.append(seg)
            if self.on_each is not None:
                self.on_each(i)
            if on_segment is not None:
                on_segment(seg, seg.end_ms / end)
            if should_cancel is not None and should_cancel():
                raise OperationCancelled()
        return out, AsrInfo(self.name, model_name, language or self.language, 0.95, end, {**self.params(), **extra})


class FakeHardsubRenderer:
    """Thay ffmpeg khi test xuất video (v1.1, A6): ghi lại tệp ASS nhận được; ``block=True`` → chờ tới khi bị hủy."""

    def __init__(self, block: bool = False) -> None:
        self.block = block
        self.calls: list[dict] = []
        self.started = threading.Event()

    def burn_subtitles(self, src, subtitle, dst, on_progress=None, should_cancel=None, duration_ms=None) -> None:
        self.calls.append({"src": Path(src), "ass": Path(subtitle).read_text(encoding="utf-8"), "dst": Path(dst)})
        self.started.set()
        if on_progress:
            on_progress(0.5)
        while self.block:
            if should_cancel and should_cancel():
                raise OperationCancelled()
            time.sleep(0.01)
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(b"mp4")
        if on_progress:
            on_progress(1.0)
