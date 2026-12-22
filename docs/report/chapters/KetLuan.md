# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. Kết quả đạt được

**Về sản phẩm.** Em đã xây dựng ứng dụng SubStudio chạy trên Windows, đi trọn luồng từ video đến tệp phụ đề: nhập và kiểm tra video, trích âm thanh, nhận dạng giọng nói offline có tiến trình và hủy, tự chia dòng phụ đề theo quy tắc, xem trước đồng bộ với video, biên tập có hoàn tác, kiểm tra lỗi trước khi xuất và xuất SRT, WebVTT. Trong 21 yêu cầu chức năng, 15 yêu cầu hoàn thành, 2 yêu cầu hoàn thành một phần và 4 yêu cầu chưa làm (mục 5.5.1). Các yêu cầu mức bắt buộc (Must) đều đã có; riêng FR-05 còn thiếu tùy chọn tắt lọc khoảng lặng (VAD).

Các kết quả chính, có số đo đi kèm ở Chương 5:

- Với mô hình mặc định large-v3-turbo, tỷ lệ lỗi từ tiếng Việt gộp trên tập thử 4 clip là 6,2%, hệ số thời gian thực 0,43 trên CPU, tức là nhanh hơn thời lượng video.
- Giao diện vẫn phản hồi trong khi nhận dạng; phụ đề hiển thị lệch so với video trung bình 8,1 ms.
- Trên một clip bản tin 41 giây, sửa tay bản nháp AI mất 7 thao tác trong khoảng 100 giây, đưa WER từ 7,7% xuống 1,5%.
- Mã ứng dụng khoảng 6 900 dòng, có 533 test tự động; 24 ca kiểm thử chức năng chạy trên bản .exe cho kết quả 23 ca đạt và 1 ca đạt có hạn chế.

**Về kiến thức và kỹ năng.** Qua đề tài, em đã vận dụng quy trình phát triển lặp, phân tích và thiết kế hướng đối tượng bằng UML, thiết kế kiến trúc phân lớp có kiểm tra phụ thuộc tự động, áp dụng các mẫu Command và Strategy. Em cũng học được cách tích hợp mô hình AI vào ứng dụng một cách có kiểm soát: giữ nguyên kết quả gốc của mô hình, tách khỏi dữ liệu người dùng sửa, và chọn mô hình bằng đo đạc thay vì dựa vào quảng cáo. Việc dùng công cụ hỗ trợ lập trình bằng AI cho thấy phần quan trọng nhất của người phát triển là đặc tả rõ, chia việc hợp lý và kiểm tra kết quả bằng test và số đo.

## 2. Hạn chế

- **Tập thử nhỏ.** Bốn clip chỉ có hai nội dung, đều là giọng đọc; clip có tiếng ồn được trộn nhân tạo. Chưa có hội thoại tự nhiên, giọng miền Nam hay video có nhạc nền. Các con số WER vì vậy chỉ đúng với tập thử này.
- **Clip khó còn nhiều lỗi.** Với clip giọng Hà Tĩnh, WER của mô hình mặc định là 12,7%, so với 2,3% ở clip giọng Bắc. Clip này còn được thu bằng điện thoại và nhỏ tiếng hơn, nên chưa tách được bao nhiêu phần do giọng nói.
- **Tốc độ đọc.** Với các clip giọng đọc nhanh, từ 28,6% đến 78,6% số dòng vẫn vượt 17 ký tự/giây; lệnh nới thời gian chỉ xử lý được một phần vì thiếu khoảng trống.
- **Từ điển dự án chưa có lợi với mọi mô hình.** Từ điển giúp mô hình small nhận đúng tên riêng hơn, nhưng với large-v3-turbo, WER lại tăng từ 7,7% lên 9,2% trên clip thử.
- **Hủy nhận dạng chậm với mô hình lớn.** Với large-v3-turbo, lệnh hủy có thể mất khoảng 10 giây mới dừng hẳn, vì chỉ dừng được giữa hai đoạn.
- **Còn chức năng chưa làm hoặc làm một phần:** chưa xuất ASS, chưa nhập tệp SRT có sẵn, chưa có tìm và thay thế, chưa có nhận dạng trực tuyến; chưa có màn hình cài đặt riêng và chưa tắt được VAD. Chưa có hiển thị dạng sóng âm thanh để căn mốc.
- **Lỗi nhỏ còn tồn tại:** Ctrl+Z không có tác dụng khi con trỏ đang ở ô nhập mốc thời gian.
- **Triển khai.** Gói ứng dụng nặng 852 MB chưa kể mô hình; mô hình phải tải ở lần dùng đầu. Bản .exe mới chạy trên máy phát triển, chưa thử trên máy Windows khác.
- **Đánh giá hiệu quả.** Chưa đo so sánh thời gian làm phụ đề bằng sản phẩm với làm thủ công từ đầu.

## 3. Hướng phát triển

**Ngắn hạn – hoàn thiện phần đã thiết kế:**

- Bộ ghi ASS (hàm định dạng mốc đã có), nhập tệp SRT có sẵn, tìm và thay thế.
- Màn hình cài đặt quy tắc phụ đề và tùy chọn VAD.
- Khung dạng sóng âm thanh để căn mốc chính xác hơn.
- Nhận dạng qua dịch vụ trực tuyến thông qua giao diện `IAsrEngine` đã có sẵn.
- Thử nghiệm trên nhiều máy Windows và mở rộng tập thử với hội thoại, giọng miền Nam, video có nhạc nền.

**Trung hạn – thêm tính năng mới:**

- Dịch phụ đề sang ngôn ngữ khác.
- Nhận diện người nói để ghi tên người nói trong phụ đề.
- Rút ngắn thời gian hủy bằng cách chạy nhận dạng trong tiến trình riêng.

**Dài hạn – nâng chất lượng nhận dạng:**

- Phụ đề thời gian thực cho buổi phát trực tiếp.
- Tinh chỉnh mô hình theo lĩnh vực, ví dụ bài giảng công nghệ thông tin, dựa trên dữ liệu người dùng đã sửa.
