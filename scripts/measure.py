"""Đo chất lượng & tốc độ nhận dạng: với mỗi clip có ``<clip>.ref.txt`` và mỗi mô hình → RTF, WER, CER, thống kê cue.

Ví dụ:
    .venv\\Scripts\\python scripts\\measure.py --models small medium --language vi --clips vietnamese
    .venv\\Scripts\\python scripts\\measure.py --models small --language vi --clips vietnamese ^
        --vocab "Rizin, Sekihara, Hamada, Akira Shibata, Chiba" --vocab-mode both --tag tu-dien

Kết quả: CSV ở docs/measurements/<thời điểm>_<tag>.csv và bản nhận dạng + danh sách từ sai ở
docs/measurements/hyp/<thời điểm>_<tag>/<clip>__<mô hình>.txt. Script gọi thẳng infra (công cụ đo, không phải luồng app).
"""

from __future__ import annotations

import argparse
import csv
import gc
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.domain.errors import AppError  # noqa: E402
from app.domain.models import SegmentationRules  # noqa: E402
from app.domain.vocabulary import HintMode, build_hints, parse_terms  # noqa: E402
from app.infra.asr.faster_whisper_engine import FasterWhisperEngine  # noqa: E402
from app.infra.media.ffmpeg_adapter import FfmpegAdapter  # noqa: E402
from app.infra.media.ffprobe_adapter import FfprobeAdapter  # noqa: E402
from app.services.evaluation import cer, wer, word_errors  # noqa: E402
from app.services.segmentation import build_cues, count_violations  # noqa: E402

MEDIA_EXTS = (".mkv", ".mp4", ".mov", ".webm", ".avi", ".m4v", ".mp3", ".wav", ".m4a", ".flac")
FIELDS = [
    "timestamp", "tag", "clip", "language", "model", "initial_prompt", "hotwords", "duration_s", "load_s", "asr_s",
    "rtf", "wer", "wer_s", "wer_d", "wer_i", "wer_n", "cer", "cer_s", "cer_d", "cer_i", "cer_n", "detected_language",
    "cues", "needs_review_pct", "cps_high_pct", "short_cues_lt_1s", "violations_pct",
]  # fmt: skip


