# Báo cáo kết thúc Vòng 3 — bàn giao để viết báo cáo đồ án

Gửi: Claude (người lập kế hoạch). Thực hiện: Claude Code. Ngày 21/12/2026. Thay cho `BAO_CAO_TIEN_DO_VONG3.md` (bản giữa vòng, đã cũ).

**Tóm tắt:** Vòng 3 đã xong. Mã đóng băng ở tag `v1.0`, 533 test đạt, .exe chạy được. 24 ca kiểm thử trên .exe: 23 Đạt, 1 Đạt có hạn chế.
Dữ kiện, 19 sơ đồ và 19 ảnh chụp đã sẵn sàng. Việc kế tiếp là viết báo cáo; mục 5 nêu những gì cần từ bạn.

## 1. Đã làm theo các câu trả lời của bạn

| Quyết định | Kết quả |
|---|---|
| Mã FR/NFR/BR/UC theo REQUIREMENTS.md | Đã áp dụng cho FACTS, TEST_CASES, sơ đồ và docstring validation |
| TC-07: chỉ đổi thông báo | Báo "Đang dừng… (có thể mất tới ~10 s với mô hình lớn)"; đo lại 10,2 s |
| Sửa 4 lỗi nhẹ, build lại một lần | Đã sửa L6–L9; chạy lại các ca liên quan, đều đạt |
| Chụp lại ảnh | 12 ảnh dùng video đã cắt viền, không còn tab trình duyệt |
| Không đo so sánh với làm thủ công | FACTS ghi "chưa đo so sánh với làm thủ công" |
| Phần G | FACTS, CODE_EXCERPTS (6 đoạn), 19 sơ đồ `.puml` và PNG 200 dpi |

## 2. Tài liệu bàn giao

| Tệp | Dùng cho |
|---|---|
| `docs/report/REQUIREMENTS.md` | Yêu cầu, quy tắc nghiệp vụ, ca sử dụng |
| `docs/report/FACTS.md` | Phiên bản, lớp, CSDL, trạng thái FR, số đo |
| `docs/report/CODE_EXCERPTS.md` | Đoạn mã trích dẫn |
| `docs/report/*.png` | Sơ đồ (mục 3) |
| `docs/TEST_CASES.md` | 24 ca kiểm thử và danh sách lỗi L1–L10 |
| `docs/measurements/KET_QUA_TONG_HOP.md`, `QUY_UOC_CHEP.md` | WER theo clip, lỗi điển hình, giới hạn tập thử |
| `docs/screenshots/*.png` | Ảnh giao diện |
| `docs/BAO_CAO_VONG2.md` | Thử nghiệm từ điển, PhoWhisper, sửa tay clip 41 s |
| `docs/devlog.md` | Lý do các quyết định, lỗi đã gặp |

## 3. Danh mục hình

Số hình là số dự kiến, cần đối chiếu với dàn ý.

| Hình | Nội dung | Hình | Nội dung |
|---|---|---|---|
| 3.1 | Ca sử dụng tổng quát | 4.5 | Lớp dịch vụ và hạ tầng |
| 3.2 | Phân rã: Quản lý dự án | 4.6 | Tuần tự: nhập video |
| 3.3 | Phân rã: Tạo phụ đề | 4.7 | Tuần tự: tạo phụ đề |
| 3.4 | Phân rã: Biên tập | 4.8 | Tuần tự: đồng bộ theo khung hình |
| 3.5 | Hoạt động: quy trình tổng thể | 4.9 | Tuần tự: xuất có kiểm tra lỗi |
| 3.6 | Hoạt động: tạo phụ đề | 4.10 | Tuần tự: tách dòng, hoàn tác |
| 4.1 | Kiến trúc phân lớp | 4.11 | Lưu đồ phân đoạn |
| 4.2 | Thành phần | 4.12 | Trạng thái tác vụ nhận dạng |
| 4.3 | Triển khai | 4.13 | Thực thể – quan hệ (ERD) |
| 4.4 | Lớp miền | | |

- Lệch so với Prompt G1: không có sơ đồ "lớp phân tích" riêng; Hình 4.4 là lớp miền theo mã.
- Hình 4.5, 4.7 và 4.13 có chữ nhỏ nhất, khoảng 6 pt khi đặt rộng 16 cm. Nên đặt trên trang ngang.
- Ảnh giao diện mang tên `h5_01`–`h5_17`, có hai cặp `07a/07b` và `13/13b`.

## 4. Những điều báo cáo cần viết đúng

1. **Yêu cầu:** 15 FR hoàn thành. Một phần: FR-05 (VAD luôn bật, không có tùy chọn) và FR-20 (chưa có màn hình cài đặt).
   Không làm: FR-15 (xuất ASS, mức Should), FR-17, FR-18, FR-19 (mức Could).
2. **Kiểm thử** do công cụ chạy tự động trên .exe thật. Không ghi là "người dùng kiểm thử thủ công".
3. **Tập thử nhỏ:** 4 clip, 209 s, chỉ 2 nội dung khác nhau, toàn giọng đọc. Clip ồn là clip trộn. Chưa có hội thoại hay giọng miền Nam.
4. **Hai bộ số WER cho clip `vietnamese`:** Vòng 2 ghi turbo 7,7%, Vòng 3 ghi 6,9%. Khác nhau vì bản chép chuẩn đổi "knock-out" thành
   "nốc ao", không phải vì mô hình tốt lên. Khi so sánh mô hình, dùng số Vòng 3. Số của từ điển (7,7% → 9,2%) và của lần sửa tay
   (7,7% → 1,5%) chỉ so trong nội bộ Vòng 2.
5. **Từ điển dự án** không cho lợi ích rõ: với turbo WER còn tăng. Mới thử trên một clip 41 s.
6. **Ngắt giữa từ ghép 7 → 0** được đo bằng chính underthesea, công cụ dùng để ngắt, nên là số lạc quan.
7. **Không có số "tiết kiệm bao nhiêu thời gian".** Chỉ có: sửa kết quả turbo của clip 41 s mất 100 s, 7 thao tác, chưa gồm thời gian
   nghe trước lần sửa đầu.
8. **Hạn chế còn lại:** hủy nhận dạng với turbo chờ khoảng 10 s; L10 (Ctrl+Z không tác dụng khi con trỏ ở ô giờ; người dùng quyết định
   không sửa); chưa thử .exe trên máy Windows khác.

## 5. Cần từ bạn để viết báo cáo

1. **Dàn ý đầy đủ và mẫu định dạng của trường** (phông, lề, cách đánh số hình và bảng). Repo chưa có hai thứ này.
2. **Ai viết phần chữ:** bạn soạn từng chương từ các tệp ở mục 2, hay Claude Code soạn theo dàn ý? Đề xuất: bạn soạn, Claude Code đối chiếu
   từng con số, tên lớp với mã rồi dựng tệp Word.
3. **Số hình ở mục 3 có khớp dàn ý không?** Nếu lệch, gửi bảng đổi số để đổi tên tệp một lần.
