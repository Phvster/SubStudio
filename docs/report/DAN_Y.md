# Dàn ý báo cáo – Ứng dụng Desktop tạo và biên tập phụ đề tự động tích hợp AI

Dec 19, 2026 · @Minh

## Tóm tắt

Đề xuất cấu trúc **5 chương** thay cho 3 chương của mẫu, dành **40/58 trang nội dung chính (≈ 69%)** cho phân tích yêu cầu, thiết kế, cài đặt và kiểm thử.

- **Tài liệu đã đọc đủ, không tệp nào lỗi:** Nhóm 7 – Quizlet (PDF, 72 trang), Nhóm 16 – FITFO (PDF, 53 trang), Nhóm 17 – Mạng xã hội (DOCX, ≈ 52 trang khi xuất PDF). Các trang sơ đồ UML, CSDL cũng đã được mở xem trực tiếp.
- **Ba mẫu dùng chung một khung:** Cơ sở lý thuyết → Phân tích thiết kế → Cài đặt/Thực nghiệm → Kết luận. Báo cáo mới giữ trình tự này nhưng bổ sung 4 nội dung cả ba mẫu đều thiếu: yêu cầu phi chức năng, kiến trúc, biểu đồ lớp thực chất, kiểm thử.
- **Định hướng sản phẩm:** ứng dụng Desktop chạy offline. AI (faster-whisper) chỉ tạo bản nháp phụ đề; người dùng duyệt, sửa rồi mới xuất SRT/VTT.
- **Phương án trang:** 70 trang = toàn bộ tài liệu, từ bìa đến phụ lục; nội dung chính 58 trang. Phương án thay thế ở Phần V.

**Giả định cần xác nhận** (chi tiết ở Phần VI): nhóm dùng Python + PySide6; video tiếng Việt hoặc tiếng Anh, dài ≤ 60 phút; máy Windows không có GPU; sản phẩm được lập trình song song với báo cáo.

**Cách dùng tài liệu:** Phần IV là khung viết chính, số trang ghi ngay trong tiêu đề từng mục. Các mã FR, NFR, UC, BR, TC được dùng thống nhất để truy vết từ yêu cầu tới kiểm thử.

## Quyết định đã chốt (19/12/2026)

Các giả định ở Phần II.7 và câu hỏi ở Phần VI.4 được thay bằng các quyết định sau.

| Hạng mục | Quyết định |
| --- | --- |
| Công nghệ | Python + PySide6 |
| Hệ điều hành | Chỉ Windows 10/11 |
| Ngôn ngữ video | Tiếng Việt + tiếng Anh (chọn hoặc tự phát hiện) |
| Phần cứng | Chỉ CPU, int8 |
| Mô hình AI | faster-whisper, mặc định small, cho chọn tiny → medium |
| Phạm vi | Chức năng cốt lõi + đánh dấu đoạn AI không chắc (FR-12) |
| Trình phát | Qt Multimedia, dự phòng libVLC |
| Lưu trữ | SQLite, mỗi dự án một tệp |
| Đóng gói | .exe bằng PyInstaller, tải mô hình ở lần chạy đầu |
| Số trang | 70 trang = toàn bộ tệp (phương án A) |
| Cấu trúc | 5 chương |
| Định dạng nộp | Word .docx theo mẫu khoa |
| Cách làm | Tự code bằng Claude Code theo đặc tả và prompt từng vòng; làm song song sản phẩm và báo cáo theo 3 vòng lặp |
| Nhân sự | Làm một mình (mục 1.5 bỏ phân công, thay bằng kế hoạch theo tuần) |
| Hạn nộp | 01/01/2027; mục tiêu xong 26/12/2026, 27/12–01/01 dự phòng |

## Phần I. Phân tích tài liệu mẫu

Ba báo cáo mẫu cùng học phần, cùng giảng viên hướng dẫn (ThS. Bùi Thị Như, KMA, 2024) nên có chung một khung 3 chương. Đây là khung nên giữ; phần cần sửa là mức độ chính xác của mô hình hóa và sự thiếu vắng kiểm thử.

### I.1. Tổng quan các tài liệu

| Tiêu chí | Nhóm 7 – Quizlet | Nhóm 16 – FITFO | Nhóm 17 – Mạng xã hội |
| --- | --- | --- | --- |
| Tệp, dung lượng | PDF, 72 trang | PDF, 53 trang | DOCX, ≈ 52 trang khi xuất PDF (khổ Letter, Times New Roman 13) |
| Nội dung chính | App học flashcard trên Android: Kotlin, .NET, MongoDB | App nhắn tin, đăng bài, đăng tin: Kotlin, Node.js + Socket.io, MongoDB, Firebase Storage | Mạng xã hội chia sẻ ảnh: Flutter, Firebase |
| Cấu trúc chương | C1 Cơ sở lý thuyết (tổng quan, khảo sát, công nghệ) · C2 Phân tích thiết kế (use case, đặc tả, tuần tự, CSDL) · C3 Cài đặt và thực nghiệm (cài công cụ, 14 nhóm giao diện) · Kết luận | C1 Cơ sở đề tài (phạm vi, mục tiêu, khảo sát 4 app, công nghệ) · C2 Phân tích thiết kế (tác nhân, 19 bảng đặc tả, 14 biểu đồ tuần tự, CSDL) · C3 Triển khai (cấu trúc mã client/server, 1 trang giao diện) · Kết luận | C1 Cơ sở lý thuyết (mục tiêu, chức năng, Flutter, Firebase, công cụ) · C2 Phân tích thiết kế (tác nhân, use case, tuần tự, đặc tả, bảng lớp, database) · C3 Thực nghiệm và đánh giá · Tổng kết |
| Phương pháp trình bày | Văn xuôi + bảng đặc tả + sơ đồ draw.io; nhiều ảnh chụp giao diện kèm mô tả thao tác | Bảng đặc tả dạng STT–Thuộc tính–Mô tả; có “Tổng kết chương”; ảnh cây thư mục mã nguồn | Bảng đặc tả nhiều trường; mỗi chức năng ở C3 trình bày “Giao diện – Mô tả” |
| Điểm đáng học | Đặc tả use case đủ trường, luồng thay thế ghi rõ thông báo lỗi; tuần tự dùng ký hiệu boundary–control–entity; CSDL có bảng mô tả đối tượng + bảng cấu trúc trường | Có phạm vi, mục tiêu rõ; đặc tả gắn với cài đặt thật (Retrofit, Socket); trình bày cấu trúc mã nguồn theo package/thư mục; hạn chế nêu cụ thể | Mẫu đặc tả giàu nhất (trạng thái trước/sau, điểm mở rộng, tần suất); có mục biểu đồ lớp; gộp thực nghiệm với đánh giá |
| Điểm chưa hợp lý | Lý thuyết công nghệ dài, có thông tin sai (viết MongoDB không có transaction, trong khi MongoDB hỗ trợ giao dịch đa tài liệu từ bản 4.0); include/extend dùng ngược; ≈ 5 trang hướng dẫn cài MongoDB Compass, Figma; C3 dài 28 trang, chủ yếu ảnh | Hình 2.10 ghi “tuần tự Nhắn tin” nhưng vẽ luồng tìm kiếm theo số điện thoại; đặc tả Nhắn tin có “gọi giọng nói” trong khi Kết luận ghi chưa có gọi thoại; Bảng 2.11 (Xóa tin) chép mô tả của Thêm tin; số liệu người dùng các app không có nguồn | Tác nhân gồm “Nhà phát triển”, “Nhà đầu tư”; 8 biểu đồ tuần tự cùng một khuôn Form–Hệ thống–Database; sơ đồ CSDL có cả bảng “post” và “posts”, kiểu quan hệ trong khi backend là Firebase; nêu Agile, Scrum, blockchain nhưng không dùng |

### I.2. Phân tích cấu trúc và phân bổ dung lượng

Theo mục lục, phần Phân tích thiết kế luôn dài 19–24 trang. Phần Cài đặt dao động 8–28 trang, chủ yếu do số lượng ảnh giao diện.

| Khối | Nhóm 7 | Nhóm 16 | Nhóm 17 |
| --- | --- | --- | --- |
| Phần đầu (trước Chương 1) | 11 | 8 | ≈ 6 |
| Chương 1 – Cơ sở | 12 | 11 | 10 |
| Chương 2 – Phân tích thiết kế | 19 | 24 | 19 |
| Chương 3 – Cài đặt, thực nghiệm | 28 | 8 | 10 |
| Kết luận + Tài liệu tham khảo | 2 | 2 | 2 |
| Kiểm thử | không có | không có | không có |

### I.3. Phương pháp nên kế thừa

1. **Trình tự 3 khối** Cơ sở → Phân tích thiết kế → Cài đặt, kết thúc bằng Kết luận gồm kết quả – hạn chế – hướng phát triển.
2. **Phần đầu đầy đủ:** nhận xét của GVHD, mục lục, danh mục từ viết tắt, danh mục hình, danh mục bảng (Nhóm 7 làm đủ nhất).
3. **Đặc tả use case dạng bảng:** hợp nhất mẫu của Nhóm 7 (luồng thay thế ghi rõ thông báo) và Nhóm 17 (trạng thái trước/sau, điểm mở rộng).
4. **Biểu đồ tuần tự theo boundary–control–entity** như Nhóm 7, Nhóm 16.
5. **Thiết kế dữ liệu = sơ đồ + bảng mô tả đối tượng + bảng cấu trúc trường** như Nhóm 7.
6. **Trình bày cấu trúc mã nguồn** theo thư mục/module như Nhóm 16, vì nó chứng minh sản phẩm có thật.
7. **Giao diện kèm mô tả luồng thao tác** như Nhóm 7, nhưng có giới hạn số ảnh.
8. **“Tổng kết chương”** 3–5 câu như Nhóm 16, để nối mạch giữa các chương.

### I.4. Những điểm cần điều chỉnh

- **Thiếu yêu cầu phi chức năng, kiến trúc tổng thể, kiểm thử** ở cả ba mẫu. Đây là các nội dung giảng viên học phần Phát triển phần mềm thường hỏi.
- **Quan hệ include/extend dùng sai:** Nhóm 7 vẽ “Đăng nhập” include “Đăng ký”; Nhóm 16 dùng extend cho chức năng chính “Đăng bài viết”; Nhóm 17 nối các use case bằng đường liên kết thường.
- **Biểu đồ tuần tự rập khuôn:** cùng một khuôn cho mọi chức năng, không có khung alt/loop/opt, tên đối tượng không khớp mã nguồn.
- **Mô hình dữ liệu không khớp công nghệ:** vẽ quan hệ kiểu SQL cho MongoDB hoặc Firebase; khóa ngoại sai kiểu.
- **Lý thuyết công nghệ chung chung:** khái niệm – ưu – nhược – lịch sử, có chỗ lỗi thời (Nhóm 17 viết Flutter Desktop “chưa chính thức”). Không mẫu nào giải thích *vì sao chọn* công nghệ.
- **Mâu thuẫn giữa phân tích và kết quả:** chức năng được đặc tả nhưng không làm, hoặc hứa trong Chương 1 (đăng nhập Google, hashtag, kiểm duyệt) mà không phân tích tiếp.
- **Đánh giá không có số liệu;** tài liệu tham khảo chủ yếu là blog.
- **Tác nhân sai khái niệm:** người phát triển, nhà đầu tư không phải tác nhân của hệ thống.

## Phần II. Phân tích đề tài mới

Bản chất đề tài là **phần mềm biên tập phụ đề có AI hỗ trợ bước tạo bản nháp**, không phải bài toán nghiên cứu AI. Giá trị sản phẩm nằm ở chỗ người dùng duyệt và sửa kết quả AI nhanh, rồi xuất được tệp hợp lệ.

### II.1. Bài toán và mục tiêu

- **Đầu vào:** một tệp video (mp4, mkv, mov, avi, webm…) có lời thoại.
- **Đầu ra:** tệp phụ đề SRT, WebVTT (và ASS nếu làm mở rộng) khớp thời gian với video, cùng tệp dự án để mở lại và sửa tiếp.
- **Xử lý:** kiểm tra video → trích âm thanh → nhận dạng giọng nói có mốc thời gian → chia thành các dòng phụ đề theo quy tắc → người dùng sửa chữ, chỉnh mốc khi xem video → kiểm tra lỗi → xuất tệp.
- **Mục tiêu sản phẩm (đo được):** tạo bản nháp phụ đề cho video 10 phút mà không cần Internet; người dùng sửa và xuất được tệp mở đúng trên trình phát phổ biến (ví dụ VLC); mọi tác vụ dài chạy nền, có tiến trình và hủy được.
- **Mục tiêu học phần:** thể hiện đủ quy trình phát triển phần mềm: yêu cầu → phân tích → thiết kế → cài đặt → kiểm thử → đánh giá.

### II.2. Đối tượng sử dụng

Ứng dụng Desktop dùng cho **một người dùng trên một máy**, dữ liệu lưu cục bộ. Vì vậy không có tài khoản, đăng nhập hay quản trị viên; thêm các chức năng này chỉ để giống mẫu sẽ là chức năng giả.

