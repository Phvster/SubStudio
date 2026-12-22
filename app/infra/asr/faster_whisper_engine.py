"""Bộ nhận dạng dùng faster-whisper (CTranslate2), chỉ CPU, int8."""

from __future__ import annotations

import fnmatch
import logging
import os
import warnings
import wave
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from app.domain.errors import AppError, OperationCancelled
from app.domain.models import Segment, Word
from app.domain.text import normalize_text
from app.domain.timeutil import seconds_to_ms
from app.infra.asr.base import (
    DEFAULT_MODEL,
    KNOWN_MODELS,
    SUPPORTED_MODELS,
    AsrInfo,
    CancelCheck,
    SegmentCallback,
)

logger = logging.getLogger(__name__)

# Không telemetry (CLAUDE.md): đặt trước khi huggingface_hub được import (nạp trễ, bên dưới).
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

DEVICE = "cpu"
COMPUTE_TYPE = "int8"
BEAM_SIZE = 5

# Các tệp faster-whisper cần (giống ``faster_whisper.utils.download_model``).
DOWNLOAD_PATTERNS = ("config.json", "preprocessor_config.json", "model.bin", "tokenizer.json", "vocabulary.*")
NO_NETWORK_MSG = ("Không tải được mô hình '{name}'. Lần đầu dùng một mô hình cần kết nối Internet để tải về; "
                  "hãy kiểm tra mạng và dung lượng ổ đĩa rồi thử lại.")  # fmt: skip
DownloadProgress = Callable[[int, int], None]  # (số byte đã tải, tổng số byte)

# Tạo đối tượng mô hình: (model_name, device, compute_type, download_root, local_files_only) -> model.
# Tiêm được để test không cần nạp mô hình thật.
ModelFactory = Callable[[str, str, str, str, bool], Any]


def _default_model_factory(
    model_name: str, device: str, compute_type: str, download_root: str, local_files_only: bool
) -> Any:
    # Import muộn: faster_whisper nạp CTranslate2/onnxruntime mất ~1 s, không cần khi chạy test hay mở app.
    from faster_whisper import WhisperModel

    with warnings.catch_warnings():
        # Windows không bật Developer Mode → huggingface_hub chép tệp thay vì symlink; vô hại, chỉ ồn.
        warnings.filterwarnings("ignore", message=".*symlinks.*", category=UserWarning)
        return WhisperModel(
            model_name,
            device=device,
            compute_type=compute_type,
            download_root=download_root,
            local_files_only=local_files_only,
        )


def read_wav_16k_mono(path: Path) -> np.ndarray:
    """Đọc WAV 16 kHz mono pcm_s16le (do FfmpegAdapter tạo) thành mảng float32 trong [-1, 1].

    Tự đọc thay vì để faster-whisper giải mã bằng PyAV: faster-whisper 1.2.1 gọi
    ``av.open(metadata_errors=...)`` mà PyAV 19 đã bỏ → TypeError.
    """
    try:
        with wave.open(str(path), "rb") as w:
            rate, channels, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
            if (rate, channels, width) != (16_000, 1, 2):
                raise AppError(
                    "Tệp âm thanh trung gian không đúng định dạng. Hãy tạo lại phụ đề.",
                    detail=f"cần 16000 Hz/mono/16-bit, nhận {rate} Hz/{channels} kênh/{width * 8}-bit",
                )
            frames = w.readframes(w.getnframes())
    except (wave.Error, EOFError) as exc:
        raise AppError("Tệp âm thanh trung gian bị hỏng. Hãy tạo lại phụ đề.", detail=repr(exc)) from exc
    return np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0


