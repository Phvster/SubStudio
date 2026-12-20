"""Tách âm thanh bằng ffmpeg: WAV 16 kHz, mono, pcm_s16le (đầu vào chuẩn của Whisper)."""

from __future__ import annotations

import logging
import subprocess
import threading
from collections.abc import Callable
from pathlib import Path

from app.domain.errors import AppError, OperationCancelled
from app.infra.media._proc import NO_WINDOW_FLAGS, resolve_executable

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[float], None]  # nhận tỷ lệ 0.0 … 1.0
CancelCheck = Callable[[], bool]

SAMPLE_RATE = 16_000
_TERMINATE_WAIT_S = 5


def parse_progress_line(line: str) -> int | None:
    """Lấy vị trí đã xử lý (mili-giây) từ một dòng ``-progress``; None nếu dòng không chứa thông tin đó.

    Dùng ``out_time_us`` (micro-giây). Lưu ý ``out_time_ms`` của ffmpeg thực ra cũng là micro-giây.
    """
    key, sep, value = line.strip().partition("=")
    if not sep or key != "out_time_us":
        return None
    try:
        us = int(value)
    except ValueError:  # "N/A" ở đầu quá trình
        return None
    return max(us, 0) // 1000


class FfmpegAdapter:
    """Gọi ``ffmpeg`` bằng danh sách đối số (không shell)."""

    def __init__(self, executable: str = "ffmpeg") -> None:
        self._executable = executable

    def extract_audio(
        self,
        src: Path,
        dst: Path,
        on_progress: ProgressCallback | None = None,
        should_cancel: CancelCheck | None = None,
        duration_ms: int | None = None,
    ) -> None:
        """Tách luồng âm thanh đầu tiên của ``src`` ra ``dst``.

        Ghi vào tệp tạm ``<dst>.part`` rồi mới đổi tên, nên ``dst`` không bao giờ là tệp dở dang.
        ``duration_ms`` (từ ffprobe) dùng để tính tỷ lệ tiến trình; thiếu thì chỉ báo 1.0 khi xong.
        Hủy: ném ``OperationCancelled`` sau khi đã dừng ffmpeg và xóa tệp tạm.
        """
        src, dst = Path(src), Path(dst)
        if not src.is_file():
            raise AppError(f"Không tìm thấy tệp: {src}", detail="src.is_file() == False")
        exe = resolve_executable(self._executable)
        dst.parent.mkdir(parents=True, exist_ok=True)
        part = dst.with_name(dst.name + ".part")

        args = [
            exe, "-hide_banner", "-nostdin", "-y",
            "-loglevel", "error", "-nostats", "-progress", "pipe:1",
            "-i", str(src),
            "-map", "0:a:0", "-vn", "-sn", "-dn",
            "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le",
            "-f", "wav", str(part),
        ]  # fmt: skip
        logger.info("ffmpeg tách âm thanh: %s -> %s", src, dst)
        logger.debug("ffmpeg: %s", args)

        try:
            proc = subprocess.Popen(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding="utf-8",
                errors="replace",
                creationflags=NO_WINDOW_FLAGS,
            )
        except OSError as exc:
            raise AppError("Không chạy được ffmpeg.", detail=repr(exc)) from exc

        # Đọc stderr ở luồng riêng để ống dẫn không đầy làm ffmpeg treo.
        stderr_chunks: list[str] = []
        stderr_thread = threading.Thread(target=lambda: stderr_chunks.append(proc.stderr.read()), daemon=True)
        stderr_thread.start()

        cancelled = False
        read_to_end = False
        try:
            assert proc.stdout is not None
            for line in proc.stdout:
                if should_cancel is not None and should_cancel():
                    cancelled = True
                    break
                pos_ms = parse_progress_line(line)
                if pos_ms is not None and on_progress is not None and duration_ms:
                    on_progress(min(pos_ms / duration_ms, 1.0))
            read_to_end = True
        finally:
            if not read_to_end:  # bị hủy, hoặc callback ném lỗi: không để ffmpeg chạy mồ côi
                self._stop(proc)
                part.unlink(missing_ok=True)
            returncode = proc.wait()
            stderr_thread.join(timeout=_TERMINATE_WAIT_S)

        stderr = "".join(stderr_chunks).strip()
        if cancelled:
            part.unlink(missing_ok=True)
            logger.info("Đã hủy tách âm thanh: %s", src)
            raise OperationCancelled()
        if returncode != 0:
            part.unlink(missing_ok=True)
            logger.warning("ffmpeg lỗi (%s): %s", returncode, stderr)
            if "matches no streams" in stderr:
                raise AppError("Video này không có âm thanh nên không thể tạo phụ đề.", detail=stderr)
            raise AppError(
                "Không tách được âm thanh từ tệp. Tệp có thể bị hỏng hoặc không phải video/âm thanh.",
                detail=f"ffmpeg exit {returncode}: {stderr}",
            )

        part.replace(dst)
        if on_progress is not None:
            on_progress(1.0)

    @staticmethod
    def _stop(proc: subprocess.Popen[str]) -> None:
        """Dừng ffmpeg: terminate, chờ, nếu chưa dừng thì kill."""
        if proc.poll() is not None:
            return
        proc.terminate()
        try:
            proc.wait(timeout=_TERMINATE_WAIT_S)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
