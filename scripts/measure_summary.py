"""Gộp nhiều CSV của measure.py: WER gộp = tổng lỗi / tổng từ, RTF = trung vị các lượt chạy.

    .venv\\Scripts\\python scripts\\measure_summary.py docs\\measurements\\*_v3-vi-r?.csv
"""

from __future__ import annotations

import csv
import glob
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

Row = dict[str, str]


def pooled(rows: list[Row], kind: str) -> float:
    """Tổng lỗi / tổng đơn vị tham chiếu; ``kind`` = ``wer`` hoặc ``cer``."""
    errors = sum(int(r[f"{kind}_{e}"]) for r in rows for e in "sdi")
    return errors / sum(int(r[f"{kind}_n"]) for r in rows)


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    patterns = sys.argv[1:] if argv is None else argv
    files = sorted({f for p in patterns for f in glob.glob(p)})
    by_model: dict[str, dict[str, list[Row]]] = defaultdict(lambda: defaultdict(list))
    for f in files:
        with Path(f).open(encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                by_model[r["model"]][r["clip"]].append(r)
    print("| Mô hình | Clip | Lượt | WER từng lượt | CER từng lượt | S/D/I (lượt 1) | RTF từng lượt | RTF trung vị |")
    print("|---|---|---|---|---|---|---|---|")
    for model, clips in by_model.items():
        for clip, rs in clips.items():
            rtfs = [float(r["rtf"]) for r in rs]
            print(f"| {model} | {clip} | {len(rs)} | " + ", ".join(f"{float(r['wer']):.1%}" for r in rs) + " | "
                  + ", ".join(f"{float(r['cer']):.1%}" for r in rs) + " | "
                  + "/".join(rs[0][f"wer_{e}"] for e in "sdi") + " | " + ", ".join(f"{x:.2f}" for x in rtfs)
                  + f" | {median(rtfs):.2f} |")  # fmt: skip
    print("\n| Mô hình | WER gộp | CER gộp | RTF gộp (trung vị từng clip, theo thời lượng) |\n|---|---|---|---|")
    for model, clips in by_model.items():
        rows = [r for rs in clips.values() for r in rs]
        duration = {c: float(rs[0]["duration_s"]) for c, rs in clips.items()}
        rtf = sum(median(float(r["rtf"]) for r in rs) * duration[c] for c, rs in clips.items()) / sum(duration.values())
        print(f"| {model} | {pooled(rows, 'wer'):.1%} | {pooled(rows, 'cer'):.1%} | {rtf:.2f} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
