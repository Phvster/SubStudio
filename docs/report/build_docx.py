"""Dựng docs/report/BaoCao_SubStudio.docx từ chapters/*.md theo VIET_BAO_CAO.md mục 2 và 5.

Cần python-docx (không thuộc phụ thuộc của ứng dụng). Chạy xong thì dùng update_docx.py (Word qua COM)
để cập nhật mục lục, danh mục và đếm trang.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

HERE = Path(__file__).parent
CH = HERE / "chapters"
SHOTS = HERE.parent / "screenshots"
ORDER = ["MoDau", "C1", "C2", "C3", "C4", "C5", "KetLuan", "TLTK_nhap", "PL"]
FONT = "Times New Roman"
PORTRAIT_W, PORTRAIT_H = 16.0, 25.2  # vùng chữ A4 với lề 3/2/2/2,5 cm
LAND_W, LAND_H = 24.7, 14.5
LANDSCAPE = {"4.15"}  # chỉ hình này không đạt chữ ≥ 8 pt khi rộng 16 cm
TARGET_PT = 8.5  # cỡ chữ in ra của sơ đồ PlantUML
# v1.1: gọn trang. "--layout v10" dựng lại kiểu v1.0 để so số trang.
COMPACT = "--layout" not in sys.argv or sys.argv[sys.argv.index("--layout") + 1] != "v10"
UML_SCALED = {"3.1", "3.5", "3.6", "4.6", "4.7", "4.8", "4.9", "4.10", "4.11", "4.12"}  # ~80% bề rộng, chữ ≥ 7 pt
UML_FRACTION, UML_MIN_PT = 0.80, 7.0
SHOT_MAX_W = 14.0  # ảnh chụp màn hình rộng tối đa 14 cm
MAX_H = {  # chiều cao tối đa (cm) khi in dọc
    "1.1": 13, "3.1": 12, "3.2": 5, "3.3": 6, "3.4": 9.5, "3.5": 17, "3.6": 18, "3.7": 9.5,
    "4.1": 9.5, "4.2": 8.5, "4.3": 9, "4.4": 10, "4.6": 10, "4.8": 10, "4.9": 10.5, "4.10": 11,
    "4.11": 13, "4.12": 9, "4.14": 9, "5.2": 5.5, "5.3": 4, "5.4": 8, "5.5": 8, "5.6": 8, "5.7": 8,
    "5.8": 8, "5.9": 8, "5.10": 8, "5.11": 7,
}
V11 = HERE.parent / "screenshots" / "v1.1"  # ảnh chụp lại cho v1.1 (scripts/chup_giao_dien.py --full)
SHOT = {"5.2": V11 / "h5_02_du-an-moi.png", "5.3": V11 / "h5_03_cau-hinh-nhan-dang.png",
        "5.4": V11 / "h5_04_tien-trinh.png", "5.5": V11 / "h5_06_phat-dong-bo.png",
        "5.6": V11 / "h5_07b_sau-khi-sua.png", "5.7": V11 / "h5_09_loi-nghiem-trong.png",
        "5.8": V11 / "h5_13b_srt-vlc.png", "5.9": V11 / "v11_tim_thay.png",
        "5.10": V11 / "v11_bien_tap_toi.png", "5.11": HERE / "h5_9_wer_rtf.png"}
ABBR = [("AI", "Trí tuệ nhân tạo (Artificial Intelligence)"), ("ASR", "Nhận dạng giọng nói tự động (Automatic Speech Recognition)"),
        ("ASS", "Advanced SubStation Alpha, định dạng phụ đề có định kiểu"), ("BR", "Quy tắc nghiệp vụ (Business Rule)"),
        ("CER", "Tỷ lệ lỗi ký tự (Character Error Rate)"), ("CPS", "Số ký tự trên giây (Characters Per Second)"),
        ("CPU", "Bộ xử lý trung tâm"), ("CSDL", "Cơ sở dữ liệu"), ("FR", "Yêu cầu chức năng (Functional Requirement)"),
        ("GPU", "Bộ xử lý đồ họa"), ("NFC", "Dạng chuẩn hóa Unicode tổ hợp (Normalization Form C)"),
        ("NFR", "Yêu cầu phi chức năng (Non-Functional Requirement)"), ("RTF", "Hệ số thời gian thực (Real-Time Factor)"),
        ("SRT", "Định dạng phụ đề SubRip"), ("TC", "Ca kiểm thử (Test Case)"), ("UC", "Ca sử dụng (Use Case)"),
        ("UI", "Giao diện người dùng (User Interface)"), ("UML", "Ngôn ngữ mô hình hóa thống nhất (Unified Modeling Language)"),
        ("US", "Câu chuyện người dùng (User Story)"), ("VAD", "Phát hiện tiếng nói (Voice Activity Detection)"),
        ("VTT", "Định dạng phụ đề WebVTT"), ("WER", "Tỷ lệ lỗi từ (Word Error Rate)")]


def image_for(num: str) -> Path | None:
    if num in SHOT:
        return SHOT[num]
    if num == "4.14":
        return HERE / "h4_14_man_hinh_chinh.png"
    a, b = num.split(".")
    hits = sorted(HERE.glob(f"h{a}_{b}_*.png"))
    return hits[0] if hits else None


# ------------------------------------------------------------------ định dạng chung

def set_font(style, size: float, bold=False, italic=False, name=FONT) -> None:
    style.font.name = name
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(k), name)
    for k in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):  # theme ghi đè tên font
        rfonts.attrib.pop(qn(k), None)
    color = rpr.find(qn("w:color"))
    if color is not None:
        for k in ("w:themeColor", "w:themeShade", "w:themeTint"):
            color.attrib.pop(qn(k), None)


def para_style(doc, name: str, size=13.0, bold=False, italic=False, align=None, before=0, after=6, line=1.3,
               indent=0.0, keep_next=False, font=FONT):
    st = doc.styles[name] if name in [s.name for s in doc.styles] else doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    set_font(st, size, bold, italic, font)
    pf = st.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(before), Pt(after), line
    pf.first_line_indent = Cm(indent)
    if align is not None:
        pf.alignment = align
    pf.keep_with_next = keep_next
    return st


def setup(doc) -> None:
    normal = para_style(doc, "Normal", align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=1.0)
    normal.paragraph_format.widow_control = True
    h1 = para_style(doc, "Heading 1", 14, True, align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=18, keep_next=True)
    h1.paragraph_format.page_break_before = True
    h1.font.all_caps = True
    para_style(doc, "Heading 2", 13, True, align=WD_ALIGN_PARAGRAPH.LEFT, before=12, after=6, keep_next=True)
    para_style(doc, "Heading 3", 13, True, True, align=WD_ALIGN_PARAGRAPH.LEFT, before=6, after=6, keep_next=True)
    para_style(doc, "Front Title", 14, True, align=WD_ALIGN_PARAGRAPH.CENTER, after=18, keep_next=True)
    para_style(doc, "Caption Figure", 12, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, before=3, after=12, line=1.0)
    para_style(doc, "Caption Table", 12, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, before=6, after=3, line=1.0,
               keep_next=True)
    para_style(doc, "Caption Code", 12, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, before=3, after=12, line=1.0)
    para_style(doc, "Figure", 13, align=WD_ALIGN_PARAGRAPH.CENTER, before=6, after=0, line=1.0, keep_next=True)
    para_style(doc, "Code", 10, align=WD_ALIGN_PARAGRAPH.LEFT, before=6, after=3, line=1.0, keep_next=True, font="Consolas")
    para_style(doc, "Table Text", 12, align=WD_ALIGN_PARAGRAPH.LEFT, after=0, line=1.0)
    para_style(doc, "List Text", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    para_style(doc, "Reference", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    for name in ("TOC 1", "TOC 2", "TOC 3", "Table of Figures"):
        st = para_style(doc, name, 12, align=WD_ALIGN_PARAGRAPH.LEFT, after=2, line=1.0)
        st.paragraph_format.left_indent = Cm({"TOC 2": 0.6, "TOC 3": 1.2}.get(name, 0))
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(3), Cm(2), Cm(2), Cm(2.5)


def shade(par, fill="F2F2F2") -> None:
    ppr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def add_field(par, instr: str, placeholder: str = "") -> None:
    def fld(t):
        r = OxmlElement("w:r")
        f = OxmlElement("w:fldChar")
        f.set(qn("w:fldCharType"), t)
        r.append(f)
        par._p.append(r)
    fld("begin")
    r = OxmlElement("w:r")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    r.append(it)
    par._p.append(r)
    fld("separate")
    if placeholder:
        par.add_run(placeholder)
    fld("end")


def page_numbers(section, fmt: str | None, start: int | None) -> None:
    sectpr = section._sectPr
    pg = sectpr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        sectpr.append(pg)
    if fmt:
        pg.set(qn("w:fmt"), fmt)
    if start is not None:
        pg.set(qn("w:start"), str(start))


def footer_page(section) -> None:
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    add_field(p, "PAGE", "1")


def new_section(doc, landscape: bool):
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    pg = sec._sectPr.find(qn("w:pgNumType"))  # mục mới chép thuộc tính mục trước: bỏ "bắt đầu lại từ 1"
    if pg is not None and pg.get(qn("w:start")) is not None:
        del pg.attrib[qn("w:start")]
    if landscape:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Cm(29.7), Cm(21)
        sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(2), Cm(2.5), Cm(3), Cm(2)
    else:
        sec.orientation = WD_ORIENT.PORTRAIT
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(3), Cm(2), Cm(2), Cm(2.5)
    return sec


# ------------------------------------------------------------------ chữ trong đoạn

INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\*[^*\s][^*]*\*)")


def add_inline(par, text: str, base_bold=False) -> None:
    for tok in INLINE.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            add_inline(par, tok[2:-2], base_bold=True)
        elif tok.startswith("`") and tok.endswith("`"):
            r = par.add_run(tok[1:-1])
            r.bold = base_bold or None
            r.font.name = "Consolas"
            r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), "Consolas")
            r.font.size = Pt(11)
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            par.add_run(tok[1:-1]).italic = True
        else:
            r = par.add_run(tok)
            if base_bold:
                r.bold = True


# ------------------------------------------------------------------ khối

def add_code(doc, lines: list[str]) -> None:
    longest = max((len(l) for l in lines), default=0)
    size = 10.0 if longest <= 74 else max(7.5, 10.0 * 74 / longest)
    p = doc.add_paragraph(style="Code")
    shade(p)
    p.paragraph_format.keep_together = True
    for i, line in enumerate(lines):
        r = p.add_run(line)
        r.font.size = Pt(size)
        if i < len(lines) - 1:
            r.add_break(WD_BREAK.LINE)


def add_table(doc, rows: list[list[str]], width_cm: float) -> None:
    n = max(map(len, rows))
    rows = [r + [""] * (n - len(r)) for r in rows]
    plain = lambda s: re.sub(r"[`*]", "", s)
    weights = [max(math.sqrt(sum(len(plain(r[i])) for r in rows)),
                   max(max((len(w) for w in plain(r[i]).split()), default=1) for r in rows) * 1.1) for i in range(n)]
    widths = [width_cm * w / sum(weights) for w in weights]
    if COMPACT and n == 2 and plain(rows[0][0]).strip() == "Trường":  # Bảng 3.4–3.8
        widths = [3.4, width_cm - 3.4]
    t = doc.add_table(rows=len(rows), cols=n)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for ri, r in enumerate(rows):
        row = t.rows[ri]
        if ri == 0:
            trpr = row._tr.get_or_add_trPr()
            h = OxmlElement("w:tblHeader")
            h.set(qn("w:val"), "true")
            trpr.append(h)
        if len(rows) <= (8 if COMPACT else 15) and ri < len(rows) - 1:  # bảng ngắn: không tách sang hai trang
            for c in row.cells:
                for q in c.paragraphs:
                    q.paragraph_format.keep_with_next = True
        cant = OxmlElement("w:cantSplit")
        row._tr.get_or_add_trPr().append(cant)
        for ci, txt in enumerate(r):
            cell = row.cells[ci]
            cell.width = Cm(widths[ci])
            p = cell.paragraphs[0]
            p.style = doc.styles["Table Text"]
            add_inline(p, txt.strip(), base_bold=(ri == 0))
            if ri == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph(style="Table Text").paragraph_format.space_after = Pt(6)


def add_figure(doc, num: str, landscape: bool) -> None:
    path = image_for(num)
    if path is None or not path.exists():
        raise FileNotFoundError(f"Không có ảnh cho Hình {num}")
    w_px, h_px = Image.open(path).size
    max_w, max_h = (LAND_W, LAND_H) if landscape else (PORTRAIT_W, PORTRAIT_H - 3)
    puml = path.with_suffix(".puml")
    if puml.exists():  # sơ đồ: thu nhỏ tới mức chữ còn TARGET_PT, không nhỏ hơn
        src = puml.read_text(encoding="utf-8")
        fs = int(m.group(1)) if (m := re.search(r"defaultFontSize (\d+)", src)) else 14
        dpi = int(m.group(1)) if (m := re.search(r"dpi (\d+)", src)) else 96
        w = w_px / dpi * 2.54 * (UML_MIN_PT if COMPACT else TARGET_PT) / fs  # v1.1: mọi sơ đồ chữ 7 pt
        if COMPACT and num in UML_SCALED:
            w = min(w, UML_FRACTION * PORTRAIT_W)
            w = max(w, w_px / dpi * 2.54 * UML_MIN_PT / fs)  # không để chữ nhỏ hơn 7 pt
    else:
        w = MAX_H.get(num, 12) * w_px / h_px
        if COMPACT:
            w = min(w, SHOT_MAX_W)
    if landscape:
        w = max_w
    w = min(w, max_w, max_h * w_px / h_px)
    p = doc.add_paragraph(style="Figure")
    p.paragraph_format.first_line_indent = Cm(0)
    p.add_run().add_picture(str(path), width=Cm(w))


# ------------------------------------------------------------------ phần đầu

def front_matter(doc) -> None:
    sec0 = doc.sections[0]
    p = doc.add_paragraph(style="Front Title")
    p.add_run("BÌA")

    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    page_numbers(sec, "lowerRoman", 1)
    footer_page(sec)
    sec0.footer.is_linked_to_previous = False

    def title(text, first=False):
        p = doc.add_paragraph(style="Front Title")
        if not first:
            p.paragraph_format.page_break_before = True
        p.add_run(text)

    title("NHẬN XÉT CỦA GIÁO VIÊN HƯỚNG DẪN", first=True)
    title("LỜI CẢM ƠN")
    title("MỤC LỤC")
    add_field(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u', "Nhấn F9 để cập nhật mục lục.")
    title("DANH MỤC TỪ VIẾT TẮT")
    add_table(doc, [["Viết tắt", "Ý nghĩa"]] + [[a, b] for a, b in ABBR], 14)
    for k, (head, style) in enumerate((("DANH MỤC HÌNH", "Caption Figure"), ("DANH MỤC BẢNG", "Caption Table"),
                                        ("DANH MỤC ĐOẠN MÃ", "Caption Code"))):
        title(head, first=False)
        if k:
            doc.paragraphs[-1].paragraph_format.page_break_before = False
            doc.paragraphs[-1].paragraph_format.space_before = Pt(18)
        add_field(doc.add_paragraph(), f'TOC \\h \\z \\t "{style},1"', "Nhấn F9 để cập nhật.")
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    page_numbers(sec, "decimal", 1)


# ------------------------------------------------------------------ thân

CAPTION = re.compile(r"^\*(Hình|Bảng|Đoạn mã) ([\dA-C]+\.\d+)\. (.+)\*$")


def body(doc) -> None:
    portrait_landscape = {"in_land": False}
    for name in ORDER:
        lines = (CH / f"{name}.md").read_text(encoding="utf-8").split("\n")
        i, prev_kind = 0, None
        while i < len(lines):
            line = lines[i]
            if line.startswith("#"):
                level = len(line) - len(line.lstrip("#"))
                text = line[level:].strip()
                if name == "TLTK_nhap":
                    text = "TÀI LIỆU THAM KHẢO"
                doc.add_paragraph(text, style=f"Heading {min(level, 3)}")
                prev_kind = "h"
            elif line.startswith("```"):
                j = i + 1
                while not lines[j].startswith("```"):
                    j += 1
                add_code(doc, lines[i + 1:j])
                i, prev_kind = j, "code"
            elif line.startswith("|"):
                j = i
                rows = []
                while j < len(lines) and lines[j].startswith("|"):
                    cells = lines[j].strip().strip("|").split("|")
                    if not all(set(c.strip()) <= set("-: ") for c in cells):
                        rows.append(cells)
                    j += 1
                add_table(doc, rows, 16)
                i, prev_kind = j - 1, "table"
            elif m := CAPTION.match(line.strip()):
                kind, num, _ = m.groups()
                text = line.strip()[1:-1].replace("`", "")
                if kind == "Hình" and prev_kind != "code":
                    land = num in LANDSCAPE
                    if land:
                        new_section(doc, True)
                    add_figure(doc, num, land)
                    doc.add_paragraph(text, style="Caption Figure")
                    if land:
                        new_section(doc, False)
                else:
                    style = {"Hình": "Caption Figure", "Bảng": "Caption Table", "Đoạn mã": "Caption Code"}[kind]
                    doc.add_paragraph(text, style=style)
                prev_kind = "cap"
            elif line.strip() == "":
                pass
            elif re.match(r"^\s*- ", line):
                p = doc.add_paragraph(style="List Text")
                p.paragraph_format.first_line_indent = Cm(-0.5)
                p.paragraph_format.left_indent = Cm(1.5)
                p.add_run("–\u00a0")
                add_inline(p, re.sub(r"^\s*- ", "", line))
                prev_kind = "p"
            elif m := re.match(r"^(\d+)\. (.*)", line):
                p = doc.add_paragraph(style="List Text")
                p.paragraph_format.first_line_indent = Cm(-0.6)
                p.paragraph_format.left_indent = Cm(1.6)
                p.add_run(f"{m.group(1)}.\u00a0")
                add_inline(p, m.group(2))
                prev_kind = "p"
            elif name == "TLTK_nhap" and line.startswith("["):
                p = doc.add_paragraph(style="Reference")
                p.paragraph_format.first_line_indent = Cm(-1)
                p.paragraph_format.left_indent = Cm(1)
                add_inline(p, line)
            else:
                p = doc.add_paragraph()
                add_inline(p, line)
                prev_kind = "p"
            i += 1


def main() -> None:
    doc = Document()
    setup(doc)
    front_matter(doc)
    body(doc)
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a != "v10"]
    out = HERE / (args[0] if args else "BaoCao_SubStudio_v1.1.docx")
    doc.save(out)
    print("Đã ghi", out)


if __name__ == "__main__":
    main()
