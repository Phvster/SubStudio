# Hướng dẫn cài đặt và chạy SubStudio

SubStudio là ứng dụng Windows tạo phụ đề cho video bằng AI rồi cho sửa và xuất SRT/VTT.
Mọi dữ liệu nằm trên máy của bạn. Không cần tài khoản. Chỉ cần Internet đúng một lần, khi tải mô hình nhận dạng.

## 1. Yêu cầu

| Mục | Tối thiểu | Khuyến nghị |
|---|---|---|
| Hệ điều hành | Windows 10 64-bit | Windows 11 |
| CPU | 4 nhân, có AVX2 (Intel thế hệ 4 / AMD Ryzen trở lên) | 6 nhân trở lên |
| RAM | 8 GB (mô hình `small`) | 16 GB (mô hình `large-v3-turbo` cho tiếng Việt) |
| Ổ đĩa trống | 1,5 GB (ứng dụng + `small`) | 3 GB (thêm `large-v3-turbo`, 1,6 GB) |
| Card đồ họa | Không cần, SubStudio chỉ dùng CPU | — |

## 2. Cài đặt

1. Giải nén `SubStudio.zip` vào một thư mục bất kỳ, ví dụ `D:\SubStudio`.
   Đường dẫn có dấu tiếng Việt hoặc khoảng trắng vẫn chạy được.
   **Không** đặt vào `C:\Program Files`: thư mục đó cấm ghi, nên ứng dụng sẽ không tải được mô hình vào `models\`.
2. Mở `SubStudio.exe`. Không cần cài thêm Python hay FFmpeg vì cả hai đã có sẵn trong thư mục.
3. Nếu Windows SmartScreen báo "Windows protected your PC", chọn **More info → Run anyway**.
   Cảnh báo này xuất hiện vì tệp chưa được ký số. Đây là bản đồ án nên không có chứng chỉ ký mã.

Thư mục sau khi giải nén:

```
SubStudio\
  SubStudio.exe            chương trình
  _internal\               thư viện (Python, Qt, faster-whisper, underthesea) — đừng xóa
  ffmpeg\                  ffmpeg.exe, ffprobe.exe và giấy phép FFmpeg
  models\                  mô hình nhận dạng (trống lúc đầu)
  THIRD_PARTY_LICENSES.txt giấy phép phần mềm bên thứ ba
  HUONG_DAN_CAI_DAT.md     tệp này
```

## 3. Lần chạy đầu: tải mô hình

- Lần đầu bấm **Tạo phụ đề…**, SubStudio hỏi có tải mô hình hay không và cho biết dung lượng.
  Ví dụ: `small` khoảng 0,5 GB; `large-v3-turbo` khoảng 1,6 GB, là mô hình mặc định cho tiếng Việt.
- Thanh tiến trình hiện số MB đã tải. Bấm **Hủy** để dừng; lần sau tệp đang tải dở sẽ được tải lại từ đầu.
- Mô hình được lưu vào `SubStudio\models\`. Từ lần thứ hai trở đi ứng dụng chạy hoàn toàn không cần mạng.
- Không có Internet thì ứng dụng báo lỗi bằng tiếng Việt. Khi đó có thể **chép sẵn mô hình** từ máy khác:
  sao chép nguyên các thư mục `models--Systran--faster-whisper-small` (hoặc
  `models--mobiuslabsgmbh--faster-whisper-large-v3-turbo`) vào `SubStudio\models\`.
- Có thể đổi thư mục mô hình trong **Cài đặt → Thư mục mô hình…**.

## 4. Dùng nhanh

1. **Tệp → Dự án mới…** (Ctrl+N): chọn video rồi đặt tên. Mỗi dự án là một thư mục trong `Documents\SubStudio\`.
2. **Tạo phụ đề…**: chọn ngôn ngữ và mô hình. Thời gian xử lý trên CPU 6 nhân chừng 0,5 lần độ dài video với `large-v3-turbo`
   và 0,15 lần với `small`.
3. Sửa phụ đề trong bảng:
   - Phím `Space` hoặc `Ctrl+Space` để phát/dừng.
   - `Ctrl+Enter` để lưu dòng đang sửa.
   - `[` và `]` để đặt điểm đầu/cuối theo vị trí đang phát.
   - `Ctrl+Z` để hoàn tác.
4. **F7** mở bảng kiểm tra. **F8** nhảy tới lỗi kế tiếp. Lỗi đỏ (✖) phải sửa xong mới xuất được; cảnh báo vàng (⚠) chỉ để lưu ý.
5. **Tệp → Xuất SRT…** (Ctrl+E) hoặc **Xuất VTT…** (Ctrl+Shift+E), mã hóa UTF-8.

Nếu đã di chuyển hoặc đổi tên tệp video, khi mở dự án SubStudio hỏi: bấm **Tìm video…** để liên kết lại.
Hoặc chọn **Mở không có video**: vẫn sửa và xuất được phụ đề, chỉ không phát video và không nhận dạng lại.

## 5. Gỡ cài đặt

Xóa thư mục `SubStudio\`. Dự án của bạn nằm ở `Documents\SubStudio\`; giữ hoặc xóa thư mục này tùy ý.
Thiết lập (mô hình đã chọn, thư mục mô hình) nằm trong registry `HKCU\Software\SubStudio\SubStudio`.

## 6. Kiểm tra cài đặt (cho người chấm / kỹ thuật)

Mở PowerShell trong thư mục SubStudio rồi chạy:

```powershell
.\SubStudio.exe --self-check "$env:TEMP\substudio_check.json" "D:\duong dan\video.mp4"
Get-Content "$env:TEMP\substudio_check.json"
```

Lệnh này kiểm tra ffmpeg/ffprobe đi kèm, tạo dự án thử và trích âm thanh, bộ tách từ tiếng Việt, tệp VAD và khả năng
giải mã video của Qt. Nếu mọi mục đạt, tệp kết quả có dòng `"all_ok": true`.

## 7. Sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| "Không tìm thấy ffmpeg" | Thư mục `ffmpeg\` cạnh `SubStudio.exe` bị xóa hoặc bị phần mềm diệt virus chặn: giải nén lại. |
| Tải mô hình báo lỗi mạng | Kiểm tra Internet/proxy rồi thử lại, hoặc chép sẵn mô hình (mục 3). |
| Video không phát, chỉ có tiếng | Codec video lạ. Phụ đề vẫn tạo và xuất bình thường; nên chuyển video sang H.264/MP4 để xem. |
| Nhận dạng chậm | Chọn mô hình nhỏ hơn (`small`, `base`) và đóng bớt ứng dụng nặng. |
