"""Test FasterWhisperEngine bằng mô hình giả (không nạp mô hình thật), trừ test `slow` cuối tệp."""

import struct
import unicodedata
import wave
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from app.domain.errors import AppError, OperationCancelled
from app.infra.asr.faster_whisper_engine import FasterWhisperEngine, convert_segment, read_wav_16k_mono


def _w(start, end, word, p=0.9):
    return SimpleNamespace(start=start, end=end, word=word, probability=p)


def _seg(start, end, text, words=(), avg=-0.3, nsp=0.01, cr=1.4):
    return SimpleNamespace(
        start=start, end=end, text=text, words=None if words is None else list(words), avg_logprob=avg, no_speech_prob=nsp, compression_ratio=cr
    )


class FakeModel:
    def __init__(self, segments, language="vi", duration=10.0):
        self.segments = segments
        self.info = SimpleNamespace(language=language, language_probability=0.97, duration=duration)
        self.calls: list[dict] = []
        self.consumed = 0
        self.closed = False

    def transcribe(self, audio, **kwargs):
        self.calls.append({"audio": audio, **kwargs})

        def gen():
            try:
                for s in self.segments:
                    self.consumed += 1
                    yield s
            finally:
                self.closed = True

        return gen(), self.info


class FakeFactory:
    def __init__(self, model, fail_local=False, fail_download=False):
        self.model = model
        self.fail_local = fail_local
        self.fail_download = fail_download
        self.calls: list[tuple] = []

    def __call__(self, name, device, compute_type, root, local_only):
        self.calls.append((name, device, compute_type, root, local_only))
        if local_only and self.fail_local:
            raise FileNotFoundError("chưa có mô hình")
        if not local_only and self.fail_download:
            raise ConnectionError("không có mạng")
        return self.model


def _write_wav(path: Path, samples: list[int], rate: int = 16_000, channels: int = 1) -> Path:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return path


@pytest.fixture
def wav(vn_dir: Path) -> Path:
    return _write_wav(vn_dir / "âm thanh.wav", [0] * 1600)  # 0,1 s im lặng


# ---------- read_wav_16k_mono ----------


def test_read_wav_scales_to_float32(vn_dir: Path) -> None:
    audio = read_wav_16k_mono(_write_wav(vn_dir / "a.wav", [0, 16384, -32768, 32767]))
    assert audio.dtype == np.float32
    assert audio.tolist() == pytest.approx([0.0, 0.5, -1.0, 32767 / 32768])


@pytest.mark.parametrize(("rate", "channels"), [(44_100, 1), (16_000, 2)])
def test_read_wav_rejects_wrong_format(vn_dir: Path, rate: int, channels: int) -> None:
    with pytest.raises(AppError, match="không đúng định dạng"):
        read_wav_16k_mono(_write_wav(vn_dir / "b.wav", [0] * 4, rate=rate, channels=channels))


def test_read_wav_rejects_corrupt_file(vn_dir: Path) -> None:
    p = vn_dir / "hỏng.wav"
    p.write_bytes(b"RIFF....khong phai wav")
    with pytest.raises(AppError, match="bị hỏng"):
        read_wav_16k_mono(p)


SEGS = [
    _seg(0.0, 2.5, " Xin chào", [_w(0.0, 0.8, " Xin"), _w(0.9, 2.5, " chào", 0.4)]),
    _seg(3.0, 6.0, "  các   bạn ", [_w(3.0, 4.0, " các"), _w(4.1, 6.0, " bạn")]),
    _seg(6.5, 10.0, "hôm nay", [_w(6.5, 8.0, " hôm"), _w(8.1, 10.0, " nay")]),
]


# ---------- convert_segment ----------


def test_convert_segment_ms_and_text() -> None:
    nfd = unicodedata.normalize("NFD", " Tiếng  Việt ")
    seg = convert_segment(_seg(1.0005, 2.25, nfd, [_w(1.0005, 1.5, " Tiếng", 0.8), _w(1.6, 2.25, " Việt")]), 7)
    assert seg is not None
    assert (seg.idx, seg.start_ms, seg.end_ms) == (7, 1001, 2250)
    assert seg.text == unicodedata.normalize("NFC", "Tiếng Việt")
    assert [(w.idx, w.text, w.start_ms, w.end_ms) for w in seg.words] == [(0, "Tiếng", 1001, 1500), (1, "Việt", 1600, 2250)]
    assert seg.words[0].probability == pytest.approx(0.8)
    assert (seg.avg_logprob, seg.no_speech_prob, seg.compression_ratio) == (-0.3, 0.01, 1.4)


