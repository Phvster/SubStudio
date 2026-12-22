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
5. Bấm Ctrl+E để xuất SRT hoặc Ctrl+Shift+E để xuất VTT. Xuất ASS ở menu Tệp; Ctrl+Alt+E xuất video MP4 có phụ đề in sẵn.

**Phím tắt thêm ở v1.1.** Ctrl+F tìm, Ctrl+H tìm và thay thế; Ctrl+I nhập phụ đề SRT/VTT; Ctrl+Alt+E xuất video có phụ đề; Ctrl+, mở Cài đặt (thư mục mô hình, mô hình mặc định theo ngôn ngữ, VAD, giao diện sáng/tối, kiểu chữ ASS, quy tắc phụ đề của dự án). Trên dải dạng sóng: bấm khối để chọn dòng, bấm chỗ trống để tua, kéo mép khối để đổi mốc, lăn chuột để phóng to hoặc thu nhỏ.

**Kiểm tra bản cài.** Lệnh sau ghi kết quả tự kiểm tra ra tệp JSON; mọi mục đạt thì tệp có `"all_ok": true`.

```text
.\SubStudio.exe --self-check kq.json "D:\duong dan\video.mp4"
```

**Gỡ cài đặt.** Xóa thư mục `SubStudio`. Dự án nằm riêng, mặc định ở `Documents\SubStudio` (hoặc thư mục đã chọn khi tạo dự án), nên không bị mất.

## Phụ lục B. Danh sách ca kiểm thử còn lại

Bảng B.1 gồm 21 ca chưa trình bày ở Bảng 5.5: 12 ca của v1.0 và 9 ca mới TC-25 đến TC-33. Kết quả ghi theo lần chạy tự động trên bản `.exe` v1.1 ngày 22/12/2026, máy ở Bảng 5.1. Toàn bộ các bước và kết quả mong đợi có trong tệp `docs/TEST_CASES.md` của mã nguồn.

*Bảng B.1. Các ca kiểm thử chức năng còn lại*

