"""Gọi ffmpeg: tách âm thanh WAV 16 kHz mono pcm_s16le (đầu vào chuẩn của Whisper); từ v1.1 (A6) còn in phụ đề vào video
(hardsub MP4, bộ lọc ``ass`` của libass)."""

from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
import threading
from collections.abc import Callable
from pathlib import Path

from app.domain.errors import AppError, OperationCancelled
from app.infra.media._proc import NO_WINDOW_FLAGS, resolve_executable

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[float], None]  # nhận tỷ lệ 0.0 … 1.0
CancelCheck = Callable[[], bool]

SAMPLE_RATE = 16_000
HARDSUB_SUBTITLE_NAME = "subs.ass"  # tên ASCII, không dấu cách: an toàn trong chuỗi bộ lọc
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


def subtitle_filter(name: str = HARDSUB_SUBTITLE_NAME) -> str:
    """Chuỗi bộ lọc in phụ đề. Chỉ nhận tên tệp ASCII trong thư mục làm việc (không ``: \\ ' ,`` hay khoảng trắng)."""
    if not name.isascii() or any(ch in name for ch in ":\\/', []=;"):
        raise ValueError(f"Tên tệp phụ đề không an toàn cho chuỗi bộ lọc: {name!r}")
    return f"ass={name}"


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

        def error(returncode: int, stderr: str) -> AppError:
            if "matches no streams" in stderr:
                return AppError("Video này không có âm thanh nên không thể tạo phụ đề.", detail=stderr)
            return AppError(
                "Không tách được âm thanh từ tệp. Tệp có thể bị hỏng hoặc không phải video/âm thanh.",
                detail=f"ffmpeg exit {returncode}: {stderr}",
            )

        self._run(args, part, dst, on_progress, should_cancel, duration_ms, error)

    def burn_subtitles(
        self,
        src: Path,
        subtitle: Path,
        dst: Path,
        on_progress: ProgressCallback | None = None,
        should_cancel: CancelCheck | None = None,
        duration_ms: int | None = None,
    ) -> None:
        """In phụ đề ASS vào hình (hardsub) → MP4 H.264/AAC tại ``dst`` (v1.1, A6 — FR-22).

        Bẫy Windows: đường dẫn trong chuỗi bộ lọc (``ass=…``) phải thoát ``:`` ``\\`` ``'`` và dễ hỏng với dấu tiếng Việt
        hay khoảng trắng. Cách làm: chép tệp phụ đề vào một thư mục tạm riêng với tên ASCII ``subs.ass`` rồi chạy ffmpeg
        với thư mục đó là thư mục làm việc → bộ lọc chỉ là ``ass=subs.ass``; đường dẫn video vào/ra truyền như đối số
        thường (danh sách, không qua shell) nên chứa ký tự gì cũng được. Ghi ``<dst>.part`` rồi mới đổi tên.
        """
        src, subtitle, dst = Path(src), Path(subtitle), Path(dst)
        if not src.is_file():
            raise AppError(f"Không tìm thấy video gốc: {src}", detail="src.is_file() == False")
        exe = resolve_executable(self._executable)
        dst.parent.mkdir(parents=True, exist_ok=True)
        part = dst.with_name(dst.name + ".part")
        workdir = Path(tempfile.mkdtemp(prefix="substudio_hardsub_"))
        try:
            shutil.copyfile(subtitle, workdir / HARDSUB_SUBTITLE_NAME)
            args = [
                exe, "-hide_banner", "-nostdin", "-y",
                "-loglevel", "error", "-nostats", "-progress", "pipe:1",
                "-i", str(src),
                "-map", "0:v:0", "-map", "0:a:0?", "-sn", "-dn",
                "-vf", subtitle_filter(),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                "-f", "mp4", str(part),
            ]  # fmt: skip
            logger.info("ffmpeg in phụ đề: %s + %s -> %s", src, subtitle, dst)

            def error(returncode: int, stderr: str) -> AppError:
                if "matches no streams" in stderr or "does not contain any stream" in stderr:
                    return AppError("Tệp gốc không có hình ảnh nên không xuất được video có phụ đề.", detail=stderr)
                return AppError("Không xuất được video có phụ đề. Xem chi tiết kỹ thuật bên dưới.",
                                detail=f"ffmpeg exit {returncode}: {stderr}")  # fmt: skip

            self._run(args, part, dst, on_progress, should_cancel, duration_ms, error, cwd=workdir)
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    def _run(
        self,
        args: list[str],
        part: Path,
        dst: Path,
        on_progress: ProgressCallback | None,
        should_cancel: CancelCheck | None,
        duration_ms: int | None,
        make_error: Callable[[int, str], AppError],
        cwd: Path | None = None,
    ) -> None:
        """Chạy ffmpeg, báo tiến trình theo ``-progress pipe:1``, hủy giữa chừng; thành công → đổi ``part`` thành ``dst``."""
        logger.debug("ffmpeg: %s (cwd=%s)", args, cwd)
        try:
            proc = subprocess.Popen(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding="utf-8",
                errors="replace",
                creationflags=NO_WINDOW_FLAGS,
                cwd=str(cwd) if cwd is not None else None,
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
            read_to_end = not cancelled  # `break` khi hủy cũng rơi xuống đây: phải dừng ffmpeg, không chờ nó chạy hết
        finally:
            if not read_to_end:  # bị hủy, hoặc callback ném lỗi: không để ffmpeg chạy mồ côi
                self._stop(proc)
                part.unlink(missing_ok=True)
            returncode = proc.wait()
            stderr_thread.join(timeout=_TERMINATE_WAIT_S)

        stderr = "".join(stderr_chunks).strip()
        if cancelled:
            part.unlink(missing_ok=True)
            logger.info("Đã hủy ffmpeg: %s", dst)
            raise OperationCancelled()
        if returncode != 0:
            part.unlink(missing_ok=True)
            logger.warning("ffmpeg lỗi (%s): %s", returncode, stderr)
            raise make_error(returncode, stderr)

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