| Nhóm người dùng | Nhu cầu chính | Hệ quả cho thiết kế |
| --- | --- | --- |
| Sinh viên, giảng viên làm video bài giảng | Phụ đề tiếng Việt cho video 10–60 phút, ít thời gian | Ưu tiên nhận dạng tiếng Việt, chạy nền, tự lưu |
| Người làm nội dung cá nhân | Phụ đề nhanh cho video ngắn, đúng nhịp đọc | Quy tắc độ dài dòng, tốc độ đọc; xem trước đồng bộ |
| Người làm phụ đề cho video họp, hội thảo nội bộ | Không muốn tải dữ liệu lên dịch vụ ngoài | Mặc định xử lý offline; cảnh báo khi dùng dịch vụ trực tuyến |

Tác nhân trong mô hình use case: **Người dùng** (tác nhân chính) và **Dịch vụ nhận dạng trực tuyến** (tác nhân hệ thống, chỉ xuất hiện nếu làm chế độ API). FFmpeg và mô hình AI cục bộ là thành phần bên trong, không phải tác nhân.

### II.3. Phạm vi chức năng

Ba mức dưới đây là cam kết của báo cáo. Chương 5 phải đối chiếu lại đúng bảng này để ghi rõ đã làm, làm một phần hay chưa làm.

| Chức năng | Mức | Lý do xếp mức |
| --- | --- | --- |
| Quản lý dự án: tạo, mở, lưu, danh sách gần đây | Cốt lõi | Dữ liệu biên tập phải mở lại được |
| Nhập video, kiểm tra định dạng và luồng âm thanh | Cốt lõi | Chặn lỗi sớm, trước khi chạy AI tốn thời gian |
| Trích âm thanh (FFmpeg) | Cốt lõi | Đầu vào chuẩn cho mô hình |
| Nhận dạng offline (faster-whisper), chọn mô hình và ngôn ngữ, tiến trình, hủy | Cốt lõi | Phần AI trung tâm của đề tài |
| Phân đoạn phụ đề theo bộ quy tắc | Cốt lõi | Đầu ra thô của mô hình chưa phải phụ đề dùng được |
| Xem trước video kèm phụ đề đồng bộ | Cốt lõi | Không xem thì không chỉnh mốc được |
| Sửa nội dung; thêm, xóa, tách, gộp dòng | Cốt lõi | Khắc phục lỗi nhận dạng |
| Chỉnh thời gian; đặt mốc theo vị trí phát; dịch thời gian hàng loạt | Cốt lõi | Khắc phục lệch mốc |
| Hoàn tác / làm lại | Cốt lõi | Thiếu chức năng này, trình biên tập khó dùng |
| Kiểm tra lỗi phụ đề (chồng lấn, thời lượng, tốc độ đọc, độ dài dòng) | Cốt lõi | Bảo đảm tệp xuất hợp lệ |
| Xuất SRT và WebVTT | Cốt lõi | Hai định dạng phổ biến nhất |
| Đánh dấu đoạn AI có độ tin cậy thấp | Mở rộng, ưu tiên cao | Chi phí thấp (mô hình đã trả xác suất), trực tiếp giúp xử lý nhận dạng sai |
| Xuất ASS với một kiểu mặc định | Mở rộng | Định dạng phức tạp hơn vì có kiểu chữ |
| Tự lưu và khôi phục sau sự cố | Mở rộng | Tăng độ tin cậy |
| Nhập tệp SRT/VTT có sẵn; tìm và thay thế | Mở rộng | Hữu ích, không thuộc luồng chính |
| Nhận dạng qua API trực tuyến | Mở rộng (có thể chỉ dừng ở thiết kế) | Phải xử lý mất mạng, giới hạn dung lượng, bảo mật khóa API |
| Hiển thị dạng sóng âm thanh để căn mốc | Mở rộng | Giúp căn mốc chính xác, nhưng tốn công cài đặt |
| Dịch phụ đề; nhận diện người nói; sửa lỗi chính tả bằng mô hình ngôn ngữ lớn | Tương lai | Phụ thuộc mô hình hoặc dịch vụ khác; nhận diện người nói qua WhisperX cần token Hugging Face và nhiều tài nguyên |
| Phụ đề thời gian thực; tinh chỉnh mô hình theo miền | Tương lai | Vượt quy mô học phần |
| Đăng nhập, phân quyền, đồng bộ đám mây, cắt ghép video | Không làm | Không phù hợp bản chất ứng dụng |

### II.4. Nghiệp vụ chính và vị trí trong báo cáo

Không phải nghiệp vụ nào cũng thành một use case. Một số là bước con, một số là yêu cầu phi chức năng.

| Nghiệp vụ đặc thù | Mức quan trọng | Hình thức trong báo cáo | Vị trí |
| --- | --- | --- | --- |
| Nhập video, kiểm tra định dạng | Cao | Use case UC02 + đặc tả + tuần tự | 3.4, 4.3.1 |
| Trích xuất âm thanh | Trung bình | Bước include trong UC03, không là use case riêng | 2.2, 5.3.1 |
| Xử lý video dài, dung lượng lớn | Cao | Yêu cầu phi chức năng + xử lý nền, tiến trình | 3.3, 4.4.4, 5.4.5 |
| Chuyển giọng nói thành văn bản | Cao | UC03 + hợp đồng vào/ra của thành phần AI | 2.3, 4.4.1 |
| Xác định mốc thời gian | Cao | Chuẩn hóa mốc về mili-giây, dùng mốc từng từ | 4.4.1, 4.4.2 |
| Phân đoạn thành dòng phụ đề | Cao | Quy tắc nghiệp vụ + thuật toán + kiểm thử đơn vị | 3.5.3, 4.4.2, 5.4.2 |
| Đồng bộ phụ đề với trình phát | Cao | UC04 + tuần tự | 4.3.3, 5.3.3 |
| Sửa nội dung và thời gian | Cao | UC05, UC06 + mẫu Command (hoàn tác) | 3.4.3, 4.2.2 |
| AI nhận dạng sai | Cao | Quy trình duyệt + đánh dấu đoạn cần rà soát + đo WER | 4.4.3, 5.4.4 |
| Xuất và bảo đảm định dạng hợp lệ | Cao | UC07, UC08 + kiểm thử tương thích | 2.1.2, 4.3.4, 5.4.5 |
| Lỗi, tiến trình, hủy tác vụ | Cao | Biểu đồ hoạt động + biểu đồ trạng thái tác vụ | 3.5.2, 4.4.4 |
| Mất Internet khi dùng API | Thấp (chỉ khi làm API) | Thiết kế: thời gian chờ, thử lại, quay về chế độ offline | 4.4.4 |

Lưu ý: ngay cả chế độ offline cũng cần Internet **một lần** để tải mô hình (faster-whisper tải mô hình từ Hugging Face Hub ở lần dùng đầu). Báo cáo cần nêu cách xử lý: đóng gói sẵn mô hình hoặc có bước tải mô hình với tiến trình và báo lỗi mạng.

### II.5. Định hướng công nghệ và kiến trúc (mức đề xuất)

Đề xuất chính: **Python + PySide6 + FFmpeg + faster-whisper + SQLite**, kiến trúc phân lớp chạy trên một máy. Lý do chính: hệ sinh thái nhận dạng giọng nói có sẵn trên Python, nên giao diện và AI chạy cùng một ngôn ngữ, không cần giao tiếp giữa hai tiến trình. Phương án thay thế là C# (WPF) với Whisper.net nếu nhóm mạnh C#.

| Thành phần | Công nghệ đề xuất | Vai trò trong sản phẩm |
| --- | --- | --- |
| Giao diện Desktop | PySide6 (Qt for Python), Qt Widgets | Cửa sổ chính, bảng phụ đề (Model/View), hộp thoại |
| Phát video | Qt Multimedia: QMediaPlayer, QVideoWidget hoặc QGraphicsVideoItem | Phát video, phát tín hiệu vị trí để đồng bộ phụ đề |
| Xử lý media | FFmpeg, ffprobe (gọi qua subprocess) | Đọc thông tin video, trích WAV 16 kHz mono |
| Nhận dạng giọng nói | faster-whisper (CTranslate2), lọc VAD Silero | Văn bản + mốc thời gian đoạn và từng từ, xác suất từng từ |
| Lưu trữ | SQLite (một tệp cho mỗi dự án) | Lưu dữ liệu gốc của AI và phụ đề đã sửa, ghi theo giao dịch |
| Kiểm thử, đóng gói | pytest; PyInstaller | Kiểm thử đơn vị; tạo bản cài cho Windows |

Kiến trúc gồm 4 lớp: Giao diện → Dịch vụ ứng dụng → Miền (Project, Cue, Segment…) → Hạ tầng (FFmpeg, bộ nhận dạng, SQLite, bộ ghi phụ đề). Bộ nhận dạng và bộ ghi phụ đề đi qua giao diện trừu tượng, để thêm API trực tuyến hay định dạng mới mà không sửa lớp giao diện. Không dùng client–server, REST hay microservice vì không có nhu cầu.

*Diagram: AI chỉ tạo bản nháp, người dùng duyệt trước khi xuất (luồng xử lý đề xuất · 7 bước, 1 vòng sửa lỗi)*

AI chỉ tham gia bước nhận dạng. Mọi dòng phụ đề đi qua bước người dùng duyệt và bộ kiểm tra lỗi trước khi xuất; tệp dự án giữ riêng kết quả gốc của AI để so sánh và đo WER.

### II.6. Các vấn đề kỹ thuật cần giải quyết

| Vấn đề | Vì sao khó | Hướng giải quyết | Kiểm chứng bằng |
| --- | --- | --- | --- |
| Thời gian xử lý trên CPU | Video dài, mô hình lớn chạy chậm | Chọn kích thước mô hình; tính toán int8; lọc VAD; chạy nền | Đo hệ số thời gian thực (RTF) theo mô hình |
| Giao diện không bị treo | Nhận dạng chạy nhiều phút | Luồng nền (QThread), gửi tiến trình qua signal | Thao tác UI khi đang nhận dạng |
| Hủy tác vụ | Mô hình đang chạy giữa chừng | faster-whisper trả kết quả dạng generator, nhận dạng chạy dần khi duyệt, nên kiểm tra cờ hủy sau mỗi đoạn; dừng tiến trình FFmpeg | Ca kiểm thử hủy ở nhiều thời điểm |
| Chất lượng mốc thời gian | Mốc từng từ suy ra từ cross-attention nên có sai số; mô hình có thể “bịa” chữ ở đoạn im lặng | Lọc VAD; loại đoạn có xác suất không lời cao; cho người dùng chỉnh mốc | So sánh mốc với nhãn thủ công trên vài clip |
| Đoạn nhận dạng quá dài | Đoạn của mô hình không theo chuẩn phụ đề | Phân đoạn lại theo từ: ≤ 42 ký tự/dòng, ≤ 2 dòng, 0,83–7 giây, ≤ 17 ký tự/giây | Kiểm thử đơn vị; tỷ lệ dòng vi phạm quy tắc |
| Đồng bộ khi phát | Vị trí phát cập nhật theo chu kỳ | Tìm dòng đang hiển thị bằng tìm kiếm nhị phân theo mốc bắt đầu | Đo độ trễ hiển thị |
| Toàn vẹn khi sửa | Tách, gộp, đổi mốc dễ gây chồng lấn | Quy tắc bất biến + bộ kiểm tra + hoàn tác bằng mẫu Command | Kiểm thử đơn vị bộ kiểm tra |
| Định dạng và tiếng Việt | SRT dùng dấu phẩy, VTT dùng dấu chấm, ASS dùng phần trăm giây; dấu tiếng Việt | Bộ ghi riêng cho từng định dạng, UTF-8, chuẩn hóa Unicode NFC | Mở tệp trên VLC, trình duyệt; đọc lại và so sánh |
| Tệp video bị di chuyển | Dự án chỉ lưu đường dẫn | Lưu kích thước, thời điểm sửa của tệp; cho liên kết lại | Ca kiểm thử đổi chỗ tệp |
| Dùng API trực tuyến (nếu làm) | Mất mạng; API của OpenAI giới hạn tệp 25 MB; mốc thời gian chỉ có ở whisper-1, mô hình này đã bị đánh dấu ngừng hỗ trợ | Chia nhỏ âm thanh, thử lại có giãn cách, quay về chế độ offline | Giả lập mất mạng |

### II.7. Giả định

1. Ngôn ngữ chính: tiếng Việt và tiếng Anh; lời nói rõ, ít người nói chồng lên nhau.
2. Máy người dùng: Windows 10/11 64-bit, CPU 4 nhân, RAM 8 GB, không bắt buộc GPU.
3. Video thử nghiệm dài tối đa 60 phút; tập kiểm thử chính gồm các clip 1–10 phút.
4. Dùng mô hình có sẵn, không huấn luyện lại.
5. Nhóm 3–4 sinh viên, khoảng 8–10 tuần.
6. Quy tắc phụ đề (42 ký tự, 17 ký tự/giây…) lấy từ hướng dẫn phụ đề tiếng Việt của Netflix làm tham số mặc định có thể cấu hình, không phải chuẩn bắt buộc.

## Phần III. Đối chiếu và điều chỉnh

Giữ trình tự và cách trình bày của mẫu; thay nội dung không hợp với ứng dụng Desktop có AI; bổ sung các phần mẫu thiếu. Kết quả là 5 chương thay cho 3 chương.

### III.1. Bảng đối chiếu

