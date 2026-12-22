# Các câu đã sửa ở MoDau, C1, C2, KetLuan cho v1.1

Chỉ sửa câu nói về trạng thái chức năng, số liệu và giới hạn. Mỗi mục: vị trí, câu cũ, câu mới.

## C1 — 1.2.2, Bảng 1.2, dòng "Căn thời gian", cột SubStudio

**Cũ:** | Căn thời gian | Mạnh | Rất mạnh | Cơ bản | Trên dòng thời gian | Theo vị trí phát, ±100 ms |

**Mới:** | Căn thời gian | Mạnh | Rất mạnh | Cơ bản | Trên dòng thời gian | Theo vị trí phát, ±100 ms, kéo mép khối trên dải dạng sóng |

## C1 — 1.2.2, Bảng 1.2, dòng "Định dạng xuất", cột SubStudio

**Cũ:** | Định dạng xuất | Rất nhiều | ASS, SRT và khác | Tải xuống phụ đề | SRT, TXT | SRT, WebVTT |

**Mới:** | Định dạng xuất | Rất nhiều | ASS, SRT và khác | Tải xuống phụ đề | SRT, TXT | SRT, WebVTT, ASS; video MP4 có phụ đề in sẵn |

## C1 — 1.4.3, gạch đầu dòng cuối

**Cũ:** Phiên bản này chưa có màn hình để người dùng đổi các tham số đó.

**Mới:** Từ phiên bản v1.1, người dùng đổi được các tham số này cho từng dự án trong hộp Cài đặt.

## C1 — 1.5, đoạn đầu, câu cuối

**Cũ:** Kế hoạch thực tế được trình bày ở Bảng 1.6.

**Mới:** Sau ba vòng, phiên bản v1.1 làm đẹp giao diện và bổ sung các chức năng mở rộng. Kế hoạch thực tế được trình bày ở Bảng 1.6.

## C1 — 1.5, Bảng 1.6: thêm dòng v1.1, sửa thời gian dòng Báo cáo

**Cũ:** | Báo cáo | 22–26/12/2026 | Viết báo cáo, đối chiếu số liệu với mã nguồn | Báo cáo hoàn chỉnh |

**Mới:** | v1.1 | 22/12/2026 | Giao diện sáng/tối; Cài đặt; tìm và thay thế; nhập SRT/VTT; xuất ASS; xuất video có phụ đề in sẵn; dải dạng sóng; chạy lại ca kiểm thử | 614 test đạt, phiên bản v1.1 |
| Báo cáo | 22–29/12/2026 | Viết báo cáo, cập nhật theo v1.1, đối chiếu số liệu với mã nguồn | Báo cáo hoàn chỉnh |

## C2 — 2.1.2, đoạn "ASS", câu cuối

**Cũ:** Xuất ASS được xếp mức "Mở rộng" (FR-15) và chưa thực hiện trong phiên bản này.

**Mới:** Xuất ASS được xếp mức "Mở rộng" (FR-15). Từ phiên bản v1.1, sản phẩm xuất ASS với một kiểu mặc định chỉnh được trong Cài đặt, và dùng chính tệp ASS này để in phụ đề vào video (FR-22).

## C2 — 2.1.2, Bảng 2.1, dòng "Trong sản phẩm"

**Cũ:** | Trong sản phẩm | Xuất (FR-14) | Xuất (FR-14) | Chưa làm (FR-15) |

**Mới:** | Trong sản phẩm | Xuất (FR-14), nhập (FR-17, v1.1) | Xuất (FR-14), nhập (FR-17, v1.1) | Xuất kiểu mặc định (FR-15, v1.1); in vào video (FR-22, v1.1) |

## C2 — 2.1.3, đoạn trước Bảng 2.2, câu cuối

**Cũ:** Các tham số được lưu theo từng dự án trong cơ sở dữ liệu, nhưng phiên bản v1.0 chưa có màn hình để người dùng đổi (FR-20 mới làm một phần).

**Mới:** Các tham số được lưu theo từng dự án trong cơ sở dữ liệu. Từ phiên bản v1.1, người dùng đổi được các tham số này trong hộp Cài đặt và trả về giá trị ở Bảng 2.2 bằng nút "Về mặc định Netflix" (FR-20).

## C2 — 2.4.3, Bảng 2.6, dòng FFmpeg

**Cũ:** | FFmpeg, ffprobe | 9.1 | Kiểm tra video, trích âm thanh 16 kHz một kênh | FR-02, FR-04 |

