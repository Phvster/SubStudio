"""Đếm số lần ngắt DÒNG rơi vào giữa từ ghép tiếng Việt, trước/sau khi bật tách từ (Vòng 3, Phần D).

Dùng lại segment/word đã lưu của các lần nhận dạng trong dự án (không nhận dạng lại), phân đoạn hai lần: không có và có
``UndertheseaCompoundDetector``. Từ ghép được xác định bằng chính underthesea (thước đo = công cụ → kết quả "sau" là cận
dưới lạc quan; báo cáo cần ghi rõ). Chỉ đọc CSDL.

    .venv\\Scripts\\python scripts\\compound_breaks.py "samples\\vietnamese.substudio" "C:\\...\\Bản tin hôm nay"
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models import Cue  # noqa: E402
from app.infra.nlp.compound_detector import UndertheseaCompoundDetector  # noqa: E402
from app.infra.storage.sqlite_repository import SqliteProjectRepository  # noqa: E402
from app.services.segmentation import build_cues, count_violations  # noqa: E402


def split_breaks(cues: list[Cue], detector: UndertheseaCompoundDetector) -> tuple[int, int, list[str]]:
    """(số cue 2 dòng, số cue có ngắt dòng giữa từ ghép, ví dụ)."""
    two_lines, bad, examples = 0, 0, []
    for cue in cues:
        lines = cue.text.split("\n")
        if len(lines) != 2:
            continue
        two_lines += 1
        top, bottom = lines[0].split(), lines[1].split()
        if len(top) in detector.glued_breaks(top + bottom):
            bad += 1
            examples.append(f"{top[-1]} | {bottom[0]}")
    return two_lines, bad, examples


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("projects", nargs="+", type=Path)
    args = p.parse_args(argv)
    detector = UndertheseaCompoundDetector()
    if not detector.available:
        print("Không có underthesea.", file=sys.stderr)
        return 1
    total = [0, 0, 0]
    print(f"{'dự án':<28}{'run':>4} {'mô hình':<16}{'cue 2 dòng':>11}{'ghép trước':>11}{'ghép sau':>9}  vi phạm trước→sau")
    for folder in args.projects:
        db = folder / "project.db"
        conn = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)  # chỉ đọc
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        conn.close()
        repo = SqliteProjectRepository.open(db) if version >= 3 else None
        if repo is None:
            print(f"{folder}: lược đồ v{version} — mở bằng ứng dụng một lần để nâng cấp.", file=sys.stderr)
            continue
        try:
            rules, media = repo.get_project().rules, repo.get_media()
            duration = media.duration_ms if media else None
            for run in repo.list_runs():
                segments = repo.get_segments(run.id) if run.id is not None else []
                if not segments:
                    continue
                before = build_cues(segments, rules, duration)
                after = build_cues(segments, rules, duration, compounds=detector)
                n2b, bad_b, ex_b = split_breaks(before, detector)
                n2a, bad_a, ex_a = split_breaks(after, detector)
                vb, va = count_violations(before, rules)["any"], count_violations(after, rules)["any"]
                print(f"{folder.name[:27]:<28}{run.id:>4} {run.model_name:<16}{n2b:>11}{bad_b:>11}{bad_a:>9}  {vb}→{va}")
                if ex_b or ex_a:
                    print(f"{'':<34}trước: {', '.join(ex_b) or '—'}   sau: {', '.join(ex_a) or '—'}")
                total[0] += n2b
                total[1] += bad_b
                total[2] += bad_a
        finally:
            repo.close()
    print(f"\nTổng: {total[0]} cue 2 dòng · ngắt giữa từ ghép {total[1]} → {total[2]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