| Nội dung / cấu trúc trong mẫu | Kế thừa? | Điều chỉnh hoặc lý do | Bổ sung mới |
| --- | --- | --- | --- |
| Phần đầu: nhận xét GVHD, mục lục, danh mục viết tắt, hình, bảng, lời cảm ơn | Có | Giữ nguyên; đổi khổ giấy sang A4 (mẫu Nhóm 17 đang để Letter) | — |
| Lời nói đầu có liệt kê các chương | Có, mở rộng | Đổi thành “Mở đầu” 2 trang: lý do, mục tiêu, đối tượng – phạm vi, phương pháp, bố cục | Phương pháp phát triển lặp |
| Chương 1 gộp tổng quan + công nghệ | Có, tách đôi | Chương 1: bài toán, khảo sát, người dùng, phạm vi. Chương 2: phụ đề, âm thanh, ASR, công nghệ. Đề tài AI cần nền tảng riêng nhưng gọn | — |
| Khảo sát ứng dụng tương tự theo ưu/nhược | Có, đổi dạng | Bảng so sánh theo tiêu chí, kết thúc bằng khoảng trống mà sản phẩm giải quyết | Tiêu chí offline, tiếng Việt, quyền riêng tư |
| Giới thiệu công nghệ: khái niệm – ưu – nhược – lịch sử | Không | Thay bằng bảng so sánh phương án và lý do chọn, gắn với yêu cầu; bỏ phần lịch sử | Bảng “công nghệ – vai trò – yêu cầu liên quan” |
| Hướng dẫn cài công cụ (MongoDB Compass, Figma, Android Studio) | Không | Không chứng minh được năng lực phát triển; chuyển thành 0,5 trang môi trường + phụ lục hướng dẫn chạy | — |
| Xác định tác nhân | Có, sửa khái niệm | Chỉ Người dùng và Dịch vụ nhận dạng trực tuyến (tùy chọn); giải thích vì sao FFmpeg, mô hình AI không phải tác nhân | — |
| Use case đăng ký, đăng nhập, quên/đổi mật khẩu | Không | Ứng dụng đơn người dùng, dữ liệu cục bộ; thêm vào chỉ để giống mẫu là chức năng giả | — |
| Use case tổng quát + phân rã + đặc tả bảng | Có | Hợp nhất mẫu đặc tả Nhóm 7 và Nhóm 17; đặc tả đầy đủ cho 5 use case quan trọng, còn lại tóm tắt; dùng đúng include/extend | Luồng ngoại lệ, quy tắc nghiệp vụ liên quan |
| (Mẫu không có) Yêu cầu chức năng có mã, mức ưu tiên | — | — | Bảng FR-01…FR-20, ưu tiên Must/Should/Could |
| (Mẫu không có) Yêu cầu phi chức năng | — | — | Bảng NFR có tiêu chí đo: hiệu năng, độ tin cậy, riêng tư, tương thích |
| (Mẫu không có) Biểu đồ hoạt động, quy tắc nghiệp vụ | — | — | 2 biểu đồ hoạt động + bảng BR-01…BR-10 |
| Biểu đồ tuần tự cho mọi chức năng | Có, giảm số lượng | 4–5 biểu đồ khác nhau thật, tên lớp khớp mã nguồn, có khung alt/loop/opt; chuyển sang chương Thiết kế | — |
| Bảng thuộc tính/phương thức lớp (Nhóm 17) | Có, nâng cấp | Vẽ biểu đồ lớp thật cho lớp miền và lớp dịch vụ, kèm bảng trách nhiệm | Mẫu thiết kế Strategy, Command |
| Thiết kế CSDL: sơ đồ + bảng cấu trúc | Có | Lược đồ SQLite khớp công nghệ, có ràng buộc (CHECK, khóa ngoại) | Giải thích vì sao chọn SQLite thay JSON |
| (Mẫu không có) Kiến trúc, thành phần, triển khai | — | — | Sơ đồ phân lớp, component, deployment |
| (Mẫu không có) Thiết kế thành phần AI | — | — | Hợp đồng vào/ra, thuật toán phân đoạn, xử lý giới hạn mô hình, biểu đồ trạng thái tác vụ |
| Thiết kế giao diện trên Figma | Có | Wireframe gắn với luồng thao tác, sau đó mới là ảnh thật | Sơ đồ luồng màn hình |
| Cấu trúc mã nguồn (Nhóm 16) | Có | Giải thích trách nhiệm module và ánh xạ về thiết kế, không giải thích khái niệm chung (“Adapter là gì”) | Bảng module – lớp – yêu cầu |
| Giới thiệu từng màn hình (Nhóm 7: 28 trang) | Có, rút gọn | Trình bày theo kịch bản từ đầu đến cuối, tối đa 10–12 ảnh | — |
| (Mẫu không có) Kiểm thử | — | — | Ca kiểm thử, kiểm thử đơn vị, đánh giá WER, hiệu năng, tương thích, ma trận truy vết |
| Kết luận: kết quả – hạn chế – hướng phát triển | Có | Hạn chế có số liệu; hướng phát triển chia 3 mức | Bảng đã làm / chưa làm đối chiếu phạm vi |
| Tổng kết chương (Nhóm 16) | Có | 3–5 câu cuối mỗi chương, dẫn sang chương sau | — |
| Tài liệu tham khảo chủ yếu blog | Có, đổi nguồn | Ưu tiên tài liệu chính thức, bài báo, giáo trình; trích dẫn kiểu IEEE thống nhất | — |

### III.2. Giải thích những thay đổi quan trọng

1. **3 chương thành 5 chương.** Khối “Phân tích thiết kế” của mẫu dài 19–24 trang và trộn phân tích với thiết kế. Tách Phân tích (Chương 3) và Thiết kế (Chương 4) giúp biểu đồ tuần tự, biểu đồ lớp nằm đúng chỗ, dùng tên lớp thật. Nếu giảng viên yêu cầu giữ 3 chương, xem cách gộp ở Phần VI.
2. **Bỏ xác thực người dùng.** Cả ba mẫu dành nhiều trang cho đăng ký, đăng nhập. Ở đề tài này các chức năng đó không có lý do tồn tại; dành chỗ cho nghiệp vụ đặc thù về phụ đề.
3. **Thêm yêu cầu phi chức năng, kiến trúc, kiểm thử.** Đây là các nội dung cốt lõi của học phần mà cả ba mẫu thiếu.
4. **Công nghệ trình bày bằng so sánh và lý do chọn**, không bằng khái niệm và lịch sử. Mỗi công nghệ phải gắn với ít nhất một yêu cầu.
5. **AI là một thành phần phần mềm**, có hợp đồng đầu vào/đầu ra, giới hạn, cách người dùng hiệu chỉnh. Không viết thành chuyên đề nghiên cứu mô hình.
6. **Truy vết xuyên suốt** bằng mã FR, NFR, UC, BR, TC, để tránh lỗi mâu thuẫn giữa đặc tả và kết quả như ở mẫu Nhóm 16.

## Phần IV. Dàn ý báo cáo chi tiết

Báo cáo gồm phần đầu, Mở đầu, 5 chương, Kết luận, Tài liệu tham khảo và Phụ lục, tổng 70 trang. Số trang ghi ngay ở tiêu đề từng mục; cộng lại khớp với Phần V.

**Quy ước áp dụng cho mọi chương**

- Mã truy vết dùng thống nhất: US (câu chuyện người dùng), FR (yêu cầu chức năng), NFR (phi chức năng), UC (use case), BR (quy tắc nghiệp vụ), TC (ca kiểm thử).
- Hình và bảng đánh số theo chương (Hình 3.2, Bảng 4.1). Mỗi hình phải được nhắc trong văn bản trước khi xuất hiện, và chú thích phải đúng nội dung hình.
- Mỗi chương kết thúc bằng “Tổng kết chương” 3–5 câu: chương đã làm gì, dẫn sang chương sau.
- Đoạn mã minh họa ≤ 15–20 dòng, chỉ chọn đoạn thể hiện một quyết định thiết kế.
- Danh sách đầy đủ các sơ đồ cần vẽ nằm ở mục IV.10 cuối phần này.

### IV.1. Phần đầu báo cáo — 9 trang

- **Bìa** (1): theo mẫu của khoa, như ba báo cáo mẫu.
- **Nhận xét của giáo viên hướng dẫn** (1): trang để trống có dòng kẻ, như Nhóm 7.
- **Lời cảm ơn** (1).
- **Mục lục** (3): 3 cấp tiêu đề, tạo tự động bằng Word.
- **Danh mục từ viết tắt** (1): ASR, WER, CER, CPS, VAD, RTF, SRT, VTT, ASS, UI, UML, UC, FR, NFR, CSDL…
- **Danh mục hình** (1): khoảng 35 hình. **Danh mục bảng** (1): khoảng 35–40 bảng. Mục lục và các danh mục dùng giãn dòng đơn để vừa số trang.

### IV.2. Mở đầu — 2 trang

**Mục đích:** để giảng viên nắm toàn bộ đề tài trong 2 trang trước khi đọc chi tiết.

**Nội dung cần viết:**

1. Lý do chọn đề tài (0,5): nhu cầu phụ đề, công sức khi làm thủ công, mô hình nhận dạng mã nguồn mở đã đủ dùng làm bản nháp.
2. Mục tiêu (0,4): mục tiêu sản phẩm và mục tiêu học phần, viết dạng kiểm chứng được.
3. Đối tượng và phạm vi (0,4): người dùng mục tiêu; phạm vi 3 mức tóm tắt trong 3–4 câu.
4. Phương pháp thực hiện (0,4): khảo sát công cụ; phân tích, thiết kế hướng đối tượng bằng UML; phát triển lặp; kiểm thử và đo đạc.
5. Bố cục báo cáo (0,3): một câu cho mỗi chương.

**Lưu ý:** viết sau cùng, khi các chương đã xong; không chép lại Chương 1; không đưa số liệu thiếu nguồn.

### IV.3. Chương 1. Tổng quan đề tài và khảo sát bài toán — 6 trang

Chương này trả lời: làm gì, cho ai, vì sao, trong giới hạn nào. Mọi yêu cầu ở Chương 3 phải truy được về đây.

#### 1.1. Bối cảnh và đặt vấn đề — 1,5 trang

**Mục đích:** chứng minh bài toán có thật và phát biểu nó rõ ràng.

**Nội dung cần viết:**

- 1.1.1. Vai trò của phụ đề video (0,5): hỗ trợ người khiếm thính (WCAG 2.x có tiêu chí 1.2.2 yêu cầu phụ đề cho video ghi sẵn), xem video không bật tiếng, học ngoại ngữ.
- 1.1.2. Quy trình làm phụ đề thủ công và điểm tốn công (0,6): nghe và gõ lời → chia câu → căn thời gian từng dòng → xem lại → xuất tệp. Nhóm nên tự đo thời gian làm thủ công một video 5 phút; con số này là mốc so sánh ở mục 5.5.2.
- 1.1.3. Phát biểu bài toán (0,4): đầu vào, xử lý, đầu ra, ràng buộc.

**Kỹ thuật/nghiệp vụ:** giới thiệu ngắn khái niệm căn thời gian (spotting); định nghĩa chi tiết để ở 2.1.

**Minh họa:** Hình 1.1 lưu đồ quy trình thủ công, tô đậm hai bước tốn công nhất. Bảng 1.1 Đầu vào – Xử lý – Đầu ra.

#### 1.2. Khảo sát các giải pháp hiện có — 2 trang

**Mục đích:** tìm khoảng trống để biện minh cho phạm vi sản phẩm, không nhằm quảng cáo.

**Nội dung cần viết:**

- 1.2.1. Tiêu chí khảo sát (0,3): chạy offline hay trực tuyến; hỗ trợ tiếng Việt; có tạo phụ đề tự động; công cụ chỉnh thời gian; định dạng xuất; chi phí; quyền riêng tư dữ liệu; nền tảng.
- 1.2.2. Các công cụ được khảo sát (1,2): 3–4 công cụ thuộc 3 nhóm: trình biên tập phụ đề chuyên dụng (Subtitle Edit, Aegisub), dịch vụ trực tuyến (phụ đề tự động của YouTube Studio), trình dựng video có phụ đề tự động (CapCut). Mỗi công cụ một đoạn: mô tả, điểm mạnh, hạn chế theo tiêu chí.
- 1.2.3. Nhận xét và khoảng trống (0,5): những gì sản phẩm của nhóm tập trung giải quyết (xử lý offline, tiếng Việt, gộp tạo – biên tập – kiểm tra – xuất trong một luồng, cảnh báo lỗi phụ đề). Không khẳng định sản phẩm “tốt hơn” công cụ thương mại.

**Kỹ thuật/nghiệp vụ:** tính năng các công cụ thay đổi theo phiên bản. Phải tự dùng thử, ghi rõ phiên bản và ngày khảo sát, không chép từ trang quảng cáo.

**Minh họa:** Bảng 1.2 so sánh công cụ theo tiêu chí (có / không / một phần).

#### 1.3. Đối tượng sử dụng và nhu cầu — 1 trang

**Mục đích:** gắn yêu cầu với người dùng cụ thể, để Chương 3 có nguồn gốc rõ.

**Nội dung cần viết:**

- 1.3.1. Nhóm người dùng mục tiêu (0,5): 2 chân dung người dùng: người làm video bài giảng và người làm nội dung cá nhân (mục tiêu, trình độ máy tính, thiết bị, kỳ vọng).
- 1.3.2. Nhu cầu dưới dạng câu chuyện người dùng (0,5): 6–8 câu có mã US-01…US-08. Ví dụ: “Là giảng viên, tôi muốn tạo phụ đề mà không phải tải video lên Internet, để giữ kín nội dung chưa công bố.” “Là người làm nội dung, tôi muốn bấm vào một dòng phụ đề để video nhảy tới đúng chỗ, để sửa nhanh.”

