# Vòng 2 — Chất lượng tiếng Việt + Trình phát + Biên tập

Thời gian: 20/12 (tối) – 22/12. Vòng 1 đã xong sớm 1 ngày nên Vòng 2 có thêm phần A (thí nghiệm chất lượng)
và phần B (sửa lỗi Vòng 1) trước khi làm trình phát và biên tập.

Kết thúc Vòng 2, ứng dụng phải: phát video có phụ đề chồng lên hình, bảng và video đồng bộ hai chiều,
sửa chữ, sửa mốc, tách/gộp/thêm/xóa dòng, hoàn tác/làm lại, mọi sửa đổi được lưu; có số đo WER để chọn mô hình mặc định
cho tiếng Việt.

---

## Phân loại lỗi tiếng Việt thấy ở Vòng 1

| Nhóm | Ví dụ | Nguyên nhân | Xử lý ở Vòng 2 |
| --- | --- | --- | --- |
| Nhận dạng (đa số) | "Tự cố giải ra", "trọng cài", "bên bảng", "Rijin" | Whisper small đa ngôn ngữ yếu với tiếng Việt, giọng đọc tin nhanh, tên riêng Nhật | Phần A: đo WER nhiều mô hình, thêm từ điển tên riêng; Phần C: công cụ sửa nhanh |
| Phân đoạn | "được phẫu \| thuật khẩn cấp." thành dòng mồ côi; "đối \| thủ"; "ở tỉnh \| Chiba." | Ngắt bắt buộc khi cue đầy, không xét phần đuôi câu; chưa biết từ ghép | Prompt B3: chống dòng mồ côi; từ ghép để Vòng 3 |
| Hiển thị | Dòng needs_review chữ trắng trên nền vàng; cột thời gian, CPS bị cắt "00:00:01...." | Màu chữ không đổi theo nền; cột hẹp | Prompt B1 |

---

## Phần A — Thí nghiệm chất lượng nhận dạng tiếng Việt (nửa ngày)

### Việc bạn làm tay trước (30–45 phút)
1. Gõ bản chép chuẩn từng chữ cho `samples/vietnamese.mkv` → `samples/vietnamese.ref.txt` và `samples/english.mkv` → `samples/english.ref.txt`
   (UTF-8, một đoạn văn, giữ dấu câu, viết tên riêng đúng chính tả). Nghe lại 2 lần.
2. Nếu được, thêm 2–3 clip tiếng Việt khác (giọng nói thường, không phải đọc tin; giọng miền Nam) kèm `.ref.txt`.
   Tập thử càng đa dạng, Chương 5 càng có giá trị.

### Prompt A1 — Công cụ đo WER/CER
```
Đọc CLAUDE.md và VONG2_HUONG_DAN.md. Viết app/services/evaluation.py (logic thuần, có test):
normalize_for_wer(text) (NFC, chữ thường, bỏ dấu câu, gộp khoảng trắng), wer(ref, hyp), cer(ref, hyp)
bằng khoảng cách chỉnh sửa (Levenshtein) tự cài, trả về cả S/D/I/N. Test với ví dụ tính tay.
Viết scripts/measure.py: với mỗi clip có <clip>.ref.txt và mỗi mô hình trong danh sách, chạy nhận dạng qua engine,
đo RTF, WER, CER, số cue, tỷ lệ needs_review, tỷ lệ cue CPS>17; ghi CSV vào docs/measurements/ và in bảng.
```

### Prompt A2 — So sánh mô hình
```
Chạy measure.py cho tiếng Việt với: small, medium, và large-v3-turbo nếu faster-whisper đã cài hỗ trợ
(kiểm tra trong mã nguồn faster-whisper, đừng đoán). Ghi kết quả vào devlog.
Sau đó thử PhoWhisper (vinai/PhoWhisper-small, nếu kịp thì medium): chuyển sang CTranslate2 bằng
ct2-transformers-converter --quantization int8 trong MỘT venv RIÊNG (.venv-convert, cài transformers + torch CPU),
không cài torch vào .venv của ứng dụng. Lưu vào models/phowhisper-small-ct2/. Cho engine nạp được mô hình từ thư mục cục bộ.
Kiểm tra và ghi rõ: (1) giấy phép trên model card; (2) đầu ra có dấu câu và chữ hoa không;
(3) mốc từng từ có hợp lý không (so vài từ với video). Đo WER/RTF như trên.
Nếu PhoWhisper không có dấu câu, ghi lại vì điều kiện ngắt "hết câu" của phân đoạn sẽ không dùng được.
```

