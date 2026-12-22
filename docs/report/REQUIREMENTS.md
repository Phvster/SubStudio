# Yêu cầu chuẩn cho báo cáo (nguồn duy nhất cho mã FR/NFR/BR/UC)

## FR — Yêu cầu chức năng
| Mã | Yêu cầu | Ưu tiên |
|---|---|---|
| FR-01 | Tạo, mở, lưu, đóng dự án; danh sách gần đây | Must |
| FR-02 | Nhập video, kiểm tra định dạng và luồng âm thanh, hiển thị thông tin video | Must |
| FR-03 | Liên kết lại video khi tệp bị di chuyển | Should |
| FR-04 | Trích xuất âm thanh chạy nền, có tiến trình | Must |
| FR-05 | Cấu hình và chạy nhận dạng: mô hình, ngôn ngữ/tự phát hiện, VAD | Must |
| FR-06 | Theo dõi tiến trình và hủy tác vụ nhận dạng | Must |
| FR-07 | Phân đoạn phụ đề tự động theo bộ quy tắc | Must |
| FR-08 | Xem trước video kèm phụ đề đồng bộ; bấm dòng để tua | Must |
| FR-09 | Sửa nội dung; thêm, xóa, tách, gộp dòng | Must |
| FR-10 | Chỉnh mốc; đặt mốc theo vị trí phát; dịch thời gian hàng loạt | Must |
| FR-11 | Hoàn tác / làm lại | Must |
| FR-12 | Đánh dấu đoạn có độ tin cậy thấp để rà soát | Should |
| FR-13 | Kiểm tra lỗi phụ đề, điều hướng tới lỗi, sửa nhanh (Nới thời gian, Sửa chồng lấn) | Must |
| FR-14 | Xuất SRT và WebVTT | Must |
| FR-15 | Xuất ASS kiểu mặc định | Should |
| FR-16 | Lưu ngay mỗi thay đổi, khôi phục sau khi tắt đột ngột | Should |
| FR-17 | Nhập tệp SRT/VTT có sẵn | Could |
| FR-18 | Tìm và thay thế | Could |
| FR-19 | Nhận dạng qua dịch vụ trực tuyến | Could |
| FR-20 | Cài đặt: thư mục mô hình, mô hình mặc định theo ngôn ngữ | Should |
| FR-21 | Từ điển dự án (tên riêng, thuật ngữ) gợi ý cho mô hình | Should |
| FR-22 | Xuất video có phụ đề in sẵn (hardsub MP4), chạy nền, hủy được (v1.1) | Could |

## NFR — Yêu cầu phi chức năng
NFR-01 UI không đơ khi xử lý · NFR-02 RTF mô hình mặc định ≤ 1 trên máy chuẩn · NFR-03 lệch hiển thị phụ đề ≤ 200 ms ·
NFR-04 tắt đột ngột không mất thay đổi đã lưu, ghi theo giao dịch · NFR-05 SRT/VTT mở đúng trên VLC/trình duyệt, UTF-8 ·
NFR-06 mặc định không gửi dữ liệu ra ngoài (ngoại lệ: tải mô hình lần đầu) · NFR-07 ≤ 5 thao tác tới bản nháp, có phím tắt ·
NFR-08 Windows 10/11, chỉ CPU · NFR-09 tách lớp, logic thuần có unit test · NFR-10 thêm engine/định dạng không sửa UI

## BR — Quy tắc nghiệp vụ ↔ mã lỗi validation
| Mã | Quy tắc | Mã lỗi | Mức |
|---|---|---|---|
| BR-01 | start < end, nằm trong thời lượng video | START_GE_END, OUT_OF_RANGE | critical |
| BR-02 | Không chồng lấn; khoảng cách ≥ min_gap | OVERLAP / GAP_TOO_SMALL | critical / warning |
| BR-03 | Thời lượng 833–7000 ms | TOO_SHORT, TOO_LONG | warning |
| BR-04 | ≤ 2 dòng, ≤ 42 ký tự/dòng | TOO_MANY_LINES, LINE_TOO_LONG | warning |
| BR-05 | Tốc độ đọc ≤ 17 ký tự/giây | CPS_TOO_HIGH | warning |
| BR-06 | Cue luôn sắp theo start | (tự bảo đảm) | — |
| BR-07 | Tách: hai phần không rỗng, thời lượng dương | (từ chối thao tác) | — |
| BR-08 | Gộp: chỉ hai dòng liền kề | (từ chối thao tác) | — |
| BR-09 | Kết quả gốc AI không bị ghi đè | (Segment/Word frozen) | — |
| BR-10 | Xuất UTF-8, văn bản NFC | (tự bảo đảm) | — |
| BR-11 | Dòng không rỗng | EMPTY_TEXT | critical |
| BR-12 | Dòng AI không chắc phải được xem | NEEDS_REVIEW | warning |

## UC — Ca sử dụng (tác nhân: Người dùng; Dịch vụ nhận dạng trực tuyến chỉ là tùy chọn, chưa làm)
| Mã | Use case | Quan hệ | FR |
|---|---|---|---|
| UC01 | Quản lý dự án | extend: Liên kết lại video (khi không thấy tệp) | FR-01, 03, 16, 17 |
| UC02 | Nhập video | — | FR-02 |
| UC03 | Tạo phụ đề tự động | include: Trích âm thanh, Nhận dạng, Phân đoạn; extend: Hủy tác vụ | FR-04–07, 12 |
| UC04 | Xem trước video kèm phụ đề | — | FR-08 |
| UC05 | Biên tập nội dung (sửa, thêm, xóa, tách, gộp; tìm và thay thế) | — | FR-09, 18 |
| UC06 | Điều chỉnh thời gian | extend: Đặt mốc theo vị trí phát, Kéo mép khối trên dải dạng sóng (v1.1) | FR-10 |
| UC07 | Kiểm tra lỗi phụ đề | extend: Nới thời gian, Sửa chồng lấn | FR-13 |
| UC08 | Xuất phụ đề | include: Kiểm tra lỗi phụ đề; extend: Xuất video có phụ đề (v1.1) | FR-14, 15, 22 |
| UC09 | Hoàn tác / làm lại | — | FR-11 |
| UC10 | Cấu hình ứng dụng | — | FR-05, 20 |
| UC11 | Quản lý từ điển dự án | — | FR-21 |
