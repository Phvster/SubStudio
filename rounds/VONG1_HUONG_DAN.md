# Vòng 1 — Luồng tối thiểu: Video → Âm thanh → Nhận dạng → Phân đoạn → Xuất SRT/VTT

Thời gian: Ngày 1–2 (20–21/12/2026). Kết thúc vòng 1, ứng dụng phải: tạo dự án, nhập video, tạo phụ đề tự động
(chạy nền, có tiến trình, hủy được), hiển thị danh sách phụ đề (chỉ xem), xuất SRT và VTT.

---

## Kế hoạch 7 ngày (mục tiêu xong 26/12, dự phòng đến 01/01/2027)

| Ngày | Sản phẩm | Báo cáo |
| --- | --- | --- |
| 1 – CN 20/12 | Vòng 1: khung dự án, domain, ffprobe/ffmpeg, faster-whisper, phân đoạn, SRT/VTT, test | Ghi devlog; chuẩn bị bộ video thử |
| 2 – T2 21/12 | Vòng 1: SQLite, giao diện tối thiểu, worker + tiến trình + hủy | Chương 3 (yêu cầu, use case, quy tắc) |
| 3 – T3 22/12 | Vòng 2: trình phát + phụ đề chồng video + đồng bộ bảng | Vẽ sơ đồ Chương 3 |
| 4 – T4 23/12 | Vòng 2: sửa nội dung, sửa mốc, tách/gộp, hoàn tác | Chương 4 (kiến trúc, lớp, tuần tự, dữ liệu) |
| 5 – T5 24/12 | Vòng 3: kiểm tra lỗi, đánh dấu đoạn AI không chắc, liên kết lại video | Chương 4 (AI, giao diện) |
| 6 – T6 25/12 | Vòng 3: đo WER/RTF, đóng gói .exe, sửa lỗi | Chương 5 + Chương 2 |
| 7 – T7 26/12 | Ca kiểm thử, chụp ảnh | Chương 1, Mở đầu, Kết luận, định dạng Word, rà truy vết |
| 27/12 – 01/01 | Dự phòng | Dự phòng, đọc lại |

---

## 0. Chuẩn bị môi trường (làm tay, ~30 phút)