### Prompt A3 — Từ điển dự án (tên riêng, thuật ngữ)
```
Thêm "Từ điển dự án": danh sách tên riêng/thuật ngữ do người dùng nhập (lưu trong bảng project hoặc bảng mới,
cập nhật schema bằng PRAGMA user_version = 2 có migration). Khi nhận dạng, truyền danh sách này cho faster-whisper
qua initial_prompt và/hoặc hotwords (kiểm tra tham số có trong phiên bản đã cài). Lưu tham số vào transcription_run.params.
Đo lại WER clip tiếng Việt với từ điển "Rizin, Sekihara, Hamada, Akira Shibata, Chiba" và ghi vào devlog.
```

**Chốt sau Phần A:** chọn mô hình mặc định cho tiếng Việt dựa trên WER và RTF đo được (RTF ≤ 1 trên máy bạn
là chấp nhận được). Ghi quyết định và lý do vào CLAUDE.md. Lưu ý: dù chọn mô hình nào, tiếng Việt vẫn sẽ còn lỗi —
giá trị sản phẩm nằm ở công cụ sửa nhanh ở Phần C, và báo cáo phải nói thẳng điều này.

---

## Phần B — Sửa lỗi Vòng 1

### Prompt B1 — Hiển thị bảng
```
Sửa CueTableModel/QTableView: dòng needs_review dùng màu nền nhạt VÀ đặt màu chữ tương phản (ForegroundRole),
chạy đúng cả giao diện sáng và tối của Windows; thêm biểu tượng ⚠ ở cột riêng thay vì chỉ dựa vào màu.
Cột Bắt đầu/Kết thúc hiển thị đủ "HH:MM:SS,mmm" (đặt độ rộng theo fontMetrics); cột CPS hiển thị 1 chữ số thập phân, tô đỏ chữ khi > max_cps.
Thêm test cho data() với các role.
```

### Prompt B2 — Không còn dự án rỗng
```
Đổi luồng tạo dự án: hộp thoại Dự án mới yêu cầu chọn video; probe + kiểm tra có âm thanh TRƯỚC khi tạo thư mục dự án.
Lỗi thì không tạo gì. Cập nhật test.
```

### Prompt B3 — Phân đoạn: chống dòng mồ côi và đuôi câu bị đẩy
```
Sửa segmentation: khi phải ngắt bắt buộc (đầy ký tự/thời lượng), xét các điểm ngắt ứng viên ở nửa sau nhóm và chấm điểm:
thưởng sau dấu câu; phạt nếu phần còn lại tới dấu kết câu tiếp theo ngắn (≤ 2 từ hoặc ≤ 15 ký tự) để tránh
cue mồ côi như "thuật khẩn cấp."; phạt nếu khoảng lặng giữa hai từ rất nhỏ so với trung bình. Giữ mọi bất biến cũ.
Thêm test tái hiện đúng các ca "được phẫu | thuật khẩn cấp." và "ở tỉnh | Chiba. Theo…". Đo lại count_violations
và số cue < 1 s trước/sau, ghi devlog.
```

---

## Phần C — Trình phát và biên tập (lõi Vòng 2)

### Prompt C1 — Lập kế hoạch
```
Lập kế hoạch Phần C (chưa code): bố cục màn hình theo mục 4.6 của dàn ý (khung video trên trái, bảng phải/dưới,
khung sửa dòng dưới, thanh trạng thái), các lớp mới, các QUndoCommand, cách lưu sửa đổi, các quyết định cần mình chốt.
Kiểm tra trước: QMediaPlayer có phát được samples/*.mkv (h264 1080p60) không; nếu không, đề xuất phương án.
```

