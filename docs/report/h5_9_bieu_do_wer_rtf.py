"""Hình 5.9: WER gộp và RTF của 3 mô hình, đọc thẳng từ CSV Vòng 3. Cần matplotlib (không thuộc phụ thuộc của ứng dụng).

Cách gộp giống scripts/measure_summary.py: WER = tổng lỗi / tổng từ; RTF = trung vị từng clip, trọng số theo thời lượng.
"""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
MODELS = ["small", "medium", "large-v3-turbo"]
rows = defaultdict(lambda: defaultdict(list))
for f in sorted((HERE.parent / "measurements").glob("*_v3-vi-r?.csv")):
    with f.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            rows[r["model"]][r["clip"]].append(r)
wer, rtf = [], []
for m in MODELS:
    allr = [r for rs in rows[m].values() for r in rs]
    wer.append(100 * sum(int(r[f"wer_{e}"]) for r in allr for e in "sdi") / sum(int(r["wer_n"]) for r in allr))
    dur = {c: float(rs[0]["duration_s"]) for c, rs in rows[m].items()}
    rtf.append(sum(median(float(r["rtf"]) for r in rs) * dur[c] for c, rs in rows[m].items()) / sum(dur.values()))

plt.rcParams.update({"font.family": "Arial", "font.size": 11})
fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.9), dpi=200)
for ax, vals, title, fmt, top in (
    (axes[0], wer, "WER gộp (%), thấp hơn là tốt hơn", "{:.1f}", 24),
    (axes[1], rtf, "RTF, thấp hơn là nhanh hơn", "{:.2f}", 1.15),
):
    bars = ax.bar(MODELS, vals, width=0.55, color=["#9a9a9a", "#9a9a9a", "#1f5fa8"])
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + top * 0.015, fmt.format(v).replace(".", ","), ha="center", va="bottom")
    ax.set_title(title, fontsize=10.5)
    ax.set_ylim(0, top)
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0, labelsize=9.5)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
axes[1].axhline(1, color="#b00000", lw=1.2, ls="--")
axes[1].text(-0.35, 1.02, "ngưỡng NFR-02: RTF = 1", color="#b00000", fontsize=9)
fig.tight_layout(w_pad=2.5)
fig.savefig(HERE / "h5_9_wer_rtf.png")
print([round(x, 1) for x in wer], [round(x, 2) for x in rtf])
