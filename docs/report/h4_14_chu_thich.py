"""Hình 4.14: đánh số vùng ①–⑤ trên ảnh màn hình biên tập v1.1. Cần Pillow (không thuộc phụ thuộc của ứng dụng).

Ảnh và toạ độ vùng do ``scripts/chup_giao_dien.py --full`` tạo (dự án mẫu, không có đường dẫn cá nhân):
① khung video + dạng sóng + điều khiển phát · ② bảng phụ đề · ③ khung sửa dòng · ④ bảng Kiểm tra phụ đề · ⑤ thanh trạng thái.
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
SHOTS = HERE.parent / "screenshots" / "v1.1"
LOGICAL_WIDTH = 1440  # SIZE của cửa sổ trong chup_giao_dien.py; ảnh grab() theo điểm ảnh thật (tỉ lệ màn hình)

img = Image.open(SHOTS / "v11_bien_tap_sang.png").convert("RGB")
k = img.width / LOGICAL_WIDTH
regions = json.loads((SHOTS / "vung_h4_14.json").read_text(encoding="utf-8"))
draw = ImageDraw.Draw(img)
font = ImageFont.truetype("arialbd.ttf", round(22 * k))
for num, (x0, y0, x1, y1) in regions.items():
    box = [round(v * k) for v in (x0 + 2, y0 + 2, x1 - 2, y1 - 2)]
    draw.rectangle(box, outline=(200, 0, 0), width=max(3, round(3 * k)))
    r = round((12 if num == "5" else 17) * k)
    cx = box[2] - r - round(8 * k) if num != "5" else box[0] + round(420 * k)
    cy = box[1] + r + round(8 * k) if num != "5" else (box[1] + box[3]) // 2
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(200, 0, 0))
    draw.text((cx, cy), num, fill="white", font=font, anchor="mm")
img.save(HERE / "h4_14_man_hinh_chinh.png", dpi=(200, 200))
print("Đã lưu", HERE / "h4_14_man_hinh_chinh.png", img.size)
