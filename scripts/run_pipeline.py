"""Chạy luồng xử lý từ dòng lệnh QUA LỚP DỊCH VỤ (giống giao diện sẽ dùng):
tạo/mở dự án → nhập video → tạo phụ đề (tách âm thanh có cache, nhận dạng, phân đoạn, lưu SQLite) → xuất .srt/.vtt.

Ví dụ:
    .venv\\Scripts\\python scripts\\run_pipeline.py samples\\vietnamese.mkv --model small --language vi
    → dự án ở samples\\vietnamese.substudio\\ (project.db, cache\\audio.wav, exports\\vietnamese.srt/.vtt)
Chạy lại cùng lệnh: mở dự án cũ, dùng lại audio.wav, thay toàn bộ cue bằng kết quả mới.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.bootstrap import DEFAULT_MODELS_DIR, build_services  # noqa: E402
from app.domain.errors import AppError, OperationCancelled  # noqa: E402
from app.domain.models import Cue  # noqa: E402
from app.infra.asr.base import SUPPORTED_MODELS, default_model_for  # noqa: E402
from app.infra.subtitles.time_format import format_srt  # noqa: E402
from app.services.project_service import DB_NAME, ProjectContext  # noqa: E402
from app.services.segmentation import count_violations  # noqa: E402

LANGUAGES = {"auto": None, "vi": "vi", "en": "en"}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="SubStudio — chạy thử luồng tạo phụ đề qua lớp dịch vụ")
    p.add_argument("video", type=Path, help="Tệp video/âm thanh đầu vào")
    p.add_argument("--model", default=None, choices=SUPPORTED_MODELS,
                   help="Mặc định theo ngôn ngữ: vi → large-v3-turbo, còn lại → small")  # fmt: skip
    p.add_argument("--language", default="auto", choices=sorted(LANGUAGES))
    p.add_argument("--models-dir", type=Path, default=DEFAULT_MODELS_DIR, help="Thư mục mô hình (mặc định ./models)")
    p.add_argument("--project-dir", type=Path, default=None,
                   help="Thư mục dự án (mặc định: <thư mục video>/<tên video>.substudio)")  # fmt: skip
    p.add_argument("--show", type=int, default=10, help="Số cue in ra (mặc định 10)")
    p.add_argument("-v", "--verbose", action="store_true")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # console Windows mặc định cp1252
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parse_args(argv)
    if args.model is None:
        args.model = default_model_for(LANGUAGES[args.language])
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")  # fmt: skip

    services = build_services(models_dir=args.models_dir)
    video = args.video.resolve()
    project_dir = args.project_dir or video.parent / f"{video.stem}.substudio"
    ctx: ProjectContext | None = None
    last_message = [""]

    def on_progress(fraction: float | None, message: str) -> None:
        if fraction is None:
            print(f"\r  {message:<45}", end="", flush=True)
        else:
            print(f"\r  {message:<35} {fraction:6.1%}", end="", flush=True)
        last_message[0] = message

    try:
        if (project_dir / DB_NAME).is_file():
            ctx = services.projects.open_project(project_dir)
            print(f"Mở dự án có sẵn: {project_dir}")
        else:
            # B2: probe + kiểm tra âm thanh trước, rồi mới tạo thư mục dự án (đã gắn video).
            ctx = services.projects.create_project(project_dir, video.stem, services.media.probe_for_import(video))
            print(f"Tạo dự án mới: {project_dir}")
        media = ctx.repo.get_media() or services.media.import_media(ctx, video)  # dự án cũ chưa có video
        if media.path != video:
            print(f"Lưu ý: dự án đã gắn với video {media.path}, bỏ qua {video}.")
        print(f"Video: {media.path.name} | {media.duration_ms / 1000:.1f} s | {media.width}x{media.height} @ "
              f"{media.fps} fps | v={media.video_codec} a={media.audio_codec}")  # fmt: skip
        cached = services.media.has_cached_audio(ctx)

        result = services.transcription.run(ctx, args.model, LANGUAGES[args.language], on_progress=on_progress)
        print()
        exported = [services.export.export(ctx, fmt) for fmt in ("srt", "vtt")]
        segments = ctx.repo.get_segments(result.run.id or 0)
        rules = ctx.project.rules
        runs = ctx.repo.list_runs()
    except OperationCancelled:
        print("\nĐã hủy.", file=sys.stderr)
        return 130
    except AppError as exc:
        print(f"\nLỗi: {exc.user_message}", file=sys.stderr)
        if exc.detail:
            print(f"  (chi tiết: {exc.detail})", file=sys.stderr)
        return 1
    finally:
        if ctx is not None:
            ctx.close()

    cues = result.cues
    print(f"--- {min(args.show, len(cues))}/{len(cues)} cue đầu ---")
    for cue in cues[: args.show]:
        flag = "  [cần xem lại]" if cue.needs_review else ""
        print(f"{format_srt(cue.start_ms)} --> {format_srt(cue.end_ms)}  ({cue.cps:4.1f} cps)  "
              f"{cue.text.replace(chr(10), ' | ')}{flag}")  # fmt: skip
    for path in exported:
        print(f"Đã xuất: {path}")

    t = result.timings_ms
    audio_s = media.duration_ms / 1000
    raw = [Cue(None, s.start_ms, s.end_ms, s.text) for s in segments]
    before, after = count_violations(raw, rules), count_violations(cues, rules)

    def pct(v: dict[str, int], n: int) -> str:
        return f"{v['any']}/{n} ({v['any'] / n:.0%})" if n else "0/0"

    print("--- Số đo ---")
    print(f"Run #{result.run.id} ({len(runs)} lần chạy trong dự án) | mô hình={args.model} | ngôn ngữ chọn="
          f"{args.language} → nhận diện={result.run.language} | thời lượng={audio_s:.1f}s")  # fmt: skip
    print(f"Tách âm thanh={t['extract']}ms{' (cache)' if cached else ''} | Nạp mô hình={t['load']}ms | "
          f"Nhận dạng={t['asr']}ms | Phân đoạn={t['segmentation']}ms | Lưu={t['save']}ms")  # fmt: skip
    print(f"RTF (nhận dạng / thời lượng) = {t['asr'] / 1000 / audio_s:.3f}")
    print(f"RTF toàn bộ (run.elapsed_ms / thời lượng) = {(result.run.elapsed_ms or 0) / 1000 / audio_s:.3f}")
    print(f"Cue vi phạm quy tắc (không tính CPS): trước {pct(before, len(raw))} → sau {pct(after, len(cues))}")
    print(f"Cần xem lại (có từ p<0.5): {sum(c.needs_review for c in cues)}/{len(cues)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
