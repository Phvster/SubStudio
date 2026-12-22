# Hướng dẫn viết và dựng báo cáo SubStudio

Tệp đi kèm: `DAN_Y.md` (dàn ý đầy đủ, Phần IV là khung viết; số trang ghi ở tiêu đề từng mục).
Nguồn số liệu duy nhất: `FACTS.md`, `REQUIREMENTS.md`, `TEST_CASES.md`, `KET_QUA_TONG_HOP.md`, `BAO_CAO_VONG2.md`, `devlog.md`.
Mục 4 của `BAO_CAO_VONG3.md` ("Những điều báo cáo cần viết đúng") là luật bắt buộc.

## 1. Phân công
| Phần | Người viết | Ghi chú |
|---|---|---|
| Chương 3, 4, 5, Phụ lục A–C | Claude Code | Có mã và dữ kiện, viết vào `docs/report/chapters/C3.md`, `C4.md`, `C5.md`, `PL.md` |
| Mở đầu, Chương 1, Chương 2, Kết luận, Tài liệu tham khảo | Claude web | Người dùng chép vào `docs/report/chapters/` |
| Dựng tệp Word, đối chiếu số liệu, đánh số | Claude Code | Sau khi đủ các chương |
| Bìa, Lời cảm ơn, Nhận xét GVHD | Người dùng | Theo mẫu khoa |

## 2. Định dạng (theo 3 báo cáo mẫu; trường chưa có mẫu chính thức — người dùng kiểm tra lại với giảng viên)
- A4; lề trái 3 cm, phải 2 cm, trên 2 cm, dưới 2,5 cm.
- Times New Roman 13; giãn dòng 1,3; cách đoạn sau 6 pt; thụt đầu dòng 1 cm; căn đều hai bên.
- Chương: 14 pt, đậm, IN HOA, căn giữa, bắt đầu trang mới ("CHƯƠNG 3. PHÂN TÍCH YÊU CẦU…"). Mục 1.1: 13 đậm. Mục 1.1.1: 13 đậm nghiêng.
  Dùng style Heading 1/2/3 để mục lục tự động.
- Hình: chú thích DƯỚI hình, căn giữa, 12 nghiêng: "Hình 3.1. Biểu đồ ca sử dụng tổng quát". Bảng: chú thích TRÊN bảng, cùng kiểu.
  Đánh số theo chương. Mỗi hình/bảng phải được nhắc trong văn bản TRƯỚC khi xuất hiện.
- Mã nguồn: Consolas 10, khung nền xám nhạt, ≤ 20 dòng, chú thích DƯỚI đoạn mã dạng "Đoạn mã x.y", dãy số riêng theo chương.
- Số trang: phần đầu số La Mã (i, ii…), từ Mở đầu là 1, 2…; giữa chân trang.
- Mục lục, danh mục hình, danh mục bảng: giãn dòng đơn.

## 3. Văn phong
- Người dùng làm MỘT MÌNH: dùng "em" chỉ ở Lời cảm ơn và Kết luận; phần còn lại viết vô nhân xưng ("ứng dụng", "báo cáo này").
- Câu ngắn, mỗi đoạn một ý. Không dùng: đột phá, hoàn hảo, tuyệt đối, vượt trội, thông minh (cho AI).
- Mọi con số lấy từ FACTS/CSV, kèm điều kiện đo (máy, mô hình, tập thử). Không làm tròn khác nguồn.
- Viết "kiểm thử tự động trên bản .exe", không viết "kiểm thử thủ công".
- Nói rõ hạn chế, không né: tập thử 4 clip/209 s/toàn giọng đọc; hủy với turbo ~10 s; chưa thử máy khác; chưa đo so với làm thủ công.
- Chương 3 mô tả HỆ THỐNG PHẢI LÀM GÌ (không tên lớp); Chương 4 mới dùng tên lớp/bảng thật; Chương 5 là bằng chứng.

## 4. Hình — số chính thức (thay danh mục tạm trong BAO_CAO_VONG3 mục 3)
| Hình | Nguồn | Việc cần làm |
|---|---|---|
| 1.1 | Lưu đồ làm phụ đề thủ công (nghe-gõ → chia câu → căn mốc → xem lại → xuất) | Claude Code vẽ PlantUML mới |
| 2.1 | Một cue ở SRT, VTT, ASS (khối mã) | Claude web viết trong C2 |
| 3.1–3.6 | h3_1…h3_6 | Giữ |
| 3.7 | Lớp phân tích: lấy h4_4, bỏ phương thức, tên khái niệm tiếng Việt | Claude Code vẽ mới |
| 4.1–4.13 | h4_1…h4_13 | Giữ. 4.5, 4.7, 4.13 dùng trang ngang hoặc tách đôi, chữ ≥ 8 pt |
| 4.14 | Ảnh màn hình biên tập, đánh số vùng ①–⑤ + chú giải | Claude Code làm từ ảnh chụp |
| 4.15 | Luồng màn hình: Khởi động → Biên tập → các hộp thoại | Claude Code vẽ PlantUML mới |
| 5.1 | Cây thư mục mã nguồn | Khối văn bản |
| 5.2–5.8 | 7 ảnh h5_xx, mỗi ảnh một chức năng chính, không trùng | Claude Code chọn 7/19, ảnh thừa bỏ |
| 5.9 | Biểu đồ cột WER và RTF theo mô hình (4 clip) | Claude Code vẽ bằng matplotlib |
Đoạn mã trích dẫn (mã thật, mã giả) đánh số riêng: "Đoạn mã 4.1", "Đoạn mã 5.1"… theo thứ tự xuất hiện; có "Danh mục đoạn mã" sau Danh mục bảng. Khối văn bản minh họa không phải mã (Hình 2.1, 5.1, C.1, C.2) vẫn là Hình. Nhờ vậy số Hình tăng dần theo thứ tự xuất hiện.

## 5. Dựng Word
- Ghép `chapters/*.md` theo thứ tự; tạo `.docx` bằng python-docx (hoặc pandoc + reference.docx) đúng mục 2.
- Chèn trường mục lục (người dùng bấm F9 cập nhật); danh mục hình, bảng sinh tĩnh từ chú thích.
- Xuất PDF bằng LibreOffice để đếm trang; báo lệch so với bảng trang ở DAN_Y Phần V (mục tiêu tổng 70 ± 3).
- Kiểm tra tự động: số hình/bảng liên tục, không trùng; mọi "Hình x.y"/"Bảng x.y"/"Đoạn mã x.y" được nhắc đều tồn tại; mọi FR/BR/UC/TC
  nhắc tới có trong REQUIREMENTS/TEST_CASES; mọi con số có trong FACTS/CSV.
