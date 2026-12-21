# Vòng 3 — Kiểm tra lỗi, hoàn thiện, đóng gói, bằng chứng cho báo cáo

Thời gian: 21–22/12. Sau Vòng 3, mã nguồn được ĐÓNG BĂNG (tag `v1.0`); từ 23/12 chỉ sửa lỗi phát hiện khi viết báo cáo.

Kết thúc Vòng 3 phải có: kiểm tra lỗi phụ đề đầy đủ + chặn xuất khi có lỗi nghiêm trọng; liên kết lại video;
tệp .exe chạy được trên máy sạch; số đo trên tập thử ≥ 4 clip tiếng Việt; bộ ca kiểm thử đã chạy tay có kết quả;
mã nguồn các sơ đồ UML sinh từ code thật; một tệp "dữ kiện cho báo cáo".

---

## Chốt 9 vấn đề còn mở của Vòng 2

| # | Vấn đề | Quyết định |
| --- | --- | --- |
| 1 | Tập thử quá nhỏ | Bắt buộc thêm ≥ 3 clip tiếng Việt (Phần A) |
| 2 | Quy ước chép chuẩn | Chép theo LỜI NÓI ("nốc ao", không "knock-out"); số viết như người nói đọc tự nhiên trên phụ đề (chữ số cho số đếm); tên riêng viết đúng chính tả gốc. Ghi thành `docs/measurements/QUY_UOC_CHEP.md`, sửa lại `vietnamese.ref.txt` |
| 3 | CPS > 17 ở ~50% cue | Chỉ CẢNH BÁO, không chặn xuất. Thêm lệnh "Nới thời gian" (người dùng bấm, hoàn tác được) kéo dài cue vào khoảng trống phía sau, giữ min_gap |
| 4 | Ngắt dòng tách từ ghép | Thử có giới hạn 2 giờ (Phần D); không xong thì ghi vào hạn chế |
| 5 | Chồng lấn chỉ cảnh báo trong khung sửa | Làm ValidationService đầy đủ (Phần B) |
| 6 | Turbo trả ít segment | Giữ nguyên; needs_review theo xác suất từng từ. Ghi vào báo cáo (4.4.3) |
| 7 | Đóng gói | Phần E |
| 8 | Thời gian sửa | Bạn đo bằng đồng hồ ngoài + gõ tay từ đầu 1 clip làm mốc (Phần F) |
| 9 | QSettings cũ | Giữ nguyên |

---

## Phần A — Mở rộng tập thử (bạn làm tay trước, ~1–1,5 giờ)

1. Thêm ≥ 3 clip tiếng Việt, mỗi clip 30–90 giây, do bạn tự quay/ghi hoặc có giấy phép dùng lại:
   - 1 clip nói chuyện bình thường (không đọc tin), giọng miền Bắc
   - 1 clip giọng miền Nam (hoặc miền Trung)
   - 1 clip có nhạc nền hoặc tiếng ồn
   - (nếu kịp) 1 clip bài giảng có thuật ngữ CNTT — dùng để thử Từ điển dự án công bằng hơn
2. Chép chuẩn mỗi clip theo QUY_UOC_CHEP.md → `samples/<tên>.ref.txt`. Nghe lại 2 lần.
3. Ghi vào `samples/README.md`: tên clip, thời lượng, giọng, điều kiện âm thanh, nguồn/giấy phép.

### Prompt A1
```
Đọc CLAUDE.md và rounds/VONG3_HUONG_DAN.md. Viết docs/measurements/QUY_UOC_CHEP.md theo quyết định #2
(mình đã sửa vietnamese.ref.txt). Chạy measure.py cho TOÀN BỘ clip tiếng Việt có .ref.txt với small, medium,
large-v3-turbo (không chạy PhoWhisper), có và không có từ điển cho clip có thuật ngữ. Trước khi đo, đóng ứng dụng khác;
chạy mỗi cấu hình 2 lần, lấy trung vị RTF. Xuất: CSV theo clip, và một bảng TỔNG HỢP (WER gộp = tổng lỗi / tổng từ,
không lấy trung bình các WER). Viết docs/measurements/KET_QUA_TONG_HOP.md: bảng tổng hợp, bảng theo clip,
5 lỗi điển hình mỗi mô hình phân loại (gần âm / tên riêng / từ mượn / ảo giác / thiếu từ). Kiểm tra lại quyết định
mô hình mặc định tiếng Việt; nếu thứ hạng đổi thì báo mình, CHƯA đổi code.
```

---

## Phần B — Kiểm tra lỗi phụ đề (FR-13) — lõi Vòng 3

