# MỞ ĐẦU

## 1. Lý do chọn đề tài

Phụ đề giúp người khiếm thính tiếp cận nội dung video, giúp người xem ở nơi không bật được âm thanh và hỗ trợ người học ngoại ngữ. Tuy vậy, làm phụ đề thủ công rất tốn công. Người làm phải nghe và gõ lại toàn bộ lời nói, sau đó căn mốc thời gian cho từng dòng. Vì vậy nhiều video bài giảng và video cá nhân không có phụ đề.

Các mô hình nhận dạng giọng nói mã nguồn mở như Whisper hiện đã đủ tốt để tạo bản nháp có mốc thời gian, kể cả với tiếng Việt, và chạy được trên máy tính cá nhân không có GPU. Bản nháp vẫn còn lỗi, nên người dùng cần một công cụ để duyệt, sửa và kiểm tra trước khi xuất tệp. Đề tài "Xây dựng ứng dụng Desktop tạo và biên tập phụ đề video tự động tích hợp AI" được chọn để giải quyết bài toán này. Đề tài đồng thời là dịp vận dụng đầy đủ quy trình phát triển phần mềm ứng dụng của học phần.

## 2. Mục tiêu

Mục tiêu sản phẩm, đặt ở dạng kiểm chứng được:

- Tạo bản nháp phụ đề tiếng Việt và tiếng Anh cho video, xử lý hoàn toàn trên máy người dùng.
- Thời gian nhận dạng với mô hình mặc định không vượt quá thời lượng video khi chỉ dùng CPU.
- Giao diện không bị treo khi xử lý; tác vụ dài có tiến trình và hủy được.
- Cho phép duyệt và sửa phụ đề khi xem video, kiểm tra lỗi theo quy tắc trình bày, xuất tệp SRT và WebVTT đúng chuẩn.

Mục tiêu học phần là thực hiện đủ các bước xác định yêu cầu, phân tích, thiết kế, cài đặt, kiểm thử và đánh giá, có tài liệu và minh chứng cho từng bước.

## 3. Đối tượng và phạm vi

Người dùng mục tiêu là người tự làm video có lời nói, như giảng viên, sinh viên và người làm nội dung cá nhân, làm việc một mình trên máy tính Windows.

Phạm vi được chia ba mức. Mức cốt lõi gồm luồng hoàn chỉnh từ nhập video, nhận dạng, biên tập có hoàn tác, kiểm tra lỗi đến xuất SRT và WebVTT. Mức mở rộng gồm đánh dấu đoạn AI không chắc chắn, từ điển tên riêng, liên kết lại video, xuất ASS và nhận dạng trực tuyến. Mức tương lai gồm dịch phụ đề, nhận diện người nói và phụ đề thời gian thực. Đề tài không huấn luyện mô hình, chỉ dùng mô hình có sẵn.

## 4. Phương pháp thực hiện

- **Khảo sát:** tìm hiểu các công cụ làm phụ đề hiện có và tài liệu kỹ thuật chính thức của các công nghệ liên quan.
- **Phân tích và thiết kế hướng đối tượng:** mô hình hóa yêu cầu bằng biểu đồ UML (ca sử dụng, hoạt động, lớp, tuần tự, trạng thái); thiết kế kiến trúc phân lớp.
- **Phát triển lặp:** ba vòng, mỗi vòng cho ra một phiên bản chạy được, có kiểm thử tự động và nhật ký phát triển. Phần cài đặt sử dụng công cụ hỗ trợ lập trình bằng AI để sinh mã theo đặc tả của từng vòng.
- **Kiểm thử và đo đạc:** kiểm thử đơn vị và tích hợp bằng pytest, ca kiểm thử chức năng trên bản đóng gói, đo tỷ lệ lỗi từ (WER) và hệ số thời gian thực (RTF) để chọn mô hình mặc định.

## 5. Bố cục báo cáo

Ngoài Mở đầu và Kết luận, báo cáo gồm năm chương:

- **Chương 1** khảo sát bài toán, các công cụ hiện có và xác định mục tiêu, phạm vi.
- **Chương 2** trình bày cơ sở về phụ đề, xử lý âm thanh, nhận dạng giọng nói và lựa chọn công nghệ.
- **Chương 3** phân tích yêu cầu, mô hình hóa ca sử dụng, quy trình và quy tắc nghiệp vụ.
- **Chương 4** thiết kế kiến trúc, lớp, tương tác, thành phần AI, dữ liệu và giao diện.
- **Chương 5** trình bày cài đặt, kiểm thử và đánh giá kết quả bằng số liệu đo.