1. Cài Python 3.11 hoặc 3.12 (tick "Add to PATH").
2. Cài FFmpeg: `winget install Gyan.FFmpeg` rồi mở terminal mới, kiểm tra `ffmpeg -version` và `ffprobe -version`.
3. Tạo thư mục dự án (ví dụ `G:\SubStudio`), chép `CLAUDE.md` và tệp này vào gốc thư mục.
4. Trong thư mục đó:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install PySide6 faster-whisper pytest
   git init
   ```
5. Chuẩn bị 3 clip thử ngắn (30 giây – 3 phút) do bạn tự quay/ghi: 1 tiếng Việt rõ, 1 tiếng Anh, 1 có nhạc nền hoặc im lặng dài. Đặt ở `samples/` (thêm `samples/` vào `.gitignore`).
6. Lần đầu chạy nhận dạng, faster-whisper sẽ tải mô hình từ Internet (cần mạng một lần).

---

## 1. Các prompt cho Claude Code (dán lần lượt, chờ xong từng bước mới sang bước sau)

### Prompt 1 — Lập kế hoạch (chưa code)
```
Đọc CLAUDE.md và VONG1_HUONG_DAN.md. Chưa viết code. Hãy đề xuất kế hoạch cho Vòng 1:
cây thư mục, danh sách module và hàm/lớp chính, thứ tự làm, test cần có. Chỉ ra chỗ nào
bạn thấy mâu thuẫn hoặc thiếu thông tin trong 2 tệp đó.
```
Kiểm tra: kế hoạch khớp kiến trúc 4 lớp; không có đăng nhập/server. Sửa kế hoạch nếu cần rồi mới sang bước 2.

### Prompt 2 — Khung dự án + domain + định dạng thời gian
```
Tạo khung thư mục theo CLAUDE.md, pyproject hoặc requirements.txt (cố định phiên bản đã cài),
.gitignore, app/domain/models.py với các dataclass trong CLAUDE.md, và
app/infra/subtitles/time_format.py gồm format_srt(ms), format_vtt(ms), format_ass(ms), parse_srt_time(s).
Viết tests/test_time_format.py: 0 ms, 999 ms, 3723004 ms -> "01:02:03,004"/"01:02:03.004",
làm tròn ASS về phần trăm giây, giá trị > 10 giờ. Chạy pytest và sửa đến khi xanh.
```
Kiểm tra: `pytest` xanh; domain không import Qt.

### Prompt 3 — Media: ffprobe + ffmpeg
```
Viết app/infra/media/ffprobe_adapter.py: probe(path) -> MediaFile, dùng
ffprobe -v error -print_format json -show_format -show_streams; báo lỗi rõ ràng khi
không đọc được tệp, không có luồng âm thanh, hoặc không tìm thấy ffprobe.
Viết ffmpeg_adapter.py: extract_audio(src, dst, on_progress, should_cancel) tạo WAV 16 kHz mono pcm_s16le,
đọc tiến trình qua "-progress pipe:1", hủy được bằng cách terminate tiến trình.
Gọi subprocess bằng list đối số. Viết test dùng một tệp WAV/MP4 ngắn tạo bằng ffmpeg trong test
(lavfi sine) để không phụ thuộc samples/. Thêm test cho tệp giả mạo (txt đổi đuôi .mp4).
```
Kiểm tra: chạy được với đường dẫn có dấu tiếng Việt và khoảng trắng.

### Prompt 4 — Bộ nhận dạng
```
Viết app/infra/asr/base.py định nghĩa IAsrEngine (Protocol) với
transcribe(audio_path, language, on_segment, should_cancel) -> (list[Segment], info).
Viết faster_whisper_engine.py dùng WhisperModel(model, device="cpu", compute_type="int8"),
transcribe(..., vad_filter=True, word_timestamps=True, beam_size=5). Duyệt generator từng segment:
đổi giây -> ms (int), chuẩn hóa NFC, giữ avg_logprob, no_speech_prob, compression_ratio, words.probability;
gọi on_segment để báo tiến trình (segment.end / info.duration); kiểm tra should_cancel sau mỗi segment.
Cache model theo (tên, compute_type) để không nạp lại. Viết scripts/run_pipeline.py:
video -> wav -> segments -> in ra 10 dòng đầu, và ghi thời gian xử lý, RTF = thời gian xử lý / thời lượng audio.
```
Kiểm tra: chạy `python scripts/run_pipeline.py samples/<clip>.mp4 --model small --language vi`. Ghi RTF vào devlog.

### Prompt 5 — Phân đoạn phụ đề + bộ ghi SRT/VTT
```
Viết app/services/segmentation.py theo thuật toán tham lam: gom Word thành Cue, ngắt khi
(1) vượt max_chars_per_line*max_lines, (2) khoảng lặng >= pause_ms, (3) vượt max_duration_ms,
(4) gặp dấu kết câu và đã đủ min_duration_ms. Sau đó ngắt dòng tối đa max_lines dòng, ưu tiên dòng dưới dài hơn,
rồi chỉnh thời gian: kéo dài tới min_duration_ms nếu còn chỗ, giữ min_gap_ms, không vượt thời lượng video.
Đánh dấu needs_review=True nếu có word.probability < 0.5 (ngưỡng tạm, sẽ chỉnh ở vòng 3).
Viết app/infra/subtitles/srt_writer.py và vtt_writer.py (UTF-8), và parser SRT tối thiểu để test ghi-rồi-đọc.
Test: không cue nào > 42 ký tự/dòng hay > 2 dòng; start < end; không chồng lấn; ghi rồi đọc lại SRT giống hệt.
Cập nhật run_pipeline.py để xuất .srt và .vtt.
```
Kiểm tra: mở tệp .srt/.vtt bằng VLC cùng video, tiếng Việt đúng dấu.

### Prompt 6 — Lưu trữ SQLite + services
```
Viết app/infra/storage/schema.sql (bảng project, media_file, transcription_run, segment, word, cue
với CHECK end_ms > start_ms, khóa ngoại, ON DELETE CASCADE) và SqliteProjectRepository
(create/open/save; lưu kết quả một lần nhận dạng trong MỘT giao dịch). Viết ProjectService, MediaService,
TranscriptionService (điều phối: probe -> extract (dùng cache nếu có) -> asr -> segmentation -> lưu), ExportService.
Test repository bằng thư mục tạm.
```

### Prompt 7 — Giao diện tối thiểu
```
Viết giao diện PySide6: MainWindow có menu Tệp (Dự án mới, Mở dự án, Mở gần đây, Xuất SRT, Xuất VTT),
nút "Nhập video" (hiển thị thời lượng, độ phân giải, codec), nút "Tạo phụ đề" mở hộp thoại chọn model và ngôn ngữ
(Tự động / Tiếng Việt / Tiếng Anh). Chạy TranscriptionService trong QThread; thanh tiến trình + nút Hủy ở thanh trạng thái;
khi hủy, dữ liệu cũ giữ nguyên. Hiển thị cue trong QTableView (QAbstractTableModel): STT, Bắt đầu, Kết thúc,
Thời lượng, CPS, Nội dung; dòng needs_review tô màu nhẹ. Lỗi hiển thị bằng QMessageBox tiếng Việt.
Danh sách dự án gần đây lưu bằng QSettings.
```
Kiểm tra: khi đang nhận dạng vẫn kéo cửa sổ, bấm menu được (UI không đơ).

---

## 2. Checklist hoàn thành Vòng 1

- [ ] `pytest` xanh, có test cho time_format, ffprobe, segmentation, srt/vtt, repository
- [ ] Nhập tệp giả mạo / video không âm thanh → thông báo lỗi tiếng Việt, không crash
- [ ] Tạo phụ đề cho 3 clip thử; hủy giữa chừng hoạt động
- [ ] Đóng app, mở lại dự án → phụ đề còn nguyên
- [ ] Tệp SRT/VTT mở đúng trên VLC
- [ ] Đã ghi RTF của tiny/base/small cho ít nhất 1 clip vào `docs/devlog.md`
- [ ] Commit Git với thông điệp rõ ràng

## 3. Thu thập cho báo cáo trong Vòng 1

- Ảnh: hộp thoại cấu hình nhận dạng, thanh tiến trình, bảng phụ đề sau khi tạo (dùng cùng 1 clip mẫu cho mọi ảnh).
- Đoạn mã nên trích: vòng lặp worker có kiểm tra hủy; hàm `nen_ngat` của phân đoạn; `format_srt`.
- Số đo: RTF theo model; số cue và tỷ lệ cue vi phạm quy tắc trước/sau phân đoạn.
- Lỗi gặp phải + cách sửa (đưa vào 5.3 và phần hạn chế).

Xong Vòng 1, gửi lại cho mình: kết quả `pytest`, cây thư mục, nội dung devlog, và vấn đề còn vướng.
Mình sẽ rà rồi đưa hướng dẫn Vòng 2 cùng bản nháp Chương 3.
