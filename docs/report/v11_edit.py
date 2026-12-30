"""Sửa có ghi sổ: mỗi lần R(file, cũ, mới) chép câu cũ/mới vào V11_CAU_DA_SUA.md (chỉ với MoDau/C1/C2/KetLuan)."""
import sys
from pathlib import Path
HERE = Path(__file__).parent
LOG = HERE / "V11_CAU_DA_SUA.md"
TRACK = {"MoDau", "C1", "C2", "KetLuan"}

def R(name: str, old: str, new: str, where: str) -> None:
    p = HERE / "chapters" / f"{name}.md"
    s = p.read_text(encoding="utf-8")
    if s.count(old) != 1:
        sys.exit(f"{name}: tìm thấy {s.count(old)} lần: {old[:70]}")
    p.write_text(s.replace(old, new), encoding="utf-8")
    if name in TRACK:
        if not LOG.exists():
            LOG.write_text("# Các câu đã sửa ở MoDau, C1, C2, KetLuan cho v1.1\n\n"
                           "Chỉ sửa câu nói về trạng thái chức năng, số liệu và giới hạn. Mỗi mục: vị trí, câu cũ, câu mới.\n",
                           encoding="utf-8")
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"\n## {name} — {where}\n\n**Cũ:** {old.strip()}\n\n**Mới:** {new.strip() or '(xóa)'}\n")