def convert_segment(raw: Any, idx: int) -> Segment | None:
    """Đổi segment của faster-whisper (giây, float) sang ``Segment`` miền (int ms, văn bản NFC).

    Trả về None nếu segment rỗng sau chuẩn hóa. ``Word.idx`` đánh số từ 0 trong từng segment.
    """
    text = normalize_text(raw.text or "")
    if not text:
        return None
    start = seconds_to_ms(max(raw.start, 0.0))
    end = max(seconds_to_ms(max(raw.end, 0.0)), start)
    words: list[Word] = []
    for w in raw.words or []:
        w_text = normalize_text(w.word or "")
        if not w_text:
            continue
        w_start = seconds_to_ms(max(w.start, 0.0))
        w_end = max(seconds_to_ms(max(w.end, 0.0)), w_start)
        words.append(Word(len(words), w_start, w_end, w_text, float(w.probability)))
    return Segment(
        idx=idx,
        start_ms=start,
        end_ms=end,
        text=text,
        avg_logprob=float(raw.avg_logprob),
        no_speech_prob=float(raw.no_speech_prob),
        compression_ratio=float(raw.compression_ratio),
        words=words,
    )


class FasterWhisperEngine:
    """Cài đặt ``IAsrEngine`` bằng faster-whisper. Mô hình đã nạp được giữ trong ``self._models``."""

    name = "faster-whisper"

    def __init__(self, models_dir: Path, model_factory: ModelFactory | None = None) -> None:
        self._models_dir = Path(models_dir)
        self._factory: ModelFactory = model_factory or _default_model_factory
        self._models: dict[tuple[str, str], Any] = {}

    @property
    def models_dir(self) -> Path:
        return self._models_dir

    def params(self) -> dict[str, Any]:
        """Tham số cố định, lưu vào ``TranscriptionRun.params``."""
        return {
            "device": DEVICE,
            "compute_type": COMPUTE_TYPE,
            "beam_size": BEAM_SIZE,
            "vad_filter": True,
            "word_timestamps": True,
        }

    def is_loaded(self, model_name: str) -> bool:
        return (model_name, COMPUTE_TYPE) in self._models

    def local_model_dir(self, model_name: str) -> Path | None:
        """Mô hình CTranslate2 đã chuyển đổi sẵn trong ``models_dir/<tên>/`` (vd. phowhisper-small-ct2), nếu có."""
        candidate = self._models_dir / model_name
        return candidate if "/" not in model_name and (candidate / "model.bin").is_file() else None

    def is_downloaded(self, model_name: str) -> bool:
        """Đã có trên máy: thư mục cục bộ có model.bin, hoặc cache HuggingFace ``models--*--faster-whisper-<tên>``."""
        if self.is_loaded(model_name) or self.local_model_dir(model_name) is not None:
            return True
        return any(self._models_dir.glob(f"models--*--faster-whisper-{model_name}/snapshots/*/model.bin"))

    def download(
        self, model_name: str, on_progress: DownloadProgress | None = None, should_cancel: CancelCheck | None = None
    ) -> None:
        """Tải mô hình về ``models_dir`` (ngoại lệ mạng DUY NHẤT), báo tiến trình theo byte, hủy được giữa chừng.

        Cùng bố cục cache với faster-whisper (``models--<tổ chức>--faster-whisper-<tên>``) nên ``load`` nạp được ngay
        không cần mạng. Đã có → không làm gì.
        """
        if self.is_downloaded(model_name):
            return
        if model_name not in KNOWN_MODELS:
            raise AppError(f"Mô hình '{model_name}' không tải tự động được.", detail=f"model_name={model_name!r}")
        cancelled = should_cancel or (lambda: False)
        try:
            from faster_whisper.utils import _MODELS  # bảng tên → repo (đã kiểm tra ở Vòng 2)
            from huggingface_hub import HfApi, hf_hub_download
            from tqdm import tqdm

            repo_id = _MODELS[model_name]
            info = HfApi().model_info(repo_id, files_metadata=True)
            files = [(f.rfilename, int(f.size or 0)) for f in info.siblings or []
                     if any(fnmatch.fnmatch(f.rfilename, pat) for pat in DOWNLOAD_PATTERNS)]  # fmt: skip
        except OperationCancelled:
            raise
        except Exception as exc:
            logger.exception("Không lấy được danh sách tệp mô hình %s", model_name)
            raise AppError(NO_NETWORK_MSG.format(name=model_name), detail=repr(exc)) from exc
        total = sum(size for _, size in files)
        done = [0]

        def report(n: int) -> None:
            done[0] += n
            if on_progress is not None:
                on_progress(max(done[0], 0), total)
            if cancelled():
                raise OperationCancelled()

        class _Bar(tqdm):  # type: ignore[misc] — chỉ để nhận số byte, không in ra console
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                kwargs["disable"] = True
                super().__init__(*args, **kwargs)

            def update(self, n: float | None = 1) -> bool | None:
                report(int(n or 0))
                return super().update(n)

        self._models_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Tải mô hình %s (%s, %d tệp, %d byte) vào %s", model_name, repo_id, len(files), total, self._models_dir)
        # Tắt backend "xet": nó gọi tiến trình từ luồng native và nuốt ngoại lệ → không hủy được giữa tệp model.bin.
        # Tải HTTP thường thì ngoại lệ OperationCancelled từ _Bar.update dừng ngay. Cờ được đọc lúc gọi hàm.
        import huggingface_hub.constants as hf_constants

        old_xet = hf_constants.HF_HUB_DISABLE_XET
        hf_constants.HF_HUB_DISABLE_XET = True
        try:
            finished = 0
            for name, size in files:
                if cancelled():
                    raise OperationCancelled()
                try:
                    with warnings.catch_warnings():
                        warnings.filterwarnings("ignore", message=".*symlinks.*", category=UserWarning)
                        hf_hub_download(repo_id, name, cache_dir=str(self._models_dir), tqdm_class=_Bar)
                except OperationCancelled:
                    logger.info("Đã hủy tải mô hình %s", model_name)
                    raise
                except Exception as exc:
                    logger.exception("Không tải được %s/%s", repo_id, name)
                    raise AppError(NO_NETWORK_MSG.format(name=model_name), detail=repr(exc)) from exc
                finished += size
                done[0] = finished  # chuẩn hóa (tệp nhỏ có thể không báo byte)
                if on_progress is not None:
                    on_progress(finished, total)
        finally:
            hf_constants.HF_HUB_DISABLE_XET = old_xet
        logger.info("Đã tải xong mô hình %s", model_name)

    def load(self, model_name: str) -> None:
        """Nạp mô hình. Thử bản đã có trong ``models_dir`` trước (không dùng mạng); chưa có mới tải về.

        Chấp nhận: tên trong ``KNOWN_MODELS`` hoặc tên một thư mục mô hình đã chuyển đổi trong ``models_dir``.
        """
        local_dir = self.local_model_dir(model_name)
        if model_name not in KNOWN_MODELS and local_dir is None:
            raise AppError(
                f"Mô hình '{model_name}' không được hỗ trợ. Hãy chọn: {', '.join(SUPPORTED_MODELS)}.",
                detail=f"model_name={model_name!r}",
            )
        key = (model_name, COMPUTE_TYPE)
        if key in self._models:
            return
        self._models_dir.mkdir(parents=True, exist_ok=True)
        root = str(self._models_dir)
        if local_dir is not None:
            try:
                self._models[key] = self._factory(str(local_dir), DEVICE, COMPUTE_TYPE, root, True)
            except Exception as exc:
                logger.exception("Không nạp được mô hình cục bộ %s", local_dir)
                raise AppError(f"Không nạp được mô hình '{model_name}'. Thư mục mô hình có thể bị hỏng.",
                               detail=repr(exc)) from exc  # fmt: skip
            logger.info("Đã nạp mô hình cục bộ %s", local_dir)
            return
        try:
            model = self._factory(model_name, DEVICE, COMPUTE_TYPE, root, True)
            logger.info("Đã nạp mô hình %s từ %s", model_name, root)
        except Exception as local_exc:  # chưa có trên máy → tải về (ngoại lệ mạng duy nhất)
            logger.info("Chưa có mô hình %s trong %s (%r), tải về…", model_name, root, local_exc)
            try:
                model = self._factory(model_name, DEVICE, COMPUTE_TYPE, root, False)
            except Exception as exc:
                logger.exception("Không tải được mô hình %s", model_name)
                raise AppError(NO_NETWORK_MSG.format(name=model_name), detail=repr(exc)) from exc
            logger.info("Đã tải và nạp mô hình %s vào %s", model_name, root)
        self._models[key] = model

    def transcribe(
        self,
        audio_path: Path,
        language: str | None,
        on_segment: SegmentCallback | None = None,
        should_cancel: CancelCheck | None = None,
        *,
        model_name: str = DEFAULT_MODEL,
        initial_prompt: str | None = None,
        hotwords: str | None = None,
        vad_filter: bool = True,
    ) -> tuple[list[Segment], AsrInfo]:
        """``initial_prompt``/``hotwords``: gợi ý từ vựng (từ điển dự án) cho bộ giải mã; None = không dùng."""
        audio_path = Path(audio_path)
        if not audio_path.is_file():
            raise AppError(f"Không tìm thấy tệp âm thanh: {audio_path}", detail="audio_path.is_file() == False")
        self.load(model_name)
        if should_cancel is not None and should_cancel():
            raise OperationCancelled()

        model = self._models[(model_name, COMPUTE_TYPE)]
        audio = read_wav_16k_mono(audio_path)
        extra: dict[str, Any] = {} if vad_filter else {"vad_filter": False}  # v1.1: tắt được ở Cài đặt
        if initial_prompt:
            extra["initial_prompt"] = initial_prompt
        if hotwords:
            extra["hotwords"] = hotwords
        try:
            # Lưu ý: lời gọi này đã chạy VAD và nhận diện ngôn ngữ trước khi trả generator.
            raw_segments, raw_info = model.transcribe(
                audio,
                language=language,
                beam_size=BEAM_SIZE,
                word_timestamps=True,
                **{"vad_filter": True, **extra},
            )
        except Exception as exc:
            logger.exception("faster-whisper lỗi khi bắt đầu nhận dạng %s", audio_path)
            raise AppError("Nhận dạng giọng nói thất bại.", detail=repr(exc)) from exc

        duration_ms = seconds_to_ms(max(float(raw_info.duration or 0.0), 0.0))
        segments: list[Segment] = []
        try:
            for raw in raw_segments:
                seg = convert_segment(raw, len(segments))
                if seg is not None:
                    segments.append(seg)
                    if on_segment is not None:
                        progress = min(seg.end_ms / duration_ms, 1.0) if duration_ms else 0.0
                        on_segment(seg, progress)
                if should_cancel is not None and should_cancel():
                    logger.info("Đã hủy nhận dạng sau %d segment", len(segments))
                    raise OperationCancelled()
        except (OperationCancelled, AppError):
            raise
        except Exception as exc:
            logger.exception("faster-whisper lỗi giữa chừng khi nhận dạng %s", audio_path)
            raise AppError("Nhận dạng giọng nói thất bại giữa chừng.", detail=repr(exc)) from exc
        finally:
            close = getattr(raw_segments, "close", None)
            if callable(close):
                close()  # dừng generator ngay, giải phóng tài nguyên khi hủy

        info = AsrInfo(
            engine=self.name,
            model_name=model_name,
            language=raw_info.language or language,
            language_probability=(
                float(raw_info.language_probability) if raw_info.language_probability is not None else None
            ),
            duration_ms=duration_ms,
            params={**self.params(), **extra},
        )
        return segments, info