### Prompt C2 — Trình phát + phụ đề chồng video + đồng bộ
```
Thêm VideoPanel: QGraphicsView + QGraphicsVideoItem + QGraphicsTextItem/khung chữ có nền mờ làm lớp phụ đề
(tự co giãn theo kích thước khung). Điều khiển: Phát/Dừng (Space), tua ±1 s/±5 s (←/→, Shift+←/→), thanh thời gian,
hiển thị vị trí HH:MM:SS,mmm. PlaybackController (không import infra): tìm cue đang hiện bằng bisect trên start_ms,
cập nhật lớp phụ đề và chọn dòng trong bảng; bấm dòng → tua tới start_ms. Nút "Lặp dòng hiện tại".
Đo độ lệch hiển thị (vị trí khi đổi phụ đề so với start_ms) trên vài cue, ghi devlog (cho NFR-03).
```

### Prompt C3 — Lệnh biên tập + hoàn tác
```
Thêm EditingService + QUndoStack với các lệnh: EditTextCommand, ChangeTimingCommand, SplitCueCommand
(tách tại vị trí con trỏ; mốc chia theo word timestamps nếu có, không thì theo tỷ lệ ký tự),
MergeCuesCommand (hai dòng liền kề), InsertCueCommand, DeleteCueCommand, ShiftTimingCommand (dịch tất cả hoặc các dòng chọn).
Cue bị sửa đổi source thành manual (cue AI chỉ sửa giờ giữ source=ai nhưng ghi nhận đã sửa — tự đề xuất cách, mình chốt).
Mỗi lệnh lưu xuống SQLite trong một giao dịch; undo/redo cũng lưu. Segment/word không bao giờ bị sửa.
Phím tắt: Ctrl+Z/Ctrl+Y, Ctrl+Enter lưu dòng đang sửa. Test redo/undo cho từng lệnh (logic thuần + repository).
```

### Prompt C4 — Khung sửa dòng và công cụ mốc
```
Thêm CueEditorPanel: ô nội dung (đếm ký tự từng dòng, đỏ khi > 42), ô Bắt đầu/Kết thúc, nút
"Đặt đầu = vị trí phát" ([), "Đặt cuối = vị trí phát" (]), chỉnh ±100 ms, Tách (Ctrl+T), Gộp với dòng sau (Ctrl+M),
Thêm dòng tại vị trí phát, Xóa. Khi sửa mốc, chặn ngay trường hợp start >= end; chồng lấn chỉ cảnh báo (kiểm tra đầy đủ ở Vòng 3).
Nhận dạng lại khi đã có cue manual: hộp thoại cảnh báo "Các chỉnh sửa sẽ bị thay thế", tùy chọn
"Xuất bản hiện tại ra SRT trước khi thay" (mặc định bật), rồi mới chạy.
```

---

## Checklist Vòng 2
- [ ] WER/CER/RTF của ≥ 3 mô hình trên clip tiếng Việt, có CSV trong docs/measurements/
- [ ] Đã chốt mô hình mặc định tiếng Việt, ghi lý do trong CLAUDE.md
- [ ] Bảng đọc rõ ở giao diện tối và sáng; cột không bị cắt
- [ ] Không còn dự án rỗng khi nhập lỗi
- [ ] Ca "phẫu | thuật" và "Chiba" có test và đã sửa
- [ ] Phát video mẫu, phụ đề hiện đúng lúc; bấm dòng tua đúng
- [ ] Sửa, tách, gộp, thêm, xóa, dịch mốc đều hoàn tác/làm lại được, đóng mở lại vẫn còn
- [ ] Sửa xong toàn bộ clip tiếng Việt 41 s và ghi lại thời gian sửa (số liệu cho 5.5.2)
- [ ] pytest xanh, devlog cập nhật, commit

## Thu thập cho báo cáo
- Bảng WER/CER/RTF theo mô hình (Bảng 5.6, Hình 5.9) — ghi rõ: tập thử nhỏ của nhóm, không khái quát.
- Ảnh: màn hình biên tập có phụ đề trên video; trước/sau khi sửa một dòng.
- Mã nên trích: một QUndoCommand (redo/undo); hàm bisect của PlaybackController.
- Thời gian tự sửa clip 41 s so với gõ tay từ đầu (đo cả hai nếu kịp).
