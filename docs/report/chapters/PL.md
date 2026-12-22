# PHỤ LỤC

## Phụ lục A. Hướng dẫn cài đặt và chạy

**Yêu cầu máy.** Windows 10 hoặc 11 bản 64-bit; bản đóng gói đã chạy thử trên Windows 11. Không cần card đồ họa. Đã chạy trên máy 16 GB RAM; bộ nhớ đỉnh chưa đo. Ổ đĩa trống khoảng 3 GB nếu dùng mô hình này.

**Cài đặt.**

1. Giải nén `SubStudio.zip` vào một thư mục ghi được, ví dụ `D:\SubStudio`. Không đặt trong `C:\Program Files`, vì ứng dụng cần ghi mô hình vào thư mục của mình.
2. Mở `SubStudio.exe`. Python và FFmpeg đã có sẵn trong gói.
3. Nếu Windows SmartScreen cảnh báo, chọn More info rồi Run anyway. Cảnh báo xuất hiện vì tệp chưa được ký số.

**Lần chạy đầu.** Khi tạo phụ đề lần đầu, ứng dụng hỏi trước khi tải mô hình: small khoảng 0,5 GB, large-v3-turbo khoảng 1,6 GB. Mô hình lưu trong `models\`; từ lần sau không cần mạng. Nếu máy không có Internet, có thể chép sẵn thư mục mô hình từ máy khác vào `models\`.

**Dùng nhanh.**

1. Chọn Tệp → Dự án mới (Ctrl+N), chọn video, bấm Tạo dự án.
2. Bấm Tạo phụ đề, chọn ngôn ngữ, bấm Bắt đầu và đợi thanh tiến trình chạy xong.
3. Duyệt từng dòng, ưu tiên dòng có dấu ⚠. Sửa chữ rồi bấm Ctrl+Enter để lưu.
4. Bấm F7 để mở bảng kiểm tra, F8 để tới lỗi kế tiếp. Lỗi ✖ phải sửa hết mới xuất được.
5. Bấm Ctrl+E để xuất SRT hoặc Ctrl+Shift+E để xuất VTT.

**Kiểm tra bản cài.** Lệnh sau ghi kết quả tự kiểm tra ra tệp JSON; mọi mục đạt thì tệp có `"all_ok": true`.

```text
.\SubStudio.exe --self-check kq.json "D:\duong dan\video.mp4"
```

**Gỡ cài đặt.** Xóa thư mục `SubStudio`. Dự án nằm riêng, mặc định ở `Documents\SubStudio` (hoặc thư mục đã chọn khi tạo dự án), nên không bị mất.

## Phụ lục B. Danh sách ca kiểm thử còn lại

Bảng B.1 gồm 12 ca chưa trình bày ở Bảng 5.5. Các ca chạy tự động trên bản `.exe` ngày 21/12/2026, máy ở Bảng 5.1.

*Bảng B.1. Các ca kiểm thử chức năng còn lại*

| Mã | FR / UC | Tình huống | Kết quả thực tế | Kết luận |
|---|---|---|---|---|
| TC-01 | NFR-08 | Chạy ở thư mục mới, không có FFmpeg trong PATH | Tự kiểm tra đạt mọi mục; cửa sổ hiện sau 1,6 s | Đạt |
| TC-09 | FR-09, FR-11, FR-12 / UC05, UC09 | Sửa nội dung dòng có ⚠, hoàn tác, làm lại | Lưu đúng, ⚠ tắt; hoàn tác trả lại cả ⚠ | Đạt |
| TC-11 | FR-09, FR-11 / UC05, UC09 | Gộp với dòng sau; gộp ở dòng cuối | Mốc và chữ đúng; dòng cuối bị từ chối | Đạt |
| TC-12 | FR-09, FR-11 / UC05, UC09 | Thêm dòng vào khoảng trống, xóa dòng, hoàn tác | Đúng; từ chối khi đang ở trong một dòng | Đạt |
| TC-13 | FR-10, FR-11 / UC06, UC09 | Dịch dòng 2–5 thêm 500 ms; dịch −999 999 ms | Chỉ 4 dòng đổi, báo chồng lấn với dòng 6; mốc âm bị từ chối | Đạt |
| TC-14 | FR-10 / UC06 | Đặt mốc bằng `[`, `]` và nút ±100 ms | Mốc, thời lượng, CPS cập nhật đúng | Đạt |
| TC-15 | FR-13 / UC07 | Bảng kiểm tra, F7, F8, cập nhật tức thì | Lỗi hiện sau ≤ 0,2 s, mất sau khi hoàn tác | Đạt |
| TC-17 | FR-13, FR-14 / UC07, UC08 | Sửa chồng lấn; xuất khi còn cảnh báo | Khoảng cách sau sửa 80 ms; hỏi trước khi xuất; phát hiện lỗi L10 | Đạt |
| TC-18 | FR-13 / UC07 | Nới thời gian cho dòng đọc quá nhanh | Đổi 3 dòng, giữ khoảng cách 80 ms; hoàn tác một bước | Đạt |
| TC-20 | FR-05 / UC03 | Nhận dạng lại khi đã có chỉnh sửa tay | Có cảnh báo, có bản SRT dự phòng; hủy thì không đổi | Đạt |
| TC-21 | FR-21 / UC11 | Từ điển tên riêng với mô hình small | "Rizin" viết đúng từ 0 lên 2 lần; 4 tên khác vẫn đúng | Đạt |
| TC-24 | FR-06 / UC03 | Đóng ứng dụng khi đang nhận dạng | Có hỏi lại; thoát sau 2,4 s; không có phụ đề dở dang | Đạt |

## Phụ lục C. Mẫu tệp đầu ra

Hình C.1 và Hình C.2 trích hai dòng phụ đề đầu của hai tệp do bản `.exe` xuất từ clip bản tin 41 giây, mô hình large-v3-turbo. Nội dung hai dòng này chưa sửa tay, nên còn lỗi nhận dạng như "Tự cố" (đúng là "Sự cố").

```text
1
00:00:01,330 --> 00:00:04,130
Tự cố xảy ra khi hiệp 3 chỉ còn 9 giây,

2
00:00:04,590 --> 00:00:09,390
Hamada quật Sekihara xuống sàn khiến
phần sau đầu đối thủ đập mạnh xuống thảm.
```

*Hình C.1. Trích tệp SRT*

```text
WEBVTT

1
00:00:01.330 --> 00:00:04.130
Tự cố xảy ra khi hiệp 3 chỉ còn 9 giây,

2
00:00:04.590 --> 00:00:09.390
Hamada quật Sekihara xuống sàn khiến
phần sau đầu đối thủ đập mạnh xuống thảm.
```

*Hình C.2. Trích tệp WebVTT*

Hai tệp chỉ khác phần đầu và dấu phân cách mili-giây. Dòng số 2 kết thúc muộn hơn so với Bảng 4.3 (9 390 thay vì 9 050 ms) vì mốc cuối của dòng này đã đổi khi chạy ca TC-16 và TC-17 (tạo rồi sửa chồng lấn). Không có mẫu ASS, vì phiên bản v1.0 chưa xuất định dạng này.