**Minh họa:** Bảng 1.3 chân dung người dùng; Bảng 1.4 danh sách câu chuyện người dùng.

#### 1.4. Mục tiêu và phạm vi sản phẩm — 1 trang

**Mục đích:** cam kết phạm vi; các chương sau bám vào đây, Chương 5 đối chiếu lại.

**Nội dung cần viết:**

- 1.4.1. Mục tiêu (0,3): mục tiêu sản phẩm đo được (xem Phần II.1).
- 1.4.2. Phạm vi chức năng theo 3 mức (0,5): cốt lõi, mở rộng, tương lai; dùng bảng ở Phần II.3, kèm lý do xếp mức.
- 1.4.3. Ràng buộc và giả định (0,2): hệ điều hành, phần cứng, ngôn ngữ, độ dài video, không huấn luyện mô hình.

**Minh họa:** Bảng 1.5 phạm vi chức năng theo mức.

#### 1.5. Quy trình và kế hoạch thực hiện — 0,5 trang (gồm Tổng kết chương)

**Mục đích:** cho thấy nhóm làm theo quy trình, không viết báo cáo sau khi code xong.

**Nội dung cần viết:** mô hình phát triển lặp 3 vòng. Vòng 1: luồng tối thiểu nhập → nhận dạng → xuất SRT. Vòng 2: trình phát, biên tập, hoàn tác. Vòng 3: kiểm tra lỗi, tự lưu, tối ưu, kiểm thử. Phân công theo module; quản lý mã nguồn bằng Git.

**Minh họa:** Bảng 1.6 kế hoạch theo tuần và người phụ trách.

### IV.4. Chương 2. Cơ sở công nghệ và giải pháp tích hợp AI — 8 trang

Chương này chỉ trình bày kiến thức dùng trực tiếp trong sản phẩm. Mỗi mục kết thúc bằng một quyết định: dùng định dạng nào, quy tắc nào, mô hình nào, công nghệ nào.

#### 2.1. Kiến thức nền về phụ đề — 2 trang

**Mục đích:** định nghĩa đối tượng nghiệp vụ trung tâm (dòng phụ đề) và các quy tắc phần mềm phải kiểm tra.

**Nội dung cần viết:**

- 2.1.1. Khái niệm (0,4): phụ đề (subtitle) và phụ đề cho người khiếm thính (caption, SDH); dòng phụ đề (cue) gồm mốc bắt đầu, mốc kết thúc, nội dung; căn thời gian; tốc độ đọc tính bằng ký tự/giây (CPS).
- 2.1.2. Các định dạng SRT, WebVTT, ASS (1,0): cấu trúc tệp, cách viết mốc thời gian, mã hóa. SRT: số thứ tự, dòng mốc `00:01:02,500 --> 00:01:05,000`, dòng trống ngăn cách. WebVTT (đặc tả của W3C): dòng đầu `WEBVTT`, mốc dùng dấu chấm, có khối NOTE. ASS: các phần \[Script Info\], \[V4+ Styles\], \[Events\], dòng Dialogue, mốc đến phần trăm giây.
- 2.1.3. Quy tắc trình bày phụ đề (0,6): tối đa 42 ký tự/dòng; tối đa 2 dòng, ưu tiên 1 dòng; khi ngắt hai dòng thì dòng dưới dài hơn; mỗi dòng hiện từ 5/6 giây đến 7 giây; tốc độ đọc ≤ 17 ký tự/giây cho chương trình người lớn. Nguồn: hướng dẫn phụ đề tiếng Việt và yêu cầu chung của Netflix. Nêu rõ đây là tham số mặc định có thể cấu hình, không phải chuẩn bắt buộc.

**Kỹ thuật/nghiệp vụ:** dùng một câu ví dụ viết ở cả 3 định dạng. Giải thích quyết định thiết kế: trong phần mềm, mốc lưu bằng số nguyên mili-giây; chỉ khi xuất mới định dạng theo từng loại tệp, để tránh sai số làm tròn.

**Minh họa:** Hình 2.1 (đoạn trích tệp) một dòng phụ đề ở 3 định dạng; Bảng 2.1 so sánh định dạng (cách viết mốc, kiểu chữ, vị trí, trình phát hỗ trợ); Bảng 2.2 tham số quy tắc mặc định kèm nguồn.

#### 2.2. Xử lý âm thanh và video phục vụ nhận dạng — 1 trang

**Mục đích:** giải thích vì sao phải kiểm tra video và trích âm thanh trước khi gọi AI.

**Nội dung cần viết:**

- 2.2.1. Container, codec, luồng (0,4): một tệp video chứa luồng hình và luồng âm thanh; có tệp không có âm thanh hoặc có nhiều luồng âm thanh. Đuôi tệp không đủ để kết luận tệp hợp lệ.
- 2.2.2. FFmpeg và ffprobe (0,6): ffprobe đọc thời lượng, codec, số luồng (xuất JSON). FFmpeg trích âm thanh, ví dụ `ffmpeg -i input.mp4 -vn -ac 1 -ar 16000 -c:a pcm_s16le audio.wav`. Giải thích vì sao chọn 16 kHz, một kênh (định dạng đầu vào của Whisper) và vì sao lưu tệp âm thanh vào bộ đệm của dự án.

**Minh họa:** Bảng 2.3 các trường ffprobe dùng để kiểm tra và ý nghĩa; đoạn trích lệnh FFmpeg.

#### 2.3. Nhận dạng giọng nói tự động — 3 trang

**Mục đích:** hiểu đủ để tích hợp và đánh giá mô hình; không đi sâu vào kiến trúc mạng nơ-ron.

**Nội dung cần viết:**

- 2.3.1. Khái niệm ASR và chỉ số đánh giá (0,6): định nghĩa ASR; công thức WER và CER; với tiếng Việt, WER tính theo âm tiết tách bằng khoảng trắng. Ghi rõ cách chuẩn hóa văn bản (chữ thường, bỏ dấu câu) để Chương 5 dùng lại đúng cách tính.
- 2.3.2. Mô hình Whisper (1,0): mô hình encoder–decoder đa ngôn ngữ của OpenAI; mã nguồn và trọng số theo giấy phép MIT; nhiều kích thước từ tiny tới large-v3 và turbo. Đầu ra là các đoạn văn bản có mốc thời gian; mốc từng từ được suy ra từ cross-attention bằng DTW. Giới hạn do chính model card nêu: có thể sinh chữ không có trong âm thanh, lặp lại chữ, độ chính xác chênh lệch theo ngôn ngữ và giọng nói.
- 2.3.3. So sánh phương án triển khai (1,4): openai-whisper; faster-whisper (CTranslate2, int8 trên CPU, lọc VAD Silero, mốc từng từ); whisper.cpp (C/C++); PhoWhisper của VinAI (tinh chỉnh Whisper trên 844 giờ tiếng Việt nhiều giọng, 5 kích thước); WhisperX (căn chỉnh bằng wav2vec2, nhận diện người nói cần token Hugging Face); API của OpenAI (tệp tối đa 25 MB; tham số lấy mốc từng từ/đoạn chỉ hỗ trợ whisper-1, mô hình này đã bị đánh dấu ngừng hỗ trợ và chỉ dùng được đến 26/02/2027 cho tích hợp sẵn có).
- Kết luận của mục: faster-whisper làm bộ nhận dạng chính. PhoWhisper là phương án thử nghiệm so sánh cho tiếng Việt nếu đủ thời gian; việc chuyển nó sang định dạng CTranslate2 cần kiểm chứng. API chỉ ở mức thiết kế mở rộng.

**Kỹ thuật/nghiệp vụ:** không ghi độ chính xác của mô hình theo quảng cáo. Nếu trích bảng WER của tác giả (ví dụ bảng của PhoWhisper trên VIVOS, VLSP), ghi rõ đó là số liệu của tác giả trên dữ liệu của họ. Giấy phép PhoWhisper trên Hugging Face và trên GitHub đang ghi khác nhau, cần kiểm tra lại khi viết.

**Minh họa:** Bảng 2.4 so sánh phương án theo tiêu chí: chạy offline, tiếng Việt, mốc từng từ, yêu cầu phần cứng, giấy phép, chi phí, độ khó tích hợp. Hình 2.2 (không bắt buộc) sơ đồ khối âm thanh → mô hình → đoạn và từ có mốc.

#### 2.4. Công nghệ phát triển ứng dụng Desktop — 2 trang (gồm Tổng kết chương)

**Mục đích:** chọn công nghệ dựa trên yêu cầu và so sánh, không liệt kê ưu nhược chung chung.

**Nội dung cần viết:**

- 2.4.1. Tiêu chí lựa chọn (0,3): tích hợp được bộ nhận dạng; phát video và báo vị trí phát để đồng bộ; chạy trên Windows; giấy phép phù hợp; nhóm đã biết ngôn ngữ; đóng gói được thành bản cài.
- 2.4.2. So sánh phương án (1,0): A. Python + PySide6 + faster-whisper; B. C# WPF + LibVLCSharp + Whisper.net; C. Electron hoặc Tauri + tiến trình Python phụ. Ưu và nhược theo từng tiêu chí ở 2.4.1.
- 2.4.3. Công nghệ được chọn và vai trò trong sản phẩm (0,7): Python; PySide6 (giấy phép LGPL; QMediaPlayer, QVideoWidget phát video, backend FFmpeg là mặc định trên Windows theo tài liệu Qt 6); FFmpeg; faster-whisper; SQLite; pytest; PyInstaller; Git. Mỗi công nghệ gắn với ít nhất một FR hoặc NFR.

**Minh họa:** Bảng 2.5 so sánh 3 phương án; Bảng 2.6 công nghệ – phiên bản – vai trò – yêu cầu liên quan.

### IV.5. Chương 3. Phân tích yêu cầu và mô hình hóa nghiệp vụ — 13 trang

Chương này mô tả hệ thống *phải làm gì*, chưa bàn *làm thế nào*. Không đưa tên lớp, tên hàm vào đặc tả (lỗi của mẫu Nhóm 16); phần đó thuộc Chương 4.

#### 3.1. Xác định tác nhân — 0,5 trang

**Mục đích:** xác định đúng ai/cái gì tương tác với hệ thống từ bên ngoài.

**Nội dung cần viết:** Người dùng (người biên tập phụ đề) là tác nhân chính. Dịch vụ nhận dạng trực tuyến là tác nhân hệ thống, chỉ có khi làm chế độ API. Giải thích vì sao không có quản trị viên, vì sao FFmpeg và mô hình AI cục bộ là thành phần bên trong chứ không phải tác nhân.

**Minh họa:** Bảng 3.1 tác nhân – mô tả – use case liên quan.

#### 3.2. Yêu cầu chức năng — 2 trang

**Mục đích:** danh sách yêu cầu có mã, mức ưu tiên, nguồn gốc; là gốc để truy vết tới thiết kế và kiểm thử.

**Nội dung cần viết:** bảng yêu cầu dưới đây, thêm cột “Nguồn” trỏ về câu chuyện người dùng (US) ở 1.3.2, và một đoạn giải thích thang ưu tiên MoSCoW.

| Mã | Yêu cầu | Ưu tiên |
| --- | --- | --- |
| FR-01 | Tạo, mở, lưu, đóng dự án; danh sách dự án gần đây | Must |
| FR-02 | Nhập video, kiểm tra định dạng và luồng âm thanh, hiển thị thông tin video | Must |
| FR-03 | Liên kết lại video khi tệp bị di chuyển | Should |
| FR-04 | Trích xuất âm thanh, chạy nền có tiến trình | Must |
| FR-05 | Cấu hình và chạy nhận dạng: mô hình, ngôn ngữ hoặc tự phát hiện, lọc VAD | Must |
| FR-06 | Theo dõi tiến trình và hủy tác vụ nhận dạng | Must |
| FR-07 | Phân đoạn phụ đề tự động theo bộ quy tắc cấu hình được | Must |
| FR-08 | Xem trước video kèm phụ đề đồng bộ; bấm dòng phụ đề để tua tới đó | Must |
| FR-09 | Sửa nội dung; thêm, xóa, tách, gộp dòng phụ đề | Must |
| FR-10 | Chỉnh mốc bắt đầu/kết thúc; đặt mốc theo vị trí phát; dịch thời gian hàng loạt | Must |
| FR-11 | Hoàn tác và làm lại các thao tác biên tập | Must |
| FR-12 | Đánh dấu đoạn có độ tin cậy thấp để rà soát | Should |
| FR-13 | Kiểm tra lỗi phụ đề và điều hướng tới dòng lỗi | Must |
| FR-14 | Xuất SRT và WebVTT | Must |
| FR-15 | Xuất ASS với kiểu mặc định | Should |
| FR-16 | Tự lưu và khôi phục sau sự cố | Should |
| FR-17 | Nhập tệp SRT/VTT có sẵn để biên tập | Could |
| FR-18 | Tìm và thay thế trong phụ đề | Could |
| FR-19 | Nhận dạng qua dịch vụ trực tuyến | Could |
| FR-20 | Cài đặt ứng dụng: thư mục mô hình, quy tắc mặc định, phím tắt | Should |

**Minh họa:** Bảng 3.2 yêu cầu chức năng (như trên, thêm cột Nguồn).

#### 3.3. Yêu cầu phi chức năng — 1 trang

**Mục đích:** mỗi yêu cầu có tiêu chí đo được, để Chương 5 kiểm chứng. Giá trị trong ngoặc vuông là gợi ý; nhóm chốt sau khi đo thử trên máy thật.