| Mã | FR / UC | Tình huống | Kết quả thực tế | Kết luận |
|---|---|---|---|---|
| TC-01 | NFR-08 | Chạy ở thư mục mới, không có FFmpeg trong PATH | Tự kiểm tra đạt mọi mục; cửa sổ hiện sau 0,72 s (trung vị 5 lần) | Đạt |
| TC-09 | FR-09, FR-11, FR-12 / UC05, UC09 | Sửa nội dung dòng có ⚠, hoàn tác, làm lại | Lưu đúng, ⚠ tắt; hoàn tác trả lại cả ⚠ | Đạt |
| TC-11 | FR-09, FR-11 / UC05, UC09 | Gộp với dòng sau; gộp ở dòng cuối | Mốc và chữ đúng; dòng cuối bị từ chối | Đạt |
| TC-12 | FR-09, FR-11 / UC05, UC09 | Thêm dòng vào khoảng trống, xóa dòng, hoàn tác | Đúng; từ chối khi đang ở trong một dòng | Đạt |
| TC-13 | FR-10, FR-11 / UC06, UC09 | Dịch dòng 2–5 thêm 500 ms; dịch −999 999 ms | Chỉ 4 dòng đổi; mốc âm bị từ chối, không dòng nào đổi | Đạt |
| TC-14 | FR-10 / UC06 | Đặt mốc bằng `[`, `]` và nút ±100 ms | Mốc, thời lượng, CPS cập nhật đúng | Đạt |
| TC-15 | FR-13 / UC07 | Bảng kiểm tra, F7, F8, cập nhật tức thì | Lỗi hiện sau ≤ 0,1 s, mất sau khi hoàn tác | Đạt |
| TC-17 | FR-13, FR-14 / UC07, UC08 | Sửa chồng lấn; xuất khi còn cảnh báo | Khoảng cách sau sửa 80 ms; hỏi trước khi xuất. Ctrl+Z ở ô giờ có tác dụng (lỗi L10 của v1.0 đã sửa) | Đạt |
| TC-18 | FR-13 / UC07 | Nới thời gian cho dòng đọc quá nhanh | Đổi 5 dòng, giữ khoảng cách 80 ms; hoàn tác một bước | Đạt |
| TC-20 | FR-05 / UC03 | Nhận dạng lại khi đã có chỉnh sửa tay | Có cảnh báo, có bản SRT dự phòng; hủy thì không đổi | Đạt |
| TC-21 | FR-21 / UC11 | Từ điển tên riêng với mô hình small | "Rizin" viết đúng từ 0 lên 2 lần; 4 tên khác vẫn đúng | Đạt |
| TC-24 | FR-06 / UC03 | Đóng ứng dụng khi đang nhận dạng | Có hỏi lại; thoát sau 0,8 s; không có phụ đề dở dang | Đạt |
| TC-25 | FR-01 / UC01 | Màn hình khởi động, thẻ dự án gần đây | Thẻ ghi tên, tình trạng video và phụ đề, lần sửa cuối; nhấp thẻ mở đúng dự án | Đạt |
| TC-26 | FR-20, FR-13 / UC10 | Quy tắc phụ đề trong Cài đặt | Giá trị sai thì không cho lưu; CPS 12: cảnh báo tăng 12 → 18, phụ đề không bị chia lại, mở lại vẫn giữ. Lần đầu ô số vẽ hỏng (L13), đã sửa | Đạt sau khi sửa |
| TC-27 | FR-05, FR-20 / UC03, UC10 | Tắt VAD; mô hình mặc định theo ngôn ngữ | Hộp Tạo phụ đề gợi ý đúng mô hình đã đặt; lần chạy ghi `vad_filter: false` | Đạt |
| TC-28 | FR-18, FR-11 / UC05, UC09 | Tìm và thay thế | Đếm đúng 4 chỗ; phân biệt hoa thường, nguyên từ đúng; chữ gõ tổ hợp vẫn tìm thấy; Thay tất cả hoàn tác một bước | Đạt |
| TC-29 | FR-17, FR-11 / UC01, UC09 | Nhập SRT, VTT; tệp VTT hỏng | Tệp hỏng: báo dòng 6, không đổi gì. Nhập 13 dòng `imported`, hoàn tác được | Đạt |
| TC-30 | FR-15 / UC08 | Xuất ASS, mở bằng VLC | 12/12 dòng, mốc khớp; VLC hiện chữ trắng viền đen, giữa dưới | Đạt |
| TC-31 | FR-22 / UC08 | Xuất video có phụ đề; hủy giữa chừng | Bị chặn khi có lỗi nghiêm trọng; xuất 7,8 s, MP4 đúng kích thước và độ dài. Lần đầu hủy phải chờ 4,2 s (L11), sau khi sửa dừng ngay | Đạt sau khi sửa |
| TC-32 | FR-20 / UC10 | Giao diện tối, mở lại ứng dụng | Đổi ngay, giữ sau khi mở lại. Lần đầu mở bảng kiểm tra làm cửa sổ cao hơn màn hình (L12), đã sửa | Đạt sau khi sửa |
| TC-33 | FR-10, FR-11 / UC06, UC09 | Tua và kéo mép khối trên dải dạng sóng | Nhấp tua đúng chỗ; kéo mép đổi mốc đúng lượng kéo; Ctrl+Z trả lại | Đạt |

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

Hai tệp chỉ khác phần đầu và dấu phân cách mili-giây. Dòng số 2 kết thúc muộn hơn so với Bảng 4.3 (9 390 thay vì 9 050 ms) vì mốc cuối của dòng này đã đổi khi chạy ca TC-16 và TC-17 (tạo rồi sửa chồng lấn). Hình C.3 trích tệp ASS do bản `.exe` v1.1 xuất ở ca TC-30 (một lần nhận dạng khác, nên mốc khác hai hình trên). Dòng `Format` của phần kiểu được lược bớt.

```text
[Script Info]
; Tạo bởi SubStudio
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Style: Default,Arial,60,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,
       0,0,0,0,100,100,0,0,1,3,0,2,60,60,50,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:01.30,0:00:04.14,Default,,0,0,0,,Tự cố xảy ra khi hiệp 3 chỉ còn 9 giây,
Dialogue: 0,0:00:04.60,0:00:09.04,Default,,0,0,0,,Hamada quật Sekihara xuống sàn khiến\Nphần sau đầu đối thủ đập mạnh xuống thảm.
```

*Hình C.3. Trích tệp ASS*

Mốc ASS chỉ có hai chữ số phần trăm giây, và hai dòng chữ của một phụ đề nối bằng `\N`. Dòng `Style` trong tệp thật nằm trên một dòng; ở đây ngắt làm hai cho vừa trang.
