# SubStudio

**Ứng dụng desktop tạo và biên tập phụ đề video tự động bằng AI. Chạy hoàn toàn trên máy, không cần tài khoản hay máy chủ.**

Đồ án học phần *Phát triển phần mềm ứng dụng*, Học viện Kỹ thuật Mật mã, Khoa Công nghệ thông tin.
Đề tài: *Xây dựng ứng dụng desktop tạo và biên tập phụ đề video tự động tích hợp AI.*
Nhóm 23, lớp C802. Giảng viên hướng dẫn: TS. Lê Anh Tiến.

![Màn hình biên tập của SubStudio](docs/screenshots/v1.1/v11_bien_tap_sang.png)

## Bài toán

Làm phụ đề bằng tay rất tốn thời gian: phải nghe từng câu, gõ lại và canh mốc thời gian cho từng dòng.
SubStudio dùng mô hình nhận dạng giọng nói Whisper để làm **bản nháp** phụ đề. Sau đó người dùng sửa bản nháp
trong một trình biên tập chuyên cho phụ đề và xuất ra tệp chuẩn.

AI không làm đúng hoàn toàn: với tiếng Việt, mô hình tốt nhất vẫn sai khoảng 6–8% số từ.
Vì vậy phần lớn công sức của dự án nằm ở **công cụ sửa**, gồm phát đồng bộ, hoàn tác, kiểm tra lỗi và tìm–thay thế.

## Chức năng chính

| Nhóm | Chức năng |
|---|---|
| Dự án | Tạo dự án từ video hoặc tệp âm thanh (mp4, mkv, mov, mp3, wav…), mở dự án gần đây, liên kết lại khi video bị di chuyển |
| Nhận dạng | faster-whisper chạy trên CPU, chọn ngôn ngữ (Việt, Anh, tự động) và mô hình (tiny → large-v3-turbo), từ điển riêng cho tên riêng và thuật ngữ; chạy nền, có tiến trình, hủy được |
| Phân đoạn | Tự chia lời thành dòng phụ đề theo quy tắc: số ký tự mỗi dòng, số dòng, thời lượng, tốc độ đọc (CPS); không tách đôi từ ghép tiếng Việt |
| Biên tập | Phát video với phụ đề đồng bộ theo khung hình; sửa chữ, chỉnh mốc, tách, gộp, thêm, xóa, dịch mốc; dải dạng sóng kéo được; tìm và thay thế; hoàn tác/làm lại không giới hạn |
| Kiểm tra | 11 loại lỗi (chồng thời gian, dòng trống, đọc quá nhanh…); lỗi nghiêm trọng chặn xuất, cảnh báo thì hỏi lại |
| Nhập / Xuất | Nhập SRT, VTT; xuất SRT, VTT, ASS (UTF-8); xuất video MP4 có phụ đề in sẵn |
| Giao diện | Chủ đề sáng/tối, phím tắt, hộp thoại Cài đặt, thông báo lỗi bằng tiếng Việt |

## Kết quả đo

Đo trên i5-11400H, 16 GB RAM, chỉ dùng CPU, mô hình dạng `int8`.

| Chỉ số | small | medium | large-v3-turbo |
|---|---|---|---|
| WER tiếng Việt (4 clip, gộp) | 19,4% | 11,6% | **6,2%** |
| RTF trung vị (thời gian xử lý / độ dài clip) | 0,27 | 0,65 | 0,43 |

- Tiếng Anh với mô hình `small`: WER 4,8%, RTF 0,12.
- Sửa tay toàn bộ clip tiếng Việt 41 giây từ bản nháp turbo mất 7 thao tác trong 100 giây, WER giảm từ 7,7% xuống 1,5%.
- Mặc định dùng `large-v3-turbo` cho tiếng Việt và `small` cho tiếng Anh hoặc chế độ tự động.

Chi tiết số đo nằm trong [docs/measurements/](docs/measurements/) và [docs/report/FACTS.md](docs/report/FACTS.md).

## Công nghệ