**Mới:** | FFmpeg, ffprobe | 9.1 | Kiểm tra video, trích âm thanh 16 kHz một kênh; in phụ đề vào video bằng bộ lọc `ass` (libass) (v1.1) | FR-02, FR-04, FR-22 |

## C2 — 2.4.3, Bảng 2.6: thêm dòng numpy và Lucide

**Cũ:** | underthesea | 9.5.0 | Nhận biết từ ghép tiếng Việt khi ngắt dòng | FR-07 |

**Mới:** | underthesea | 9.5.0 | Nhận biết từ ghép tiếng Việt khi ngắt dòng | FR-07 |
| numpy | 2.5.5 | Đọc tệp âm thanh WAV đưa vào nhận dạng; tính đỉnh sóng cho dải dạng sóng (v1.1) | FR-05, FR-10 |
| Lucide | 1.95.0 | Bộ biểu tượng SVG của thanh công cụ, giấy phép ISC (v1.1) | Giao diện |

## C2 — Tổng kết chương 2, gạch đầu dòng 1

**Cũ:** - Xuất SRT và WebVTT; mốc thời gian lưu bằng số nguyên mili-giây.

**Mới:** - Xuất SRT và WebVTT, từ v1.1 thêm ASS; mốc thời gian lưu bằng số nguyên mili-giây.

## KetLuan — 1. Kết quả đạt được, đoạn "Về sản phẩm", câu 1 (phần cuối)

**Cũ:** biên tập có hoàn tác, kiểm tra lỗi trước khi xuất và xuất SRT, WebVTT.

**Mới:** biên tập có hoàn tác, kiểm tra lỗi trước khi xuất và xuất SRT, WebVTT, ASS hoặc video có phụ đề in sẵn.

## KetLuan — 1. Kết quả đạt được, đoạn "Về sản phẩm", câu 2–3

**Cũ:** Trong 21 yêu cầu chức năng, 15 yêu cầu hoàn thành, 2 yêu cầu hoàn thành một phần và 4 yêu cầu chưa làm (mục 5.5.1). Các yêu cầu mức bắt buộc (Must) đều đã có; riêng FR-05 còn thiếu tùy chọn tắt lọc khoảng lặng (VAD).

**Mới:** Ở phiên bản v1.1, trong 22 yêu cầu chức năng, 21 yêu cầu hoàn thành; chỉ còn nhận dạng qua dịch vụ trực tuyến (FR-19) chưa làm (mục 5.5.1). Các yêu cầu mức bắt buộc (Must) đều đã có đủ.

## KetLuan — 1. Kết quả đạt được, gạch đầu dòng 4

**Cũ:** - Mã ứng dụng khoảng 6 900 dòng, có 533 test tự động; 24 ca kiểm thử chức năng chạy trên bản .exe cho kết quả 23 ca đạt và 1 ca đạt có hạn chế.

**Mới:** - Mã ứng dụng khoảng 9 400 dòng, có 614 test tự động; 33 ca kiểm thử chức năng chạy trên bản .exe v1.1 cho kết quả 32 ca đạt và 1 ca đạt có hạn chế.

## KetLuan — 2. Hạn chế: gạch đầu dòng "Còn chức năng chưa làm hoặc làm một phần" (sửa) và "Lỗi nhỏ còn tồn tại" (xóa, lỗi đã sửa ở v1.1)

**Cũ:** - **Còn chức năng chưa làm hoặc làm một phần:** chưa xuất ASS, chưa nhập tệp SRT có sẵn, chưa có tìm và thay thế, chưa có nhận dạng trực tuyến; chưa có màn hình cài đặt riêng và chưa tắt được VAD. Chưa có hiển thị dạng sóng âm thanh để căn mốc.
- **Lỗi nhỏ còn tồn tại:** Ctrl+Z không có tác dụng khi con trỏ đang ở ô nhập mốc thời gian.

**Mới:** - **Còn chức năng chưa làm:** chưa có nhận dạng qua dịch vụ trực tuyến. Xuất ASS mới có một kiểu chung cho mọi dòng; dải dạng sóng chỉ kéo được từng mép của một khối.

## KetLuan — 3. Hướng phát triển ngắn hạn: ba gạch đầu dòng đầu (đã làm ở v1.1) thay bằng một gạch đầu dòng mới

**Cũ:** - Bộ ghi ASS (hàm định dạng mốc đã có), nhập tệp SRT có sẵn, tìm và thay thế.
- Màn hình cài đặt quy tắc phụ đề và tùy chọn VAD.
- Khung dạng sóng âm thanh để căn mốc chính xác hơn.

**Mới:** - Kiểu ASS riêng cho từng dòng; kéo cả khối và chọn nhiều khối trên dải dạng sóng.
