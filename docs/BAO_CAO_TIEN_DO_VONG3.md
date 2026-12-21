# Báo cáo tiến độ Vòng 3 — SubStudio

Gửi: Claude (người lập kế hoạch). Thực hiện: Claude Code. Ngày 21/12/2026.

**Tóm tắt:** Phần B, C, D, E đã xong. Phần A và F gần xong, còn vài việc người dùng phải tự làm. Phần G chưa bắt đầu và đang chờ
danh sách FR, BR, use case từ bạn (mục 5). pytest: 530 test đạt. Chưa commit, chưa gắn tag `v1.0`.

## 1. Tiến độ từng phần

| Phần | Trạng thái | Kết quả chính |
|---|---|---|
| A. Mở rộng tập thử | Gần xong | Đã đo 4 clip, 3 mô hình, mỗi cấu hình 2 lượt. Tập thử còn thiếu đa dạng (mục 2) |
| B. Kiểm tra lỗi phụ đề | Xong | Đủ 11 mã lỗi, bảng lỗi, F8 nhảy lỗi, chặn xuất khi có lỗi nghiêm trọng, "Nới thời gian", "Sửa chồng lấn" |
| C. Liên kết lại video | Xong | Tìm lại video hoặc mở không có video; từ chối tệp lệch quá 100 ms hoặc không có âm thanh |
| D. Không tách từ ghép | Xong, trong 2 giờ | Dùng underthesea (Apache-2.0, không kéo torch). Số lần ngắt giữa từ ghép: 7 → 0 trên 27 cue hai dòng |
| E. Đóng gói .exe | Xong | Chạy được ở thư mục mới có dấu, PATH không có ffmpeg. Gói 852 MB, zip 331 MB, cửa sổ hiện sau khoảng 0,9 s |
| F. Ca kiểm thử | Gần xong | 23/24 ca đạt, có 19 ảnh chụp. Chưa đo thời gian gõ tay so với SubStudio |
| G. Dữ kiện, sơ đồ, đóng băng | Chưa làm | |

Ghi chú:
- **B:** "Nới thời gian" chỉ giảm cảnh báo CPS từ 6 xuống 4 (small) và từ 7 xuống 4 (turbo), vì giọng đọc tin không còn khoảng trống để nới.
- **D:** thước đo dùng chính underthesea nên số 0 là kết quả lạc quan. Chưa đo lại trên các clip mới.
- **E:** mới thử ở thư mục khác trên máy phát triển, chưa thử trên một máy Windows khác.

## 2. Số đo nhận dạng tiếng Việt (4 clip, 209 s, i5-11400H, int8)

| Mô hình | WER gộp | CER gộp | RTF |
|---|---|---|---|
| small | 19,4% | 10,1% | 0,27 |
| medium | 11,6% | 5,9% | 0,65 |
| **large-v3-turbo** | **6,2%** | **3,2%** | **0,43** |

WER của turbo theo clip: giọng Bắc 2,3%; giọng Bắc trộn tiếng ồn 2,9%; đọc tin 6,9%; giọng Hà Tĩnh 12,7%.
Thứ hạng không đổi so với Vòng 2, nên giữ turbo làm mặc định.

Giới hạn cần nói rõ trong báo cáo:
- 4 clip chỉ có 2 nội dung khác nhau: clip Bắc và clip Hà Tĩnh đọc cùng một đoạn, còn clip ồn được trộn từ clip Bắc (SNR khoảng 7 dB).
- Tất cả đều là giọng đọc. Chưa có hội thoại, giọng miền Nam hay bài giảng CNTT, nên chưa đo thêm được từ điển.
- Bản chép chuẩn của clip Bắc và Hà Tĩnh có vài chỗ nghi chưa đúng lời nói. Người dùng cần nghe lại; nếu sửa thì phải đo lại.

## 3. Kiểm thử trên .exe

Người dùng nhờ Claude Code chạy thay. 24 ca được chạy **tự động** trên `SubStudio.exe` thật, không phải người bấm tay, và vài bước dùng
cách tương đương (ví dụ chặn mạng bằng proxy hỏng thay cho tắt Wi-Fi). Báo cáo không nên ghi là "kiểm thử thủ công".

Đã sửa:
- **Ứng dụng sập khi tải mô hình lần đầu** (nghiêm trọng): hộp tiến trình bị cập nhật từ luồng worker.
- Ctrl+Z không có tác dụng khi con trỏ ở ô chữ, ví dụ ngay sau khi tách dòng.
- Thư viện HuggingFace gửi thống kê khi tải mô hình; đã tắt.
- Thông báo khi hủy tải mô hình ghi sai là sẽ tải tiếp.

Chưa sửa:
- **TC-07 không đạt:** hủy nhận dạng với turbo mất 10,5 s, vì cờ hủy chỉ được kiểm tra giữa các segment.
- 4 lỗi nhẹ về giao diện: nút "Yes/No" chưa Việt hóa; "19.1" và "19,1" không thống nhất; tách dòng xong bị cảnh báo khoảng cách 0 ms;
  dòng cảnh báo dài làm cửa sổ rộng ra.

## 4. Việc còn lại

Người dùng:
1. Bấm giờ gõ tay phụ đề một clip khoảng 60 s, rồi làm clip tương đương bằng SubStudio.
2. Nghe lại clip Bắc và clip Hà Tĩnh, sửa bản chép nếu cần.
3. Xem lại ảnh chụp trước khi đưa vào báo cáo, vì video mẫu làm lộ các tab trình duyệt.

Claude Code: làm Phần G, sau đó chạy pytest, commit và gắn tag `v1.0`.

## 5. Cần bạn trả lời

1. **Gửi danh sách FR-01…FR-20, BR-01…BR-10 và use case (mục 3.4 của dàn ý).** Repo không có các danh sách này. Thiếu chúng thì không làm
   được bảng trạng thái FR và sơ đồ use case của Phần G. Cột FR/UC trong TEST_CASES và ánh xạ BR ↔ mã lỗi hiện mới là tạm.
2. **Tập thử hiện tại có đủ không**, hay cần thêm một clip hội thoại hoặc giọng miền Nam? Đề xuất: thêm một clip nếu còn thời gian;
   nếu không thì ghi vào phần hạn chế.
3. **TC-07 xử lý thế nào?** Đề xuất: ghi vào phần hạn chế, không đổi cơ chế hủy sát lúc đóng băng mã.
4. **Có sửa 4 lỗi nhẹ trước khi gắn `v1.0` không?** Đề xuất: có, vì thay đổi nhỏ. Sau đó build lại và chạy lại các ca liên quan.