def test_convert_segment_empty_text_returns_none() -> None:
    assert convert_segment(_seg(0, 1, "   "), 0) is None


def test_convert_segment_clamps_bad_times_and_skips_empty_words() -> None:
    seg = convert_segment(_seg(-0.01, 1.0, "a b", [_w(0.5, 0.4, " a"), _w(0.6, 0.7, "  "), _w(0.8, 1.0, "b")]), 0)
    assert seg is not None and seg.start_ms == 0
    assert [(w.idx, w.text, w.start_ms, w.end_ms) for w in seg.words] == [(0, "a", 500, 500), (1, "b", 800, 1000)]


def test_convert_segment_without_words() -> None:
    seg = convert_segment(_seg(0, 1, "abc", words=None), 0)  # type: ignore[arg-type]
    assert seg is not None and seg.words == []


# ---------- load / cache ----------


def test_load_caches_model(tmp_path: Path) -> None:
    factory = FakeFactory(FakeModel(SEGS))
    engine = FasterWhisperEngine(tmp_path / "mô hình", model_factory=factory)
    engine.load("small")
    engine.load("small")
    assert len(factory.calls) == 1
    assert factory.calls[0] == ("small", "cpu", "int8", str(tmp_path / "mô hình"), True)
    assert engine.is_loaded("small") and not engine.is_loaded("tiny")
    engine.load("tiny")
    assert len(factory.calls) == 2


def test_load_tries_local_first_then_downloads(tmp_path: Path) -> None:
    factory = FakeFactory(FakeModel(SEGS), fail_local=True)
    FasterWhisperEngine(tmp_path, model_factory=factory).load("base")
    assert [c[4] for c in factory.calls] == [True, False]


def test_load_without_network_gives_vietnamese_error(tmp_path: Path) -> None:
    factory = FakeFactory(FakeModel(SEGS), fail_local=True, fail_download=True)
    with pytest.raises(AppError) as info:
        FasterWhisperEngine(tmp_path, model_factory=factory).load("small")
    assert "kết nối Internet" in info.value.user_message
    assert "ConnectionError" in info.value.detail


def test_load_unsupported_model(tmp_path: Path) -> None:
    with pytest.raises(AppError, match="không được hỗ trợ"):
        FasterWhisperEngine(tmp_path, model_factory=FakeFactory(None)).load("large-v9")


def test_load_local_converted_model_dir(tmp_path: Path) -> None:
    local = tmp_path / "phowhisper-small-ct2"
    local.mkdir()
    (local / "model.bin").write_bytes(b"x")
    factory = FakeFactory(FakeModel(SEGS))
    engine = FasterWhisperEngine(tmp_path, model_factory=factory)
    assert engine.is_downloaded("phowhisper-small-ct2")
    engine.load("phowhisper-small-ct2")
    assert factory.calls == [(str(local), "cpu", "int8", str(tmp_path), True)]  # nạp từ thư mục, không tải


def test_is_downloaded_any_hf_owner(tmp_path: Path) -> None:
    snap = tmp_path / "models--mobiuslabsgmbh--faster-whisper-large-v3-turbo" / "snapshots" / "abc"
    snap.mkdir(parents=True)
    engine = FasterWhisperEngine(tmp_path, model_factory=FakeFactory(None))
    assert not engine.is_downloaded("large-v3-turbo")
    (snap / "model.bin").write_bytes(b"x")
    assert engine.is_downloaded("large-v3-turbo") and not engine.is_downloaded("medium")


def test_transcribe_passes_vocabulary_hints_and_records_them(tmp_path: Path, wav: Path) -> None:
    model = FakeModel(SEGS)
    engine = FasterWhisperEngine(tmp_path, model_factory=FakeFactory(model))
    _, info = engine.transcribe(wav, "vi", initial_prompt="Rizin, Sekihara.", hotwords="Rizin Sekihara")
    assert model.calls[0]["initial_prompt"] == "Rizin, Sekihara." and model.calls[0]["hotwords"] == "Rizin Sekihara"
    assert info.params["initial_prompt"] == "Rizin, Sekihara." and info.params["hotwords"] == "Rizin Sekihara"
    engine.transcribe(wav, "vi")
    assert "initial_prompt" not in model.calls[1] and "hotwords" not in model.calls[1]  # không gửi khi không dùng


# ---------- transcribe ----------