def find_clips(samples: Path, names: list[str] | None) -> list[tuple[str, Path, Path]]:
    """(tên, tệp media, tệp ref) cho mọi ``<tên>.ref.txt`` có media cùng tên."""
    out = []
    for ref in sorted(samples.glob("*.ref.txt")):
        name = ref.name[: -len(".ref.txt")]
        if names and name not in names:
            continue
        media = next((samples / f"{name}{ext}" for ext in MEDIA_EXTS if (samples / f"{name}{ext}").is_file()), None)
        if media is None:
            print(f"Bỏ qua {ref.name}: không thấy tệp media cùng tên", file=sys.stderr)
            continue
        out.append((name, media, ref))
    return out


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description="Đo WER/CER/RTF cho các mô hình")
    p.add_argument("--models", nargs="+", default=["small"])
    p.add_argument("--language", default="vi", help="vi | en | auto")
    p.add_argument("--clips", nargs="*", help="Tên clip (mặc định: mọi clip có .ref.txt)")
    p.add_argument("--samples", type=Path, default=ROOT / "samples")
    p.add_argument("--models-dir", type=Path, default=ROOT / "models")
    p.add_argument("--out", type=Path, default=ROOT / "docs" / "measurements")
    p.add_argument("--initial-prompt", default=None)
    p.add_argument("--hotwords", default=None)
    p.add_argument("--vocab", default=None, help="Từ điển dự án; dựng gợi ý giống hệt ứng dụng (build_hints)")
    p.add_argument("--vocab-mode", default="both", choices=[m.value for m in HintMode])
    p.add_argument("--tag", default="")
    args = p.parse_args(argv)
    if args.vocab:
        hints = build_hints(parse_terms(args.vocab), HintMode(args.vocab_mode))
        args.initial_prompt = args.initial_prompt or hints.initial_prompt
        args.hotwords = args.hotwords or hints.hotwords

    clips = find_clips(args.samples, args.clips)
    if not clips:
        print("Không có clip nào có <tên>.ref.txt trong samples/.", file=sys.stderr)
        return 2
    language = None if args.language == "auto" else args.language
    rules = SegmentationRules()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = f"{stamp}_{args.tag}" if args.tag else stamp
    hyp_dir = args.out / "hyp" / run_id
    hyp_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []

    with tempfile.TemporaryDirectory(prefix="substudio_measure_") as tmp:
        wavs: dict[str, tuple[Path, int]] = {}
        for name, media_path, _ in clips:
            media = FfprobeAdapter().probe(media_path)
            wav = Path(tmp) / f"{name}.wav"
            FfmpegAdapter().extract_audio(media.path, wav, duration_ms=media.duration_ms)
            wavs[name] = (wav, media.duration_ms)

        for model in args.models:
            engine = FasterWhisperEngine(args.models_dir)  # một engine mỗi mô hình → giải phóng RAM sau đó
            try:
                t0 = time.perf_counter()
                engine.load(model)
                load_s = time.perf_counter() - t0
            except AppError as exc:
                print(f"[{model}] Lỗi: {exc.user_message} ({exc.detail})", file=sys.stderr)
                continue
            for name, _, ref_path in clips:
                wav, duration_ms = wavs[name]
                reference = ref_path.read_text(encoding="utf-8-sig")
                print(f"[{model}] {name}…", flush=True)
                t0 = time.perf_counter()
                segments, info = engine.transcribe(wav, language, model_name=model, initial_prompt=args.initial_prompt,
                                                   hotwords=args.hotwords)  # fmt: skip
                asr_s = time.perf_counter() - t0
                hypothesis = " ".join(s.text for s in segments)
                w, c = wer(reference, hypothesis), cer(reference, hypothesis)
                cues = build_cues(segments, rules, media_duration_ms=duration_ms)
                n = len(cues) or 1
                v = count_violations(cues, rules)
                rows.append({
                    "timestamp": stamp, "tag": args.tag, "clip": name, "language": args.language, "model": model,
                    "initial_prompt": args.initial_prompt or "", "hotwords": args.hotwords or "",
                    "duration_s": round(duration_ms / 1000, 2), "load_s": round(load_s, 2), "asr_s": round(asr_s, 2),
                    "rtf": round(asr_s / (duration_ms / 1000), 3),
                    "wer": round(w.rate, 4), "wer_s": w.substitutions, "wer_d": w.deletions, "wer_i": w.insertions,
                    "wer_n": w.reference_length,
                    "cer": round(c.rate, 4), "cer_s": c.substitutions, "cer_d": c.deletions, "cer_i": c.insertions,
                    "cer_n": c.reference_length, "detected_language": info.language,
                    "cues": len(cues), "needs_review_pct": round(100 * sum(x.needs_review for x in cues) / n, 1),
                    "cps_high_pct": round(100 * sum(x.cps > rules.max_cps for x in cues) / n, 1),
                    "short_cues_lt_1s": sum(x.duration_ms < 1000 for x in cues),
                    "violations_pct": round(100 * v["any"] / n, 1),
                })  # fmt: skip
                errors = "\n".join(f"  {e.op.value}  {e.ref or '∅'} → {e.hyp or '∅'}" for e in word_errors(reference, hypothesis))
                (hyp_dir / f"{name}__{model}.txt").write_text(
                    f"# {name} | {model} | WER {w.rate:.1%} | CER {c.rate:.1%} | RTF {rows[-1]['rtf']}\n\n"
                    f"## Nhận dạng\n{hypothesis}\n\n## Tham chiếu\n{reference.strip()}\n\n"
                    f"## Từ sai (S thay thế, D thiếu, I thừa)\n{errors}\n",
                    encoding="utf-8",
                )
            del engine
            gc.collect()

    if not rows:
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    csv_path = args.out / f"{run_id}.csv"
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:  # BOM để Excel đọc đúng tiếng Việt
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n{'clip':<14}{'model':<22}{'RTF':>7}{'WER':>8}{'CER':>8}{'cue':>5}{'review%':>9}{'cps>17%':>9}{'<1s':>5}")
    for r in rows:
        print(f"{r['clip']:<14}{r['model']:<22}{r['rtf']:>7}{r['wer']:>8.1%}{r['cer']:>8.1%}{r['cues']:>5}"
              f"{r['needs_review_pct']:>9}{r['cps_high_pct']:>9}{r['short_cues_lt_1s']:>5}")  # fmt: skip
    print(f"\nCSV: {csv_path}\nBản nhận dạng: {hyp_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
