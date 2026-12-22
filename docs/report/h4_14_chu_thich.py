"""Hình 4.14: đánh số vùng ①–⑤ trên ảnh chụp màn hình biên tập. Cần Pillow (không thuộc phụ thuộc của ứng dụng)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
REGIONS = [  # (số, khung x0 y0 x1 y1, góc đặt số)
    ("1", (8, 148, 721, 418), (40, 180)),
    ("2", (724, 148, 1576, 418), (1535, 385)),
    ("3", (8, 424, 1576, 574), (1535, 465)),
    ("4", (3, 584, 1580, 852), (1535, 655)),
    ("5", (3, 857, 1580, 889), (460, 873)),
]
# Ảnh nền là bản đã che đường dẫn cá nhân (hinh/che_duong_dan.py).
img = Image.open(HERE / "hinh" / "h5_08_bang-kiem-tra.png").convert("RGB")
draw = ImageDraw.Draw(img)
font = ImageFont.truetype("arialbd.ttf", 26)
for num, box, (cx, cy) in REGIONS:
    draw.rectangle(box, outline=(200, 0, 0), width=3)
    r = 15 if num == "5" else 20
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(200, 0, 0))
    draw.text((cx, cy), num, fill="white", font=font, anchor="mm")
img.save(HERE / "h4_14_man_hinh_chinh.png", dpi=(200, 200))