- **Ngôn ngữ:** Python 3.12
- **Giao diện:** PySide6 (Qt Widgets, QtMultimedia)
- **Nhận dạng giọng nói:** faster-whisper (CTranslate2), CPU, `int8`
- **Tách từ tiếng Việt:** underthesea
- **Xử lý media:** FFmpeg / ffprobe
- **Lưu trữ:** SQLite
- **Kiểm thử:** pytest, 614 ca kiểm thử
- **Đóng gói:** PyInstaller

## Kiến trúc

Mã được chia 4 lớp. Lớp trên chỉ được gọi xuống lớp dưới, không có chiều ngược lại:

```
app/
  ui/         Giao diện: cửa sổ chính, hộp thoại, widget, worker chạy nền (QThread)
  services/   Dịch vụ: dự án, media, nhận dạng, phân đoạn, biên tập, kiểm tra, xuất/nhập
  domain/     Miền: dataclass thuần Python, không phụ thuộc Qt, SQLite hay FFmpeg
  infra/      Hạ tầng: ffprobe/ffmpeg, faster-whisper, SQLite, bộ ghi SRT/VTT/ASS
tests/        Kiểm thử pytest
scripts/      Công cụ dòng lệnh: chạy pipeline, đo WER/RTF, đóng gói
docs/         Hướng dẫn, ca kiểm thử, nhật ký phát triển, báo cáo
```

Mỗi dự án người dùng là một thư mục riêng, gồm `project.db` (SQLite), `cache/audio.wav` và `exports/`.
Kết quả gốc của AI không bao giờ bị ghi đè: người dùng chỉ sửa các dòng phụ đề.

## Chạy từ mã nguồn

Cần Windows 10/11, Python 3.11 hoặc 3.12, và FFmpeg có trong `PATH`.

```powershell
git clone https://github.com/Phvster/SubStudio.git
cd SubStudio
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m app
```

Lần đầu tạo phụ đề, ứng dụng tải mô hình vào thư mục `models/`: `small` khoảng 0,5 GB, `large-v3-turbo` khoảng 1,6 GB.
Đây là lần duy nhất ứng dụng dùng Internet. Từ lần sau ứng dụng chạy hoàn toàn không cần mạng.

Chạy kiểm thử:

```powershell
.venv\Scripts\python -m pytest              # 614 ca mặc định
.venv\Scripts\python -m pytest -m slow      # ca chạy mô hình thật
```

Đóng gói thành `.exe`, có kèm ffmpeg:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build.ps1
```

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [Báo cáo đồ án (PDF)](docs/report/BaoCao_SubStudio_v1.1.pdf) | Báo cáo đầy đủ: phân tích, thiết kế, cài đặt, thực nghiệm |
| [Hướng dẫn cài đặt](docs/HUONG_DAN_CAI_DAT.md) | Yêu cầu máy, cài bản `.exe`, tải mô hình |
| [Hướng dẫn sử dụng](docs/HUONG_DAN_SU_DUNG.md) | Các thao tác trong ứng dụng, phím tắt |
| [Yêu cầu phần mềm](docs/report/REQUIREMENTS.md) | Yêu cầu chức năng (FR), phi chức năng (NFR), quy tắc nghiệp vụ |
| [Ca kiểm thử](docs/TEST_CASES.md) | Các ca kiểm thử thủ công và kết quả |
| [Chức năng và mã nguồn](docs/CHUC_NANG_VA_MA_NGUON.docx) | Từng chức năng nằm ở đâu trong mã, giải thích dễ hiểu |
| [Nhật ký phát triển](docs/devlog.md) | Quyết định, lỗi gặp phải và số đo qua từng vòng |

## Phiên bản

- **v1.0**: tạo phụ đề, biên tập, kiểm tra, xuất SRT/VTT, đóng gói `.exe`.
- **v1.1** (bản hiện tại): thêm chủ đề sáng/tối, Cài đặt, tìm và thay thế, nhập SRT/VTT, xuất ASS,
  xuất video có phụ đề in sẵn, dải dạng sóng.

Giấy phép của các thư viện bên thứ ba được liệt kê trong [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