| Mã | Nhóm | Tiêu chí |
| --- | --- | --- |
| NFR-01 | Hiệu năng giao diện | Giao diện không đóng băng trong khi trích âm thanh, nhận dạng; mọi tác vụ dài chạy nền |
| NFR-02 | Thời gian xử lý | Hệ số thời gian thực (RTF) với mô hình mặc định trên máy chuẩn ≤ \[x\] |
| NFR-03 | Đồng bộ hiển thị | Độ lệch giữa lúc phụ đề hiện và mốc đã lưu ≤ \[200\] ms trong trình xem trước |
| NFR-04 | Độ tin cậy dữ liệu | Ứng dụng tắt đột ngột mất tối đa \[1\] phút công việc; ghi dữ liệu theo giao dịch |
| NFR-05 | Tính đúng định dạng | Tệp SRT/VTT mở đúng trên VLC và trình duyệt; tiếng Việt đúng dấu (UTF-8) |
| NFR-06 | Riêng tư | Mặc định không gửi dữ liệu ra ngoài; chế độ trực tuyến phải cảnh báo và có sự đồng ý |
| NFR-07 | Dễ dùng | Từ lúc mở ứng dụng đến khi có bản nháp ≤ \[5\] thao tác; có phím tắt phát/dừng, đặt mốc |
| NFR-08 | Tương thích | Windows 10/11 64-bit; chạy được khi không có GPU |
| NFR-09 | Bảo trì | Tách lớp; module xử lý thuần (định dạng mốc, phân đoạn, kiểm tra, bộ ghi) có kiểm thử đơn vị |
| NFR-10 | Mở rộng | Thêm bộ nhận dạng hoặc định dạng xuất mới không phải sửa lớp giao diện |

**Minh họa:** Bảng 3.3 yêu cầu phi chức năng.

#### 3.4. Mô hình hóa ca sử dụng — 6 trang

**Mục đích:** mô tả hành vi hệ thống từ góc nhìn người dùng, dùng đúng ký hiệu UML.

**Nội dung cần viết:**

- 3.4.1. Biểu đồ use case tổng quát (1,0): vẽ và giải thích. Nêu quy ước: include dùng cho bước *luôn* xảy ra; extend dùng cho hành vi *có điều kiện*, kèm điểm mở rộng.
- 3.4.2. Phân rã use case (1,5): 3 biểu đồ cho Quản lý dự án, Tạo phụ đề tự động, Biên tập phụ đề.
- 3.4.3. Đặc tả use case (3,5): đặc tả đầy đủ cho 5 use case quan trọng: UC02 Nhập video, UC03 Tạo phụ đề tự động, UC06 Điều chỉnh thời gian (gồm đặt mốc theo vị trí phát, dịch thời gian hàng loạt), UC07 Kiểm tra lỗi, UC08 Xuất phụ đề. Các use case còn lại gộp trong một bảng mô tả tóm tắt.

**Danh sách use case đề xuất:**

| Mã | Use case | Quan hệ chính | FR |
| --- | --- | --- | --- |
| UC01 | Quản lý dự án | extend: Liên kết lại video (khi không tìm thấy tệp) | FR-01, FR-03 |
| UC02 | Nhập video | — | FR-02 |
| UC03 | Tạo phụ đề tự động | include: Trích âm thanh, Nhận dạng giọng nói, Phân đoạn phụ đề; extend: Hủy tác vụ | FR-04–FR-07, FR-12 |
| UC04 | Xem trước video kèm phụ đề | — | FR-08 |
| UC05 | Biên tập nội dung phụ đề | — | FR-09 |
| UC06 | Điều chỉnh thời gian | extend: Đặt mốc theo vị trí phát | FR-10 |
| UC07 | Kiểm tra lỗi phụ đề | — | FR-13 |
| UC08 | Xuất phụ đề | include: Kiểm tra lỗi phụ đề | FR-14, FR-15 |
| UC09 | Hoàn tác / làm lại | — | FR-11 |
| UC10 | Cấu hình ứng dụng và quy tắc | — | FR-20 |
| UC11 | Nhập phụ đề có sẵn (nếu làm) | — | FR-17 |

**Ví dụ khung đặc tả UC03 – Tạo phụ đề tự động** (các use case khác viết cùng mẫu):

| Trường | Nội dung |
| --- | --- |
| Tác nhân | Người dùng; Dịch vụ nhận dạng trực tuyến (chỉ khi bật chế độ API) |
| Mô tả | Sinh bản nháp phụ đề có mốc thời gian từ video của dự án |
| Tiền điều kiện | Dự án đang mở; video đã nhập và có luồng âm thanh |
| Luồng chính | 1. Chọn “Tạo phụ đề”. 2. Hệ thống hiển thị cấu hình (mô hình, ngôn ngữ, VAD). 3. Người dùng xác nhận. 4. Hệ thống trích âm thanh. 5. Hệ thống nhận dạng, cập nhật tiến trình. 6. Hệ thống phân đoạn theo bộ quy tắc. 7. Hệ thống lưu kết quả và hiển thị danh sách phụ đề, đánh dấu đoạn cần rà soát |
| Luồng thay thế | 2a. Dự án đã có phụ đề: hỏi ghi đè hay tạo lần nhận dạng mới. 4a. Đã có tệp âm thanh trong bộ đệm: bỏ qua bước 4 |
| Luồng ngoại lệ | Chưa có mô hình: đề nghị tải hoặc chọn thư mục mô hình. Người dùng hủy: dừng, giữ nguyên phụ đề cũ, trạng thái “Đã hủy”. Lỗi FFmpeg hoặc thiếu bộ nhớ: báo lỗi dễ hiểu, ghi nhật ký |
| Hậu điều kiện | Thành công: có một lần nhận dạng mới, dữ liệu gốc của AI và danh sách phụ đề được lưu. Thất bại/hủy: dữ liệu cũ không đổi |
| Quy tắc liên quan | BR-01…BR-05, BR-09 |
| Yêu cầu đặc biệt | NFR-01, NFR-02, NFR-06 |

**Minh họa:** Hình 3.1 use case tổng quát; Hình 3.2–3.4 use case phân rã; Bảng 3.4–3.8 đặc tả 5 use case; Bảng 3.9 mô tả tóm tắt các use case còn lại.

#### 3.5. Mô hình hóa quy trình và quy tắc nghiệp vụ — 2,5 trang

**Mục đích:** thể hiện luồng công việc xuyên qua nhiều use case và các quy tắc phần mềm phải bảo đảm.

**Nội dung cần viết:**

- 3.5.1. Quy trình tổng thể từ video đến tệp phụ đề (0,8): biểu đồ hoạt động có làn (Người dùng | Ứng dụng | Thành phần AI), nhấn mạnh vòng lặp duyệt → sửa → kiểm tra.
- 3.5.2. Quy trình tạo phụ đề tự động có tiến trình, hủy và lỗi (0,8): biểu đồ hoạt động với các nhánh mô hình có sẵn hay chưa, video có âm thanh hay không, người dùng hủy, xảy ra lỗi.
- 3.5.3. Quy tắc nghiệp vụ (0,9): bảng dưới đây, kèm mức độ lỗi. Lỗi *nghiêm trọng* chặn xuất; *cảnh báo* vẫn cho xuất.

| Mã | Quy tắc | Mức khi vi phạm |
| --- | --- | --- |
| BR-01 | Mốc bắt đầu nhỏ hơn mốc kết thúc; cả hai nằm trong thời lượng video | Nghiêm trọng |
| BR-02 | Hai dòng liền nhau không chồng lấn; khoảng cách tối thiểu là tham số cấu hình | Nghiêm trọng (chồng lấn) / Cảnh báo (quá sát) |
| BR-03 | Thời lượng mỗi dòng từ 5/6 giây đến 7 giây (mặc định) | Cảnh báo |
| BR-04 | Tối đa 2 dòng chữ, mỗi dòng ≤ 42 ký tự (mặc định) | Cảnh báo |
| BR-05 | Tốc độ đọc ≤ 17 ký tự/giây (mặc định) | Cảnh báo |
| BR-06 | Danh sách phụ đề luôn sắp xếp theo mốc bắt đầu | Tự động bảo đảm |
| BR-07 | Tách dòng: hai phần sau khi tách đều không rỗng và có thời lượng dương | Từ chối thao tác |
| BR-08 | Gộp dòng: chỉ gộp hai dòng liền kề; dòng mới lấy mốc đầu của dòng trước và mốc cuối của dòng sau | Từ chối thao tác |
| BR-09 | Kết quả gốc của AI không bị ghi đè khi người dùng sửa | Tự động bảo đảm |
| BR-10 | Tệp xuất mã hóa UTF-8; văn bản chuẩn hóa Unicode NFC | Tự động bảo đảm |

**Minh họa:** Hình 3.5, Hình 3.6 biểu đồ hoạt động; Bảng 3.10 quy tắc nghiệp vụ.

#### 3.6. Mô hình khái niệm (biểu đồ lớp phân tích) — 1 trang (gồm Tổng kết chương)

**Mục đích:** xác định các khái niệm nghiệp vụ và quan hệ giữa chúng trước khi thiết kế lớp chi tiết.

**Nội dung cần viết:** các lớp khái niệm Dự án, Tệp video, Lần nhận dạng, Đoạn nhận dạng, Từ, Dòng phụ đề, Bộ quy tắc, Lỗi phụ đề; bội số quan hệ; giải thích vì sao tách “Đoạn nhận dạng” (kết quả gốc của AI) khỏi “Dòng phụ đề” (kết quả đã sửa).

**Minh họa:** Hình 3.7 biểu đồ lớp phân tích (chỉ thuộc tính chính, chưa có phương thức).

### IV.6. Chương 4. Thiết kế hệ thống — 14 trang

Chương này trả lời *làm thế nào*. Tên lớp, tên bảng ở đây phải trùng với mã nguồn trình bày ở Chương 5.

#### 4.1. Kiến trúc tổng thể — 2,5 trang

**Mục đích:** cho thấy hệ thống được chia thành phần ra sao và vì sao chia như vậy.

**Nội dung cần viết:**

- 4.1.1. Lựa chọn kiểu kiến trúc (0,7): phân lớp 4 lớp (Giao diện, Dịch vụ ứng dụng, Miền, Hạ tầng) kết hợp Model/View của Qt; tác vụ dài chạy ở luồng nền. So sánh ngắn với client–server và giải thích vì sao không cần máy chủ.
- 4.1.2. Sơ đồ kiến trúc tổng thể (0,8): các lớp, thành phần chính và thành phần ngoài (chương trình FFmpeg, thư mục mô hình, hệ thống tệp, dịch vụ nhận dạng trực tuyến nếu có).
- 4.1.3. Sơ đồ thành phần (0,5): các giao diện IAsrEngine, IMediaProbe, ISubtitleWriter, IProjectRepository và thành phần hiện thực.
- 4.1.4. Sơ đồ triển khai (0,5): nút “Máy người dùng (Windows)” chứa gói ứng dụng, ffmpeg, thư mục mô hình, thư mục dự án; nút tùy chọn “Dịch vụ nhận dạng” kết nối qua HTTPS.

**Minh họa:** Hình 4.1 kiến trúc phân lớp; Hình 4.2 sơ đồ thành phần; Hình 4.3 sơ đồ triển khai.

#### 4.2. Thiết kế lớp — 2,5 trang

**Mục đích:** chi tiết hóa mô hình khái niệm (3.6) thành các lớp cài đặt được.

**Nội dung cần viết:**

- 4.2.1. Lớp miền (1,0): Project, MediaFile, TranscriptionRun, Segment, Word, Cue, SegmentationRules, ValidationIssue; thuộc tính chính và phương thức nghiệp vụ (Cue.duration\_ms(), Cue.cps(), Cue.split\_at(), SegmentationRules.check()). Nêu quyết định: mốc thời gian là số nguyên mili-giây.
- 4.2.2. Lớp dịch vụ và hạ tầng (1,0): ProjectService, MediaService, TranscriptionService, SegmentationService, EditingService, ValidationService, ExportService. FasterWhisperEngine hiện thực IAsrEngine; SrtWriter, VttWriter, AssWriter hiện thực ISubtitleWriter (mẫu Strategy). Các lệnh biên tập EditTextCommand, ChangeTimingCommand, SplitCueCommand, MergeCuesCommand, ShiftAllCommand kế thừa QUndoCommand (mẫu Command). Signal/slot của Qt đóng vai trò mẫu Observer.
- 4.2.3. Bảng mô tả lớp (0,5): lớp – trách nhiệm – phương thức chính.

**Minh họa:** Hình 4.4 biểu đồ lớp miền; Hình 4.5 biểu đồ lớp dịch vụ và hạ tầng; Bảng 4.1 mô tả lớp.

#### 4.3. Thiết kế tương tác (biểu đồ tuần tự) — 3 trang

**Mục đích:** cho thấy các lớp phối hợp ra sao trong những luồng quan trọng. Mỗi biểu đồ phải khác nhau thật, không dùng chung một khuôn như mẫu Nhóm 17.

**Nội dung cần viết:**

