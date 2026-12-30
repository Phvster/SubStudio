# Đối chiếu mục "1.4 Giới thiệu công nghệ" của mẫu với SubStudio

**SubStudio** là ứng dụng desktop trên Windows, tự tạo phụ đề cho video bằng AI rồi cho người dùng biên tập lại. Ứng dụng chạy
hoàn toàn trên máy (offline), chỉ dùng CPU, không có tài khoản hay máy chủ.

Mục 1.4 trong mẫu liệt kê công nghệ của một dự án dùng web (Electron/React). Phần lớn không đúng với SubStudio.
Mẫu cũng yêu cầu *"Chỉ viết công nghệ đã dùng thật"*, nên không chép nguyên danh sách đó.

## 1. Từng mục trong mẫu và thực tế của SubStudio

| Mục trong mẫu | SubStudio thực tế |
|---|---|
| Electron / Tauri | **Không dùng.** Thay bằng **Python 3.12 + PySide6 (Qt Widgets)**. |
| React, TypeScript, TailwindCSS | **Không dùng.** Giao diện là widget Qt; màu sắc và kiểu chữ đặt bằng **QSS**, có giao diện sáng/tối. |
| Zustand + zundo (quản lý trạng thái, hoàn tác) | **Không dùng.** Dữ liệu nằm trong **SQLite**; hoàn tác/làm lại dùng **QUndoStack** của Qt (12 loại lệnh). |
| Canvas / WaveSurfer.js (sóng âm, timeline) | **Không dùng.** Dải dạng sóng là widget Qt tự vẽ; đỉnh sóng đọc từ tệp WAV bằng **numpy**. |
| FFmpeg, FFprobe | **Có, nhưng nội dung khác mẫu.** Dùng để lấy thông tin video, tách âm thanh 16 kHz một kênh, in phụ đề vào video (bộ lọc libass). **Không** tạo proxy, **không** dùng FFmpeg để tính đỉnh sóng. |
| whisper.cpp / faster-whisper chạy kiểu "sidecar" | Chỉ dùng **faster-whisper** (trên nền CTranslate2, int8, chỉ CPU). Chạy ngay trong tiến trình của ứng dụng, ở một luồng nền (QThread), **không** chạy kiểu sidecar. |
| Silero VAD | **Có.** Đi kèm faster-whisper (`vad_filter`); bật/tắt được trong Cài đặt. |
| LLM API (Gemini/OpenAI) hoặc Ollama/NLLB để dịch phụ đề | **Không dùng.** Sản phẩm không làm dịch phụ đề và không gửi dữ liệu ra ngoài. |
| Định dạng SRT, VTT, ASS | **Có.** Xuất cả ba định dạng; nhập SRT/VTT. ASS dùng cho kiểu chữ và cho xuất video có phụ đề in sẵn. |
| pyannote (tách người nói) | **Không dùng.** Bỏ mục này. |

## 2. Công nghệ mẫu không có nhưng SubStudio dùng thật

| Công nghệ | Dùng vào việc gì |
|---|---|
| underthesea | Tách từ tiếng Việt để không ngắt dòng phụ đề giữa một từ ghép (vd. "trung \| tâm"). |
| SQLite | Lưu dự án, mỗi dự án một tệp `project.db`, ghi theo giao dịch. |
| pytest | Kiểm thử tự động. |
| PyInstaller | Đóng gói thành thư mục chạy được (.exe), kèm FFmpeg. |
| Lucide (giấy phép ISC) | Bộ biểu tượng trên thanh công cụ. |

## 3. Đặt nội dung này ở đâu trong báo cáo

Trong báo cáo SubStudio, phần công nghệ đã nằm ở **Chương 2, mục 2.4.3 (Bảng 2.6: công nghệ, phiên bản, vai trò)**.
Mục 1.4 của Chương 1 dành cho "Mục tiêu và phạm vi sản phẩm". Vì vậy không thêm mục "1.4 Giới thiệu công nghệ" vào
Chương 1, để không lặp lại Bảng 2.6.

Nếu bắt buộc theo đúng mẫu, viết mỗi công nghệ ở bảng 1 (chỉ các dòng "Có" hoặc dòng thay thế) và bảng 2 thành một đoạn
ngắn gồm ba ý: *là gì — vì sao chọn — dùng vào việc gì*.
