"""Mở tệp docx (đối số 1, mặc định BaoCao_SubStudio_v1.1.docx) bằng Word (COM), cập nhật mục lục và danh mục, lưu lại, xuất PDF và đếm trang.

Cần Microsoft Word và pywin32. Đối số 2 (tùy chọn): đường dẫn PDF đầu ra.
"""
import re
import sys
from pathlib import Path

import win32com.client

HERE = Path(__file__).parent
DOCX = (HERE / (sys.argv[1] if len(sys.argv) > 1 else "BaoCao_SubStudio_v1.1.docx")).resolve()
PDF = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else DOCX.with_suffix(".pdf")

word = win32com.client.DispatchEx("Word.Application")
word.Visible = False
word.DisplayAlerts = 0
try:
    doc = word.Documents.Open(str(DOCX))
    doc.Repaginate()
    for _ in range(2):  # lần hai để số trang trong mục lục đúng sau khi mục lục đã dài ra
        for toc in doc.TablesOfContents:
            toc.Update()
        doc.Fields.Update()
        doc.Repaginate()
    doc.Save()
    total = doc.ComputeStatistics(2)
    print("TONG_TRANG", total)
    heads = []
    for p in doc.Paragraphs:
        style = str(p.Style.NameLocal)
        if style in ("Heading 1", "Front Title") or style.startswith("Heading 1"):
            txt = p.Range.Text.strip()
            if txt:
                heads.append((txt[:60], p.Range.Information(3), style))
    for t, pg, st in heads:
        print("MUC", pg, st, t)
    print("ANH", doc.InlineShapes.Count)
    text = doc.Content.Text
    for bad in ("TODO", "Hình ?", "[?]", "Error! Reference", "Lỗi! Không", "No table of figures", "Không tìm thấy mục"):
        if bad in text:
            print("CON_LOI", bad, text.count(bad))
    for toc in doc.TablesOfContents:
        print("TOC_DONG", toc.Range.Paragraphs.Count)
    doc.ExportAsFixedFormat(str(PDF), 17)
    doc.Close(False)
finally:
    word.Quit()