- 4.3.1. Nhập video và kiểm tra (0,6): MainWindow → ProjectService → MediaService → FfprobeAdapter (gọi tiến trình ngoài) → trả thông tin video; khung alt cho trường hợp không có âm thanh hoặc không đọc được tệp.
- 4.3.2. Tạo phụ đề tự động (1,0): TranscribeDialog → TranscriptionService → TranscriptionWorker (luồng nền) → FfmpegAdapter trích âm thanh → IAsrEngine nhận dạng. Khung loop qua từng đoạn: phát tín hiệu tiến trình; khung opt: kiểm tra cờ hủy. Sau vòng lặp: SegmentationService → ProjectRepository lưu trong một giao dịch → tín hiệu hoàn tất; khung alt khi lỗi.
- 4.3.3. Đồng bộ phát video và phụ đề (0,6): QMediaPlayer.positionChanged → PlaybackController → tìm dòng đang hiển thị bằng tìm kiếm nhị phân → cập nhật lớp phủ phụ đề và dòng được chọn trong bảng. Chiều ngược lại: chọn dòng → player.setPosition().
- 4.3.4. Xuất phụ đề (0,5) và Tách dòng (0,3, nếu đủ chỗ): ExportDialog → ValidationService → khung alt: có lỗi nghiêm trọng thì chặn và chỉ tới dòng lỗi; nếu không thì chọn bộ ghi theo định dạng → ghi tệp UTF-8. Tách dòng: EditorPanel → EditingService → QUndoStack.push(SplitCueCommand) → mô hình bảng cập nhật.

**Minh họa:** Hình 4.6–4.10, dùng ký hiệu boundary–control–entity như mẫu, có khung alt/loop/opt.

#### 4.4. Thiết kế thành phần AI và thuật toán phụ đề — 3 trang

**Mục đích:** làm rõ AI dùng ở công đoạn nào, nhận gì, trả gì, và khi sai thì hệ thống xử lý ra sao. Đây là mục trả lời trực tiếp yêu cầu “không mô tả AI chung chung”.

**Nội dung cần viết:**

- 4.4.1. Hợp đồng đầu vào/đầu ra (0,7): bảng dưới đây và bước chuẩn hóa (giây → mili-giây số nguyên, Unicode NFC, bỏ khoảng trắng thừa).
- 4.4.2. Thuật toán phân đoạn phụ đề (1,2): đầu vào là danh sách từ có mốc và bộ quy tắc; gom từ theo kiểu tham lam; ưu tiên ngắt tại dấu kết câu > dấu phẩy > khoảng lặng > giới hạn độ dài; ngắt dòng sao cho dòng dưới dài hơn; cuối cùng chỉnh thời gian (kéo dài tới thời lượng tối thiểu nếu còn khoảng trống, giữ khoảng cách tối thiểu). Kèm mã giả và ví dụ chạy tay trên một câu khoảng 20 từ.
- 4.4.3. Xử lý giới hạn của mô hình (0,6): bảng tình huống – dấu hiệu – cách xử lý (bên dưới).
- 4.4.4. Xử lý nền, tiến trình, hủy và lỗi kết nối (0,5): máy trạng thái tác vụ Chờ → Trích âm thanh → Nạp mô hình → Nhận dạng → Phân đoạn → Hoàn tất, cùng hai trạng thái kết thúc Đã hủy và Lỗi. Tiến trình = mốc kết thúc của đoạn mới nhất / thời lượng âm thanh. Hủy theo kiểu hợp tác giữa các đoạn; dừng FFmpeg bằng cách kết thúc tiến trình. Nếu làm API: thời gian chờ, thử lại có giãn cách, chia âm thanh ≤ 25 MB, quay về chế độ offline, lưu khóa API trong kho khóa của hệ điều hành.

**Hợp đồng của thành phần nhận dạng (Bảng 4.2):**

| Chiều | Dữ liệu |
| --- | --- |
| Đầu vào | Đường dẫn WAV 16 kHz, một kênh; tham số: kích thước mô hình, ngôn ngữ hoặc tự phát hiện, beam\_size, vad\_filter, word\_timestamps=True, device=cpu, compute\_type=int8 |
| Đầu ra | Danh sách đoạn {start, end, text, avg\_logprob, no\_speech\_prob, compression\_ratio, words\[{start, end, word, probability}\]} và thông tin {language, language\_probability, duration} |
| Lưu trữ | Toàn bộ đầu ra gốc vào bảng segment, word; tham số chạy vào transcription\_run |
| Không được giả định | Mốc thời gian luôn đúng; văn bản không có chữ “bịa”; ngôn ngữ tự phát hiện luôn đúng |

**Mã giả gợi ý cho thuật toán phân đoạn (Listing 4.1):**

```text
phan_doan(tu_list, R):
    cues = [] ; buf = []
    for w in tu_list:
        if buf and nen_ngat(buf, w, R):
            cues.append(tao_cue(buf)) ; buf = []
        buf.append(w)
    if buf: cues.append(tao_cue(buf))
    for c in cues: c.text = ngat_dong(c.text, R.max_chars, R.max_lines)
    chinh_thoi_gian(cues, R)     # thoi luong toi thieu, khoang cach toi thieu
    return cues

nen_ngat(buf, w, R):
    if do_dai(buf + [w]) > R.max_chars * R.max_lines: return True
    if w.start - buf[-1].end >= R.pause_ms:           return True
    if w.end - buf[0].start > R.max_duration_ms:      return True
    if ket_thuc_cau(buf[-1]) and thoi_luong(buf) >= R.min_duration_ms: return True
    return False
```

**Giới hạn của mô hình và cách xử lý (Bảng 4.4):**

| Tình huống | Dấu hiệu | Cách xử lý trong sản phẩm |
| --- | --- | --- |
| Sinh chữ ở đoạn im lặng hoặc nhạc | no\_speech\_prob cao, avg\_logprob thấp | Bật lọc VAD; loại hoặc đánh dấu đoạn vượt ngưỡng |
| Lặp chữ | compression\_ratio cao; nhiều đoạn liên tiếp trùng văn bản | Đánh dấu cần rà soát |
| Từ không chắc chắn | probability của từ < ngưỡng τ | Tô màu từ/dòng trong bảng (FR-12) |
| Phát hiện sai ngôn ngữ | language\_probability thấp | Cho người dùng cố định ngôn ngữ rồi chạy lại |
| Sai tên riêng, thuật ngữ | Người dùng phát hiện khi duyệt | Tìm và thay thế; mở rộng: gợi ý thuật ngữ qua initial\_prompt |
| Mốc từng từ lệch | Phụ đề hiện sớm hoặc trễ khi xem | Chỉnh mốc theo vị trí phát (UC06) |

Các ngưỡng (τ và ngưỡng no\_speech\_prob) xác định bằng thực nghiệm ở 5.4.4, không đặt cảm tính.

**Minh họa:** Bảng 4.2 hợp đồng vào/ra; Hình 4.11 lưu đồ thuật toán phân đoạn; Listing 4.1 mã giả; Bảng 4.3 ví dụ chạy tay; Bảng 4.4 giới hạn mô hình; Hình 4.12 biểu đồ trạng thái tác vụ nhận dạng.

#### 4.5. Thiết kế dữ liệu — 1,5 trang

**Mục đích:** cho thấy dữ liệu dự án được lưu an toàn, mở lại được, và khớp với công nghệ đã chọn.

**Nội dung cần viết:**

- 4.5.1. Tổ chức lưu trữ (0,4): mỗi dự án là một thư mục gồm project.db (SQLite), cache/audio.wav (tạo lại được), exports/. Video không sao chép, chỉ lưu đường dẫn, kích thước, thời điểm sửa để phát hiện tệp bị đổi. Danh sách dự án gần đây lưu trong cài đặt ứng dụng (QSettings). Lý do chọn SQLite thay vì JSON: ghi theo giao dịch nên tự lưu an toàn, có ràng buộc dữ liệu, dễ truy vấn khi kiểm tra.
- 4.5.2. Lược đồ quan hệ (0,5): ERD 6 bảng.
- 4.5.3. Đặc tả bảng (0,6): tên trường – kiểu – ràng buộc – ý nghĩa.

| Bảng | Trường chính | Ràng buộc đáng chú ý |
| --- | --- | --- |
| project | id, name, created\_at, updated\_at, rules\_json, schema\_version | Một bản ghi cho mỗi tệp dự án |
| media\_file | id, project\_id, path, file\_size, mtime, duration\_ms, width, height, fps, video\_codec, audio\_codec, has\_audio | Khóa ngoại tới project |
| transcription\_run | id, project\_id, engine, model\_name, language, params\_json, status, started\_at, finished\_at, elapsed\_ms | status thuộc {running, done, cancelled, failed} |
| segment | id, run\_id, idx, start\_ms, end\_ms, text, avg\_logprob, no\_speech\_prob | CHECK end\_ms > start\_ms; xóa theo run |
| word | id, segment\_id, idx, start\_ms, end\_ms, text, probability | Xóa theo segment |
| cue | id, project\_id, start\_ms, end\_ms, text, source, segment\_id, needs\_review, updated\_at | CHECK end\_ms > start\_ms; source thuộc {ai, manual, imported}; segment\_id có thể NULL |

**Minh họa:** Hình 4.13 ERD; Bảng 4.5 đặc tả bảng dữ liệu (có thể tách thành 6 bảng nhỏ).

#### 4.6. Thiết kế giao diện và trải nghiệm người dùng — 1,5 trang (gồm Tổng kết chương)

**Mục đích:** giao diện phục vụ vòng lặp xem → sửa → kiểm tra nhanh nhất.

**Nội dung cần viết:**

- 4.6.1. Bố cục màn hình chính (0,8): khung video có lớp phủ phụ đề và thanh điều khiển; bảng phụ đề (STT, Bắt đầu, Kết thúc, Thời lượng, CPS, Nội dung, biểu tượng lỗi); khung sửa dòng (ô nội dung có đếm ký tự từng dòng, ô mốc, nút Đặt đầu/Đặt cuối theo vị trí phát, Tách, Gộp); thanh trạng thái có tiến trình và nút Hủy. Quy ước màu: đỏ = lỗi nghiêm trọng, vàng = cảnh báo, biểu tượng riêng = cần rà soát.
- 4.6.2. Luồng màn hình và hộp thoại (0,7): Màn hình khởi động (tạo / mở / gần đây) → Màn hình biên tập → các hộp thoại Nhập video, Cấu hình nhận dạng, Báo cáo kiểm tra, Xuất, Cài đặt quy tắc.

**Minh họa:** Hình 4.14 wireframe màn hình chính (Figma); Hình 4.15 sơ đồ luồng màn hình; Bảng 4.6 phím tắt.

### IV.7. Chương 5. Cài đặt, kiểm thử và đánh giá — 13 trang

Chương này chứng minh sản phẩm có thật và đo được. Mỗi chức năng nêu ở đây phải có ca kiểm thử; mọi FR mức Must chưa làm phải ghi rõ ở 5.5.1.

#### 5.1. Môi trường và công cụ phát triển — 0,5 trang

**Mục đích:** để kết quả đo có thể lặp lại.

**Nội dung cần viết:** cấu hình máy phát triển và máy đo (CPU, RAM, có hay không GPU, hệ điều hành); phiên bản Python, PySide6, faster-whisper, FFmpeg và các mô hình đã dùng; tệp requirements.txt cố định phiên bản; cách dùng Git (nhánh, commit).

**Minh họa:** Bảng 5.1 môi trường phát triển và đo.

#### 5.2. Tổ chức mã nguồn — 1 trang

**Mục đích:** nối thiết kế ở Chương 4 với mã thật.

**Nội dung cần viết:** cây thư mục (app/ui, app/services, app/domain, app/infra/asr, app/infra/media, app/infra/storage, app/infra/subtitles, tests/); mỗi thư mục ứng với lớp kiến trúc nào; bảng module – lớp thiết kế – FR. Không giải thích khái niệm chung.

**Minh họa:** Hình 5.1 cây thư mục; Bảng 5.2 module – lớp – FR.

#### 5.3. Cài đặt các chức năng chính — 5 trang

**Mục đích:** với mỗi chức năng cốt lõi, cho thấy quyết định thiết kế được cài đặt thế nào, kèm một ảnh giao diện làm bằng chứng.

**Nội dung cần viết** (mỗi mục theo khuôn: chức năng làm gì → điểm kỹ thuật đáng chú ý → đoạn mã ngắn → ảnh giao diện):

- 5.3.1. Nhập video và trích âm thanh (0,8): đọc JSON của ffprobe; gọi FFmpeg bằng danh sách đối số thay vì ghép chuỗi lệnh, để an toàn với đường dẫn có dấu tiếng Việt và khoảng trắng; đọc tiến trình của FFmpeg.
- 5.3.2. Nhận dạng và tạo phụ đề (1,2): vòng lặp của worker có kiểm tra cờ hủy và phát tiến trình; gọi hàm phân đoạn; ảnh hộp thoại cấu hình và ảnh tiến trình.
- 5.3.3. Trình phát và đồng bộ (0,8): tìm dòng đang hiện bằng bisect trên danh sách mốc bắt đầu; cách vẽ phụ đề chồng lên video (QGraphicsVideoItem kèm lớp chữ, hoặc nhãn riêng dưới khung video) và lý do chọn.
- 5.3.4. Biên tập và hoàn tác (0,8): một lớp lệnh, ví dụ SplitCueCommand với redo() và undo(); ảnh khung sửa dòng.
- 5.3.5. Kiểm tra lỗi và xuất phụ đề (0,8): hàm định dạng mốc cho SRT, VTT, ASS; bộ kiểm tra theo các BR; ảnh báo cáo lỗi; trích một đoạn tệp SRT đã xuất.
- 5.3.6. Lưu trữ và tự lưu (0,6): ghi theo giao dịch; tự lưu theo chu kỳ hoặc khi có thay đổi; khôi phục khi mở lại.

