"""Thống kê thời gian & thao tác sửa phụ đề của một dự án (đọc bảng edit_log) — số liệu cho mục 5.5.2.

    .venv\\Scripts\\python scripts\\edit_stats.py "samples\\vietnamese.substudio"
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.errors import AppError  # noqa: E402
from app.services.editing_service import summarize_edit_log  # noqa: E402
from app.services.project_service import ProjectService  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project", type=Path)
    p.add_argument("--idle-gap-s", type=int, default=120, help="Quãng nghỉ dài hơn mức này không tính (giây)")
    args = p.parse_args(argv)
    try:
        ctx = ProjectService().open_project(args.project)
    except AppError as exc:
        print(f"Lỗi: {exc.user_message}", file=sys.stderr)
        return 1
    try:
        st = summarize_edit_log(ctx.repo.list_edit_log(), idle_gap_ms=args.idle_gap_s * 1000)
        cues = ctx.repo.list_cues()
        media = ctx.repo.get_media()
    finally:
        ctx.close()
    if st.first_ms is None:
        print("Dự án chưa có thao tác sửa nào.")
        return 0
    fmt = "%Y-%m-%d %H:%M:%S"
    print(f"Từ {datetime.fromtimestamp(st.first_ms / 1000):{fmt}} đến {datetime.fromtimestamp(st.last_ms / 1000):{fmt}}")
    print(f"Thời gian từ thao tác đầu tới cuối: {st.span_ms / 1000:.0f} s; làm việc thực (bỏ nghỉ > {args.idle_gap_s} s): "
          f"{st.active_ms / 1000:.0f} s")
    if media:
        print(f"Tỉ lệ thời gian sửa / thời lượng video: {st.active_ms / media.duration_ms:.1f}×")
    print(f"Thao tác: {st.actions} (hoàn tác {st.undos}, làm lại {st.redos})")
    for command, n in sorted(st.by_command.items(), key=lambda kv: -kv[1]):
        print(f"  {command}: {n}")
    edited = sum(c.is_edited for c in cues)
    print(f"Dòng đã sửa: {edited}/{len(cues)} · còn ⚠: {sum(c.needs_review for c in cues)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