### Prompt B1
```
Viết app/services/validation.py (thuần, không Qt): validate(cues, rules, media_duration_ms) -> list[ValidationIssue].
Mã lỗi và mức:
- critical: START_GE_END, OUT_OF_RANGE (ngoài thời lượng video), OVERLAP, EMPTY_TEXT
- warning: TOO_SHORT (< min_duration_ms), TOO_LONG (> max_duration_ms), LINE_TOO_LONG, TOO_MANY_LINES,
  CPS_TOO_HIGH, GAP_TOO_SMALL (< min_gap_ms), NEEDS_REVIEW (còn cờ ⚠)
Mỗi mã một test riêng + test bảng dữ liệu lớn ngẫu nhiên có seed. Ánh xạ mã lỗi ↔ BR-01…BR-10 của báo cáo ghi trong docstring.
```

### Prompt B2
```
Giao diện kiểm tra lỗi: cột ⚠ của bảng hiện biểu tượng theo mức (đỏ critical, vàng warning), tooltip liệt kê lỗi;
bảng "Kiểm tra phụ đề" (dock) liệt kê lỗi, bấm vào thì chọn dòng và tua tới đó; F8/Shift+F8 nhảy lỗi kế/trước;
kiểm tra lại tự động sau mỗi lệnh sửa (debounce). Khi Xuất: có lỗi critical → chặn, mở bảng lỗi; chỉ có warning → hỏi
"Vẫn xuất?" kèm số lượng theo mã. Thêm 2 lệnh sửa nhanh hoàn tác được: "Nới thời gian" (kéo end vào khoảng trống sau,
giữ min_gap, không vượt max_duration) cho dòng chọn hoặc tất cả dòng CPS_TOO_HIGH; "Sửa chồng lấn" (đẩy end của dòng trước
về start dòng sau − min_gap). Đo trên clip vietnamese: số warning theo mã trước/sau "Nới thời gian tất cả", ghi devlog.
```

---

## Phần C — Liên kết lại video (FR-03)

### Prompt C1
```
Khi mở dự án mà video gốc không còn ở đường dẫn cũ (hoặc khác file_size/mtime): hiện hộp thoại "Không tìm thấy video"
với lựa chọn Tìm video… / Mở không có video (chỉ xem/sửa chữ, tắt trình phát và nhận dạng). Video chọn lại phải khớp
duration_ms (sai lệch ≤ 100 ms) và có âm thanh; khớp thì cập nhật path/mtime trong một giao dịch, xóa cache audio nếu
file_size khác. Không khớp thì báo lý do. Test với tệp di chuyển, tệp đổi tên, tệp khác thời lượng.
```

---

## Phần D — Ngắt dòng không tách từ ghép (giới hạn 2 giờ, làm sau B, C)

### Prompt D1
```
Thử tránh ngắt DÒNG giữa từ ghép tiếng Việt ("đối | thủ", "trung | tâm"). Trước khi cài thư viện, báo mình:
thư viện đề xuất (ví dụ pyvi hoặc underthesea), GIẤY PHÉP, dung lượng cài thêm, có kéo theo torch không.
Không được kéo torch vào .venv. Nếu được duyệt: tách từ chỉ dùng làm điểm phạt trong hàm chấm điểm ngắt dòng
(không đổi văn bản), có cơ chế tắt nếu thư viện không có. Đo số lần ngắt giữa từ ghép trước/sau trên các clip.
Quá 2 giờ chưa xong thì dừng, ghi hạn chế vào devlog.
```

---

## Phần E — Đóng gói .exe

### Prompt E1
```
Đóng gói bằng PyInstaller dạng thư mục (onedir, không onefile). Yêu cầu:
- Thư mục mô hình mặc định khi chạy .exe = <thư mục exe>/models (không dùng ổ C); vẫn đổi được trong Cài đặt.
- Đóng gói schema.sql và các tài nguyên khác qua đường dẫn tương thích PyInstaller (sys._MEIPASS).
- Đóng gói ffmpeg.exe, ffprobe.exe vào thư mục ứng dụng, ưu tiên dùng bản đi kèm rồi mới tới PATH;
  ghi giấy phép của bản FFmpeg đi kèm vào THIRD_PARTY_LICENSES.txt (cùng PySide6/Qt LGPL, faster-whisper,
  CTranslate2, mô hình Whisper MIT).
- Kiểm tra plugin backend FFmpeg của QtMultimedia có trong gói (phát được video).
- Lần chạy đầu chưa có mô hình: hộp thoại tải mô hình có tiến trình, báo lỗi tiếng Việt khi mất mạng.
Viết scripts/build.ps1 và docs/HUONG_DAN_CAI_DAT.md (cho Phụ lục A). Thử trên thư mục khác, PATH không có ffmpeg.
Ghi dung lượng gói, thời gian khởi động.
```

---

## Phần F — Ca kiểm thử chạy tay + ảnh + mốc so sánh (bạn làm, ~2 giờ)

