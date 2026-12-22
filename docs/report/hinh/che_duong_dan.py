"""Che đường dẫn máy cá nhân trong ảnh chụp dùng cho báo cáo. Ảnh gốc ở docs/screenshots giữ nguyên.
Chạy: python che_duong_dan.py (cần Pillow)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
SRC = HERE.parent.parent / "screenshots"
FONT = ImageFont.truetype("segoeui.ttf", 15)

def status(img, text):  # thanh trạng thái ở đáy cửa sổ
    w, h = img.size
    d = ImageDraw.Draw(img)
    bg = (243, 243, 243)
    d.rectangle((2, h - 31, 1540, h - 6), fill=bg)
    d.text((4, h - 18), text, fill=(0, 0, 0), font=FONT, anchor="lm")

def field(img, box, text, bg=None):
    d = ImageDraw.Draw(img)
    bg = bg or img.getpixel((box[2] - 3, (box[1] + box[3]) // 2))
    d.rectangle(box, fill=bg)
    d.text((box[0] + 2, (box[1] + box[3]) // 2), text, fill=(0, 0, 0), font=FONT, anchor="lm")

jobs = {
    "h5_07b_sau-khi-sua": lambda im: status(im, "Đã xuất: …\\Bản tin thử\\exports\\tc17.srt"),
    "h5_09_loi-nghiem-trong": lambda im: status(im, "Đã mở dự án …\\Dự án của tôi\\Bản tin thử"),
    "h5_08_bang-kiem-tra": lambda im: status(im, "Đã mở dự án …\\Dự án của tôi\\Bản tin thử"),
}
def du_an_moi(im):
    field(im, (95, 58, 566, 80), "…\\Video thử\\bản tin hôm nay.mkv")
    field(im, (95, 138, 573, 160), "…\\Dự án của tôi")
    d = ImageDraw.Draw(im)
    bg = im.getpixel((690, 195))
    d.rectangle((12, 192, 690, 213), fill=bg)
    d.text((14, 203), "…\\Dự án của tôi\\Bản tin thử 2", fill=(120, 120, 120), font=FONT, anchor="lm")
jobs["h5_02_du-an-moi"] = du_an_moi
for name, fn in jobs.items():
    im = Image.open(SRC / f"{name}.png").convert("RGB")
    fn(im)
    im.save(HERE / f"{name}.png", dpi=(200, 200))