**Minh họa:** Hình 5.2–5.8, tổng 6–8 ảnh giao diện, chụp cùng một video mẫu để liền mạch; Listing 5.1–5.6.

#### 5.4. Kiểm thử — 4,5 trang

**Mục đích:** chứng minh sản phẩm đáp ứng FR và NFR bằng bằng chứng, không bằng lời khẳng định. Đây là phần cả ba mẫu đều thiếu.

**Nội dung cần viết:**

- 5.4.1. Chiến lược và dữ liệu kiểm thử (0,5): 4 mức: đơn vị (pytest), tích hợp (chạy cả luồng trên clip ngắn), hệ thống (ca kiểm thử thủ công theo UC), đánh giá chất lượng AI và hiệu năng. Bộ dữ liệu: 6–10 clip dài 1–5 phút, đa dạng (giọng nam, nữ; giọng Bắc, Nam; có nhạc nền; có đoạn im lặng dài; hai người nói; tiếng Anh), kèm bản chép lời chuẩn do nhóm tự gõ. Video phải tự quay hoặc có giấy phép phù hợp.
- 5.4.2. Kiểm thử đơn vị (0,8): ví dụ: 3 723 004 ms định dạng thành `01:02:03,004` (SRT) và `01:02:03.004` (VTT); làm tròn phần trăm giây cho ASS; phân đoạn không tạo dòng quá 42 ký tự; tách dòng giữ đúng bất biến; bộ kiểm tra phát hiện chồng lấn; ghi rồi đọc lại tệp SRT cho kết quả như cũ. Báo cáo số test, số đạt, độ bao phủ (pytest-cov) nếu có.
- 5.4.3. Kiểm thử chức năng (1,4): bảng ca kiểm thử TC-01… gồm mã, FR/UC, mô tả, dữ liệu, các bước, kết quả mong đợi, kết quả thực tế, đạt/không đạt. Khoảng 12 ca trong thân báo cáo, phần còn lại ở Phụ lục B. Nên có các ca: tệp không phải video bị đổi đuôi; video không có âm thanh; hủy nhận dạng giữa chừng; tắt đột ngột ứng dụng rồi mở lại; đường dẫn có dấu và khoảng trắng; di chuyển tệp video; xuất SRT tiếng Việt và mở trên VLC; tách, gộp rồi hoàn tác; xuất khi còn lỗi nghiêm trọng.
- 5.4.4. Đánh giá chất lượng nhận dạng và phân đoạn (1,0): WER/CER theo từng clip và theo kích thước mô hình (ví dụ tiny, base, small; thêm PhoWhisper nếu làm); tỷ lệ dòng vi phạm quy tắc trước và sau phân đoạn; khối lượng sửa = khoảng cách chỉnh sửa giữa bản nháp AI và bản cuối; chọn ngưỡng τ. Ghi rõ: đo trên dữ liệu nhỏ của nhóm, không khái quát thành độ chính xác chung của mô hình.
- 5.4.5. Hiệu năng và tương thích (0,8): RTF và RAM đỉnh theo mô hình và độ dài clip; kiểm tra giao diện còn phản hồi khi đang nhận dạng; ma trận tương thích: SRT, VTT, ASS mở trên VLC; VTT qua thẻ `<track>` trong trình duyệt; nhập lại vào Subtitle Edit hoặc Aegisub.

**Minh họa:** Bảng 5.3 dữ liệu kiểm thử; Bảng 5.4 kiểm thử đơn vị; Bảng 5.5 ca kiểm thử; Bảng 5.6 WER/CER; Hình 5.9 biểu đồ cột RTF theo mô hình; Bảng 5.7 ma trận tương thích.

#### 5.5. Đánh giá kết quả — 2 trang (gồm Tổng kết chương)

**Mục đích:** đối chiếu trung thực kết quả với cam kết ở 1.4.

**Nội dung cần viết:**

- 5.5.1. Đối chiếu với mục tiêu và phạm vi (0,8): bảng FR – trạng thái (hoàn thành / một phần / chưa làm) – minh chứng (TC, hình); ma trận truy vết FR – UC – TC rút gọn.
- 5.5.2. Kịch bản sử dụng điển hình (0,6): một video 5 phút đi từ đầu đến cuối; ghi thời gian máy xử lý và thời gian người sửa, so với thời gian làm thủ công đo ở 1.1.2.
- 5.5.3. Ưu điểm và hạn chế của sản phẩm (0,6): gắn với số liệu ở 5.4.

**Minh họa:** Bảng 5.8 đối chiếu phạm vi; Bảng 5.9 ma trận truy vết; Bảng 5.10 so sánh thời gian làm phụ đề.

### IV.8. Kết luận và hướng phát triển — 2 trang

**Mục đích:** tổng kết trung thực; không viết lại Chương 5, không hứa vượt phạm vi.

**Nội dung cần viết:**

1. Kết quả đạt được (0,7): sản phẩm (dẫn Bảng 5.8), kiến thức và kỹ năng thu được.
2. Hạn chế (0,6): có số liệu, ví dụ WER còn cao với clip có nhạc nền; chưa có dạng sóng âm thanh; mới thử trên Windows.
3. Hướng phát triển (0,7) chia 3 mức: ngắn hạn – hoàn thiện phần đã thiết kế mà chưa làm (API, ASS có kiểu, dạng sóng); trung hạn – dịch phụ đề, nhận diện người nói; dài hạn – phụ đề thời gian thực, tinh chỉnh mô hình theo lĩnh vực.

### IV.9. Tài liệu tham khảo và Phụ lục — 3 trang

- **Tài liệu tham khảo** (1): 12–18 mục, kiểu IEEE, sắp theo thứ tự trích dẫn. Nhóm nguồn: bài báo Whisper (Radford và cộng sự, arXiv 2212.04356); bài báo PhoWhisper (ICLR 2024 Tiny Papers, arXiv 2406.02555); tài liệu chính thức của faster-whisper, FFmpeg, Qt for Python, SQLite; đặc tả WebVTT của W3C; hướng dẫn phụ đề của Netflix; giáo trình phân tích thiết kế hướng đối tượng (như Nhóm 16 đã dùng); sách UML hoặc kỹ nghệ phần mềm. Hạn chế blog.
- **Phụ lục** (2): A. Hướng dẫn cài đặt và chạy (0,7). B. Danh sách ca kiểm thử đầy đủ (0,8). C. Mẫu tệp đầu ra SRT, VTT, ASS (0,5). Nếu giảng viên không tính phụ lục vào 70 trang, phần này có thể dài hơn.

### IV.10. Danh mục sơ đồ cần vẽ

Tổng cộng 24 sơ đồ và khoảng 8 ảnh giao diện. Vẽ bằng một công cụ duy nhất (draw.io, StarUML hoặc PlantUML) để thống nhất ký hiệu; tên lớp, tên bảng phải khớp mã nguồn.

| Hình | Loại sơ đồ | Thành phần chính phải có | Thể hiện điều gì |
| --- | --- | --- | --- |
| 1.1 | Lưu đồ | Nghe và gõ lời → chia câu → căn thời gian → xem lại → xuất; tô đậm 2 bước tốn công nhất | Vì sao cần tự động hóa |
| 3.1 | Use case tổng quát | Tác nhân Người dùng và Dịch vụ nhận dạng trực tuyến (ghi “tùy chọn”); khung hệ thống; UC01–UC10; include/extend đúng bảng ở 3.4 | Phạm vi chức năng nhìn từ người dùng |
| 3.2 | Use case phân rã: Quản lý dự án | Tạo, Mở, Lưu, Đóng, Mở dự án gần đây; extend “Liên kết lại video” với điều kiện “không tìm thấy tệp” | Vòng đời dự án |
| 3.3 | Use case phân rã: Tạo phụ đề tự động | include Trích âm thanh, Nhận dạng giọng nói, Phân đoạn phụ đề; extend Hủy tác vụ; tác nhân phụ nối với Nhận dạng | Bước luôn xảy ra và bước có điều kiện |
| 3.4 | Use case phân rã: Biên tập phụ đề | Sửa nội dung, Thêm, Xóa, Tách, Gộp, Chỉnh mốc (extend Đặt mốc theo vị trí phát), Dịch thời gian hàng loạt, Hoàn tác/Làm lại | Các thao tác sửa lỗi của AI |
| 3.5 | Hoạt động, có làn | 3 làn Người dùng / Ứng dụng / Thành phần AI; điểm quyết định “còn lỗi?” tạo vòng lặp sửa | AI chỉ tạo bản nháp, người dùng quyết định |
| 3.6 | Hoạt động | Quyết định: có mô hình?, có âm thanh?, người dùng hủy?, có lỗi?; vòng lặp xử lý từng đoạn | Xử lý ngoại lệ của UC03 |
| 3.7 | Lớp phân tích | 8 lớp khái niệm, bội số quan hệ, chưa có phương thức | Từ vựng nghiệp vụ |
| 4.1 | Kiến trúc phân lớp | 4 lớp; FFmpeg, thư mục mô hình, hệ thống tệp, dịch vụ tùy chọn ở ngoài | Phân tách trách nhiệm |
| 4.2 | Thành phần (component) | 4 giao diện IAsrEngine, IMediaProbe, ISubtitleWriter, IProjectRepository và thành phần hiện thực | Điểm mở rộng của hệ thống |
| 4.3 | Triển khai (deployment) | Nút Máy người dùng (gói ứng dụng, ffmpeg, mô hình, dự án); nút Dịch vụ nhận dạng tùy chọn qua HTTPS | Chạy offline trên một máy |
| 4.4 | Lớp miền | 8 lớp, thuộc tính có kiểu, phương thức nghiệp vụ, bội số | Cấu trúc dữ liệu trong bộ nhớ |
| 4.5 | Lớp dịch vụ và hạ tầng | Các Service, giao diện, Strategy (bộ nhận dạng, bộ ghi), Command (lệnh biên tập) | Cách áp dụng mẫu thiết kế |
| 4.6–4.10 | Tuần tự (5 biểu đồ) | Nhập video; Tạo phụ đề (loop, opt hủy, alt lỗi); Đồng bộ phát; Xuất (alt lỗi nghiêm trọng); Tách dòng | Phối hợp giữa các lớp ở luồng quan trọng |
| 4.11 | Lưu đồ thuật toán | Vòng lặp qua từ; 4 điều kiện ngắt; ngắt dòng; chỉnh thời gian | Thuật toán phân đoạn |
| 4.12 | Trạng thái (state machine) | Chờ, Trích âm thanh, Nạp mô hình, Nhận dạng, Phân đoạn, Hoàn tất, Đã hủy, Lỗi; sự kiện chuyển trạng thái | Vòng đời tác vụ nhận dạng |
| 4.13 | ERD | 6 bảng, khóa chính, khóa ngoại, bội số | Lược đồ SQLite |
| 4.14 | Wireframe | Khung video, bảng phụ đề, khung sửa dòng, thanh trạng thái | Bố cục màn hình chính |
| 4.15 | Luồng màn hình | Khởi động → Biên tập → các hộp thoại | Điều hướng giữa các màn hình |
| 5.9 | Biểu đồ cột | RTF theo kích thước mô hình | Cơ sở chọn mô hình mặc định |

Ảnh giao diện (Hình 5.2–5.8): màn hình khởi động, thông tin video sau khi nhập, hộp thoại cấu hình nhận dạng, tiến trình nhận dạng, màn hình biên tập có phụ đề trên video, báo cáo kiểm tra lỗi, hộp thoại xuất.

## Phần V. Bảng phân bổ 70 trang

Phương án khuyến nghị: **70 trang là toàn bộ tệp**, từ bìa đến phụ lục. Nội dung chính (Mở đầu → Kết luận) chiếm 58 trang; riêng Chương 3–5 chiếm 40 trang, tức ≈ 69% nội dung chính. Lý do chọn cách hiểu này: báo cáo Nhóm 7 có tổng 72 trang còn Nhóm 16, 17 khoảng 52–53 trang, đều tính cả phần đầu.

### V.1. Phân bổ theo phần và chương (phương án A)

| Phần | Trang (vị trí trong tệp) | Số trang | Tỷ trọng / 70 | Giải thích |
| --- | --- | --- | --- | --- |
| Bìa | 1 | 1 | 1,4% | Theo mẫu của khoa |
| Nhận xét của GVHD | 2 | 1 | 1,4% | Như mẫu Nhóm 7 |
| Lời cảm ơn | 3 | 1 | 1,4% | — |
| Mục lục | 4–6 | 3 | 4,3% | 3 cấp tiêu đề, giãn dòng đơn |
| Danh mục từ viết tắt | 7 | 1 | 1,4% | ASR, WER, CPS, VAD, SRT, VTT… |
| Danh mục hình | 8 | 1 | 1,4% | ≈ 35 hình |
| Danh mục bảng | 9 | 1 | 1,4% | ≈ 35–40 bảng |
| Mở đầu | 10–11 | 2 | 2,9% | Tóm tắt toàn đề tài |
| Chương 1. Tổng quan và khảo sát | 12–17 | 6 | 8,6% | Giữ gọn: bài toán, khảo sát, phạm vi |
| Chương 2. Cơ sở công nghệ và giải pháp AI | 18–25 | 8 | 11,4% | Chỉ kiến thức được dùng; kết thúc bằng lựa chọn |
| Chương 3. Phân tích yêu cầu | 26–38 | 13 | 18,6% | Yêu cầu, use case, quy trình, quy tắc |
| Chương 4. Thiết kế hệ thống | 39–52 | 14 | 20,0% | Chương dài nhất: kiến trúc, lớp, tuần tự, AI, dữ liệu, giao diện |
| Chương 5. Cài đặt, kiểm thử, đánh giá | 53–65 | 13 | 18,6% | Bằng chứng sản phẩm và số liệu đo |
| Kết luận và hướng phát triển | 66–67 | 2 | 2,9% | — |
| Tài liệu tham khảo | 68 | 1 | 1,4% | 12–18 mục kiểu IEEE |
| Phụ lục | 69–70 | 2 | 2,9% | Hướng dẫn chạy, ca kiểm thử, mẫu tệp xuất |
| **Tổng** | **1–70** | **70** | **100%** | Tỷ trọng đã làm tròn |