### Prompt F1 (Claude Code soạn, bạn chạy)
```
Soạn docs/TEST_CASES.md: 20–24 ca kiểm thử chức năng theo mẫu: Mã TC-xx | FR/UC | Mô tả | Dữ liệu | Các bước |
Kết quả mong đợi | Kết quả thực tế | Đạt/Không. Bắt buộc có: tệp giả mạo; video không âm thanh; hủy nhận dạng giữa chừng;
tắt ngang ứng dụng (Task Manager) khi đang sửa rồi mở lại; đường dẫn có dấu + khoảng trắng; di chuyển video;
xuất SRT/VTT tiếng Việt mở trên VLC và trình duyệt (thẻ <track>); tách, gộp, thêm, xóa, dịch mốc + hoàn tác/làm lại;
xuất khi còn lỗi critical; Nới thời gian; nhận dạng lại khi đã sửa; từ điển dự án; mất mạng khi tải mô hình;
chạy bản .exe trên thư mục mới. Để trống cột kết quả thực tế cho mình điền.
```

Việc của bạn:
1. Chạy hết TEST_CASES.md trên bản .exe, điền kết quả. Lỗi tìm được → đưa Claude Code sửa, ghi lại cho báo cáo.
2. Chụp ảnh (cùng một clip mẫu, cửa sổ ~1600×900, giao diện sáng để in rõ): màn hình khởi động/dự án mới; hộp thoại
   cấu hình nhận dạng; tiến trình; màn hình biên tập có phụ đề trên video; một dòng trước/sau khi sửa; bảng kiểm tra lỗi;
   hộp thoại xuất; tệp SRT mở trên VLC. Lưu ở `docs/screenshots/` tên `h5_xx_mo-ta.png`.
3. Mốc so sánh: chọn 1 clip mới (~60 s). Bấm đồng hồ, gõ tay phụ đề từ đầu bằng Aegisub hoặc Subtitle Edit (cả căn mốc)
   đến khi xong. Sau đó, với clip tương đương, dùng SubStudio (nhận dạng + sửa) và bấm đồng hồ toàn bộ. Ghi cả hai.

---

## Phần G — Dữ kiện cho báo cáo + sơ đồ từ code + đóng băng

### Prompt G1
```
Tạo docs/report/ gồm:
1. FACTS.md: phiên bản mọi thành phần; số dòng mã/test; số test theo tệp; danh sách lớp theo 4 lớp kiến trúc kèm trách nhiệm
   một câu; lược đồ CSDL v3 (bảng, cột, kiểu, ràng buộc); danh sách FR-01…FR-20 với trạng thái thật (Hoàn thành/Một phần/
   Không làm) + tệp mã + test chứng minh; ánh xạ BR-01…BR-10 ↔ mã lỗi validation; mọi số đo đã có (bảng) kèm nguồn CSV.
2. Mã nguồn PlantUML (.puml) KHỚP CODE THẬT, tên tiếng Việt cho nhãn, tên lớp giữ nguyên:
   use case tổng quát + 3 phân rã (theo dàn ý mục 3.4), 2 biểu đồ hoạt động (quy trình tổng thể có làn; tạo phụ đề có hủy/lỗi),
   lớp phân tích, kiến trúc phân lớp, thành phần, triển khai, lớp miền, lớp dịch vụ/hạ tầng, 5 tuần tự (nhập video; tạo phụ đề
   có loop/opt/alt; đồng bộ phát theo khung hình; xuất có kiểm tra lỗi; tách dòng qua QUndoStack), lưu đồ thuật toán phân đoạn,
   trạng thái tác vụ nhận dạng, ERD.
   Đặt tên tệp theo số hình dự kiến: h3_1_usecase_tong_quat.puml, …, h4_13_erd.puml.
   Render ra PNG (Java + plantuml.jar nếu máy có; không thì báo mình). Mỗi sơ đồ vừa một trang A4 dọc.
3. CODE_EXCERPTS.md: 6 đoạn mã ≤ 20 dòng (các đoạn đã đề xuất ở báo cáo Vòng 2 + validation), kèm đường dẫn tệp và dòng.
Cuối cùng: pytest xanh, cập nhật devlog, commit, tag v1.0.
```

---

## Checklist Vòng 3
- [ ] ≥ 4 clip tiếng Việt có ref; bảng tổng hợp WER gộp; quy ước chép
- [ ] ValidationService đủ 11 mã lỗi, bảng lỗi, chặn xuất critical, Nới thời gian, Sửa chồng lấn
- [ ] Liên kết lại video
- [ ] (tùy) Ngắt dòng không tách từ ghép, hoặc ghi hạn chế
- [ ] .exe chạy trên thư mục mới, không cần ffmpeg trong PATH; THIRD_PARTY_LICENSES.txt
- [ ] TEST_CASES.md đã chạy và điền kết quả; ảnh chụp đủ
- [ ] Số đo thời gian: gõ tay từ đầu vs SubStudio
- [ ] docs/report/: FACTS.md, .puml + PNG, CODE_EXCERPTS.md
- [ ] pytest xanh, commit, tag v1.0