def test_transcribe_passes_fixed_params_and_reports_progress(tmp_path: Path, wav: Path) -> None:
    model = FakeModel(SEGS, language="vi", duration=10.0)
    engine = FasterWhisperEngine(tmp_path, model_factory=FakeFactory(model))
    progress: list[float] = []

    segments, info = engine.transcribe(wav, None, on_segment=lambda s, p: progress.append(p), model_name="small")

    call = model.calls[0]
    assert isinstance(call["audio"], np.ndarray) and call["audio"].shape == (1600,)  # không truyền đường dẫn cho PyAV
    assert call["language"] is None
    assert (call["beam_size"], call["vad_filter"], call["word_timestamps"]) == (5, True, True)
    assert [s.idx for s in segments] == [0, 1, 2]
    assert segments[1].text == "các bạn"
    assert progress == [0.25, 0.6, 1.0]
    assert (info.engine, info.model_name, info.language, info.duration_ms) == ("faster-whisper", "small", "vi", 10_000)
    assert info.language_probability == pytest.approx(0.97)
    assert info.params == {"device": "cpu", "compute_type": "int8", "beam_size": 5, "vad_filter": True, "word_timestamps": True}


def test_transcribe_cancel_stops_after_current_segment(tmp_path: Path, wav: Path) -> None:
    model = FakeModel(SEGS)
    engine = FasterWhisperEngine(tmp_path, model_factory=FakeFactory(model))
    seen: list[int] = []
    with pytest.raises(OperationCancelled):
        engine.transcribe(wav, "vi", on_segment=lambda s, p: seen.append(s.idx), should_cancel=lambda: len(seen) >= 1)
    assert seen == [0]
    assert model.consumed == 1 and model.closed  # generator dừng ngay, không chạy hết


def test_transcribe_cancel_before_start(tmp_path: Path, wav: Path) -> None:
    model = FakeModel(SEGS)
    engine = FasterWhisperEngine(tmp_path, model_factory=FakeFactory(model))
    with pytest.raises(OperationCancelled):
        engine.transcribe(wav, "vi", should_cancel=lambda: True)
    assert model.calls == []


def test_transcribe_engine_error_mid_way(tmp_path: Path, wav: Path) -> None:
    class Broken(FakeModel):
        def transcribe(self, audio, **kwargs):
            def gen():
                yield SEGS[0]
                raise RuntimeError("hết bộ nhớ")

            return gen(), self.info

    engine = FasterWhisperEngine(tmp_path, model_factory=FakeFactory(Broken(SEGS)))
    with pytest.raises(AppError, match="thất bại giữa chừng"):
        engine.transcribe(wav, "vi")


def test_transcribe_missing_audio(tmp_path: Path) -> None:
    engine = FasterWhisperEngine(tmp_path, model_factory=FakeFactory(FakeModel(SEGS)))
    with pytest.raises(AppError, match="Không tìm thấy tệp âm thanh"):
        engine.transcribe(tmp_path / "không có.wav", "vi")


# ---------- Mô hình thật (chậm; chạy bằng: pytest -m slow) ----------

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "samples" / "english.mkv"


@pytest.mark.slow
@pytest.mark.integration
def test_real_tiny_model_on_english_sample(tmp_path: Path) -> None:
    if not SAMPLE.is_file():
        pytest.skip("Thiếu samples/english.mkv")
    from app.infra.media.ffmpeg_adapter import FfmpegAdapter

    wav = tmp_path / "âm thanh.wav"
    FfmpegAdapter().extract_audio(SAMPLE, wav)
    engine = FasterWhisperEngine(ROOT / "models")
    segments, info = engine.transcribe(wav, None, model_name="tiny")
    assert info.language == "en"
    assert segments and all(s.text for s in segments)
    assert all(s.start_ms <= s.end_ms for s in segments)
    assert sum(len(s.words) for s in segments) > 5


def test_transcribe_can_disable_vad(tmp_path: Path, wav: Path) -> None:
    """v1.1 A2: tắt VAD ở Cài đặt → gửi vad_filter=False và ghi vào params."""
    model = FakeModel(SEGS, language="vi", duration=10.0)
    engine = FasterWhisperEngine(tmp_path, model_factory=FakeFactory(model))
    _, info = engine.transcribe(wav, "vi", vad_filter=False)
    assert model.calls[0]["vad_filter"] is False and info.params["vad_filter"] is False
    engine.transcribe(wav, "vi")
    assert model.calls[1]["vad_filter"] is True