Nếu đánh số trang như mẫu Nhóm 16 (phần đầu dùng số La Mã), Mở đầu bắt đầu từ trang 1 và Tài liệu tham khảo kết thúc ở trang 59.

### V.2. Phân bổ bên trong từng chương

| Chương | Phân bổ theo mục (trang) | Tỷ trọng / 58 trang nội dung |
| --- | --- | --- |
| Mở đầu | 5 mục: 0,5 · 0,4 · 0,4 · 0,4 · 0,3 | 3,4% |
| Chương 1 | 1.1: 1,5 · 1.2: 2,0 · 1.3: 1,0 · 1.4: 1,0 · 1.5: 0,5 | 10,3% |
| Chương 2 | 2.1: 2,0 · 2.2: 1,0 · 2.3: 3,0 · 2.4: 2,0 | 13,8% |
| Chương 3 | 3.1: 0,5 · 3.2: 2,0 · 3.3: 1,0 · 3.4: 6,0 · 3.5: 2,5 · 3.6: 1,0 | 22,4% |
| Chương 4 | 4.1: 2,5 · 4.2: 2,5 · 4.3: 3,0 · 4.4: 3,0 · 4.5: 1,5 · 4.6: 1,5 | 24,1% |
| Chương 5 | 5.1: 0,5 · 5.2: 1,0 · 5.3: 5,0 · 5.4: 4,5 · 5.5: 2,0 | 22,4% |
| Kết luận | 0,7 · 0,6 · 0,7 | 3,4% |

### V.3. Cách phân bổ và phương án thay thế

- **Ưu tiên:** Chương 3, 4, 5 nhận 40 trang vì đây là phần giảng viên dùng để đánh giá năng lực phát triển phần mềm. Chương 1, 2 gộp lại 14 trang (≈ 24%), tương đương tỷ lệ khối Cơ sở của mẫu (20–24%), nhưng nội dung gắn với sản phẩm thay vì lý thuyết chung.
- **Chống phình trang:** ảnh giao diện tối đa 8 ảnh, vì Chương 3 của Nhóm 7 dài 28 trang chủ yếu do ảnh. Bảng đặc tả dài đưa phần thừa vào Phụ lục.
- **Nếu thiếu chỗ:** rút 2.2 xuống 0,5 trang, bỏ biểu đồ tuần tự Tách dòng, chuyển bảng mô tả lớp 4.2.3 vào phụ lục.
- **Nếu thừa chỗ:** thêm ca kiểm thử và kết quả đo ở 5.4, không thêm lý thuyết.

**Phương án B – nếu giảng viên quy định 70 trang là nội dung chính** (tổng tệp khoảng 83–86 trang):

| Phần | Phương án A (trang) | Phương án B (trang) |
| --- | --- | --- |
| Mở đầu | 2 | 2 |
| Chương 1 | 6 | 7 |
| Chương 2 | 8 | 10 |
| Chương 3 | 13 | 16 |
| Chương 4 | 14 | 17 |
| Chương 5 | 13 | 16 |
| Kết luận | 2 | 2 |
| **Nội dung chính** | **58** | **70** |
| Phần đầu + Tài liệu tham khảo + Phụ lục | 12 | 13–16 |

Ở phương án B, phần tăng thêm nên dành cho đặc tả use case (thêm 2–3 đặc tả đầy đủ), biểu đồ tuần tự, ca kiểm thử và kết quả đo.

## Phần VI. Đánh giá và phản biện

Dàn ý đáp ứng yêu cầu học phần ở mức khung. Rủi ro lớn nhất không nằm ở dàn ý mà ở chỗ sản phẩm thực tế có khớp với phạm vi đã cam kết hay không.

### VI.1. Phản biện theo góc nhìn giảng viên

| Câu hỏi phản biện | Đánh giá | Điều chỉnh đã đưa vào bản cuối |
| --- | --- | --- |
| Có phù hợp học phần Phát triển phần mềm ứng dụng không? | Có: 40/58 trang cho phân tích, thiết kế, cài đặt, kiểm thử; có đủ UML, yêu cầu phi chức năng, kiến trúc | Tách Phân tích và Thiết kế; thêm mục Kiểm thử |
| Có phần nào quá thiên về lý thuyết AI? | Rủi ro ở 2.3 | Giới hạn 2.3 ở 3 trang, bỏ kiến trúc mạng nơ-ron; AI trình bày như thành phần có hợp đồng vào/ra ở 4.4; không có chương AI riêng |
| Có trùng lặp giữa phân tích, thiết kế, triển khai? | Dễ trùng giữa đặc tả use case (3.4.3), tuần tự (4.3), cài đặt (5.3) | Phân vai: 3.4.3 nói người dùng thấy gì; 4.3 nói lớp nào gọi lớp nào; 5.3 chỉ nói quyết định cài đặt và bằng chứng |
| Có nội dung không chứng minh được bằng sản phẩm? | Giá trị \[x\] trong NFR; chế độ API; PhoWhisper | Giá trị NFR chốt sau khi đo; API và PhoWhisper ghi rõ “thiết kế” hoặc “thử nghiệm nếu đủ thời gian”; 5.5.1 bắt buộc đối chiếu |
| Có chức năng vượt phạm vi đồ án? | Nhận diện người nói, dịch, phụ đề thời gian thực | Đã chuyển sang mức Tương lai; dạng sóng và API ở mức Mở rộng |
| Có thiếu sơ đồ quan trọng? | Mẫu thiếu kiến trúc, lớp, trạng thái, triển khai | Đã thêm; giảm tuần tự từ 8–14 biểu đồ (mẫu) xuống 5 biểu đồ có nội dung khác nhau |
| Có đủ nội dung cho 70 trang? | Có: 24 sơ đồ, khoảng 38 bảng, 8 ảnh, 5 đặc tả đầy đủ | Phương án co/giãn ở V.3 |
| Nếu bị hỏi về tính khả thi, có đủ cơ sở trả lời? | Có: mô hình có sẵn theo giấy phép MIT, chạy CPU với int8, đo RTF thật, phạm vi 3 mức, phát triển lặp | Thêm mốc so sánh thời gian làm thủ công (1.1.2) với thời gian dùng công cụ (5.5.2) |

### VI.2. Điểm mạnh của dàn ý

- Giữ khung và phong cách của ba mẫu nên quen với giảng viên, đồng thời sửa đúng những lỗi các mẫu mắc.
- Truy vết liền mạch: US → FR → UC → lớp, tuần tự → TC.
- AI được mô tả cụ thể: đầu vào, đầu ra, ngưỡng đo bằng thực nghiệm, giới hạn có nguồn từ model card.
- Phạm vi 3 mức, có chỗ ghi trung thực phần chưa làm.
- Có một phép so sánh định lượng dễ hiểu: thời gian làm phụ đề thủ công so với khi dùng công cụ.

### VI.3. Rủi ro và thiếu sót còn lại

| Rủi ro | Ảnh hưởng | Cách giảm |
| --- | --- | --- |
| Sản phẩm chưa xong một số FR mức Must | Chương 5 mâu thuẫn với Chương 1, 3 | Cập nhật bảng phạm vi trước khi nộp; ghi trạng thái thật ở 5.5.1 |
| Nhận dạng tiếng Việt kém với mô hình nhỏ | Bản nháp phải sửa nhiều | Thử small, medium và PhoWhisper; báo cáo đúng số đo; nhấn mạnh vai trò biên tập |
| Chạy chậm trên CPU | Demo kéo dài | Clip demo ngắn; chọn mô hình mặc định theo RTF đo được |
| Qt Multimedia không phát được một số codec | Không xem trước được | Kiểm tra ngay ở vòng 1; dự phòng libVLC (python-vlc) hoặc chuyển mã bản xem trước bằng FFmpeg |
| Gói cài nặng; cần Internet lần đầu để tải mô hình | Cài đặt khó | Bước tải mô hình có tiến trình; ghi rõ ở Phụ lục A |
| Bản quyền video thử nghiệm | Không được dùng ảnh, số liệu trong báo cáo | Tự quay hoặc dùng nguồn có giấy phép phù hợp |
| Phình trang vì ảnh và bảng đặc tả | Vượt 70 trang | Áp dụng giới hạn ở V.3 |
| Thông tin công nghệ thay đổi (giấy phép PhoWhisper, whisper-1 ngừng hỗ trợ) | Ghi sai tại thời điểm nộp | Kiểm tra lại ngay trước khi nộp, ghi ngày truy cập |

### VI.4. Nội dung cần xác nhận trước khi viết

1. 70 trang tính cả phần đầu và phụ lục hay chỉ nội dung chính? Phụ lục có giới hạn không?
2. Quy định trình bày của khoa: khổ giấy, phông, cỡ chữ, giãn dòng, lề, đánh số trang, chuẩn trích dẫn. Mẫu Nhóm 17 dùng Times New Roman 13, lề trái 3 cm, phải 2 cm, trên 2 cm, dưới 2,5 cm, nhưng để khổ Letter.
3. Giảng viên có bắt buộc giữ 3 chương như mẫu không? Nếu có, gộp như sau mà vẫn giữ các mục con: Chương 1 = Chương 1 + 2; Chương 2 = Chương 3 + 4; Chương 3 = Chương 5.
4. Nhóm đã chọn ngôn ngữ và framework nào (Python/PySide6 hay C#/WPF)?
5. Sản phẩm đã làm tới đâu? Chức năng nào chắc chắn có khi nộp?
6. Ngôn ngữ video mục tiêu, hệ điều hành mục tiêu, cấu hình máy của nhóm (có GPU không)?
7. Số thành viên và thời gian còn lại; có cần mục phân công công việc không?
8. Giảng viên có yêu cầu loại sơ đồ hoặc công cụ vẽ bắt buộc không?

### VI.5. Khuyến nghị để báo cáo đạt chất lượng

1. Viết theo thứ tự: Chương 3 → Chương 4 (song song với lập trình) → Chương 5 → Chương 2 → Chương 1 → Mở đầu, Kết luận.
2. Chốt bảng phạm vi (1.4.2) và bảng FR (3.2) trước tiên; mọi thay đổi sau đó cập nhật cả hai.
3. Mọi số liệu AI tự đo, ghi cấu hình máy, phiên bản mô hình, ngày đo.
4. Vẽ UML bằng một công cụ; tên lớp khớp mã nguồn; kiểm tra chéo hình – chú thích – văn bản để tránh lỗi như Hình 2.10 của Nhóm 16.
5. Ảnh giao diện chụp trên cùng một video mẫu, có chú thích.
6. Trích dẫn kiểu IEEE, ghi ngày truy cập; ưu tiên nguồn chính thức.
7. Văn phong: không dùng “đột phá”, “hoàn hảo”, “chính xác tuyệt đối”; mỗi đoạn một ý; câu ngắn.
8. Trước khi nộp: rà theo ma trận truy vết, bảo đảm mọi FR có TC và mọi hình đều được nhắc trong văn bản.

## Nguồn đã kiểm chứng (truy cập 19/12/2026)

- [OpenAI Whisper – kho mã nguồn, giấy phép MIT](https://github.com/openai/whisper) và [model card – giới hạn của mô hình](https://github.com/openai/whisper/blob/main/model-card.md)
- [faster-whisper (SYSTRAN) – CTranslate2, int8, VAD, mốc từng từ](https://github.com/SYSTRAN/faster-whisper)
- [PhoWhisper – kho GitHub của VinAI](https://github.com/VinAIResearch/PhoWhisper), [trang mô hình trên Hugging Face](https://huggingface.co/vinai/PhoWhisper-large), [bài báo arXiv 2406.02555](https://arxiv.org/abs/2406.02555)
- [WhisperX – căn chỉnh wav2vec2, nhận diện người nói](https://github.com/m-bain/whisperX)
- [OpenAI – hướng dẫn Speech to text (giới hạn 25 MB, whisper-1)](https://developers.openai.com/api/docs/guides/speech-to-text)
- [Qt Multimedia – QMediaPlayer, QVideoWidget, backend FFmpeg](https://doc.qt.io/qt-6/qtmultimedia-index.html)
- [W3C – WebVTT: The Web Video Text Tracks Format](https://www.w3.org/TR/webvtt1/)
- [Netflix – Vietnamese Timed Text Style Guide](https://partnerhelp.netflixstudios.com/hc/en-us/articles/220447048-Vietnamese-Timed-Text-Style-Guide) và [Timed Text Style Guide: General Requirements](https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617-Timed-Text-Style-Guide-General-Requirements)
- Ba báo cáo mẫu do người dùng cung cấp: Nhóm 7 (Quizlet), Nhóm 16 (FITFO), Nhóm 17 (Mạng xã hội).
