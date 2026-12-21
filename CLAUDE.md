# CLAUDE.md — SubStudio (tên tạm)

Ứng dụng Desktop tạo và biên tập phụ đề video tự động bằng AI. Đồ án học phần Phát triển phần mềm ứng dụng.
Người dùng: một người, một máy, dữ liệu cục bộ. KHÔNG có đăng nhập, tài khoản, máy chủ.

## Công nghệ (đã chốt, không tự đổi)
- Python 3.11 hoặc 3.12, Windows 10/11, chỉ CPU.
- Giao diện: PySide6 (Qt Widgets). Phát video: QtMultimedia (QMediaPlayer + QGraphicsVideoItem). Dự phòng libVLC chỉ khi được yêu cầu.
- Media: FFmpeg + ffprobe, gọi qua `subprocess` với DANH SÁCH đối số (không ghép chuỗi, không `shell=True`).
- Nhận dạng: faster-whisper, `device="cpu"`, `compute_type="int8"`, mặc định theo ngôn ngữ: tiếng Việt `large-v3-turbo`, còn lại `small` (Vòng 2, quyết định 9); cho chọn tiny/base/small/medium/large-v3-turbo. `vad_filter=True`, `word_timestamps=True`.
- Lưu trữ: SQLite (module `sqlite3`), mỗi dự án một thư mục: `project.db`, `cache/audio.wav`, `exports/`.
- Kiểm thử: pytest. Đóng gói: PyInstaller (vòng 3).

## Kiến trúc 4 lớp — phụ thuộc chỉ đi từ trên xuống
```
app/
  ui/              # Lớp Giao diện: MainWindow, dialogs, models Qt (QAbstractTableModel), widgets
  services/        # Lớp Dịch vụ: ProjectService, MediaService, TranscriptionService,
                   #   SegmentationService, EditingService, ValidationService, ExportService
  domain/          # Lớp Miền: dataclass thuần Python, KHÔNG import Qt/sqlite/ffmpeg
  infra/
    media/         # FfprobeAdapter, FfmpegAdapter
    asr/           # IAsrEngine (Protocol), FasterWhisperEngine
    storage/       # IProjectRepository, SqliteProjectRepository, schema.sql
    subtitles/     # ISubtitleWriter, SrtWriter, VttWriter, (AssWriter – mở rộng); time_format.py
tests/             # pytest, đặt tên test_<module>.py
docs/devlog.md     # Nhật ký: quyết định, lỗi gặp phải, số đo — dùng để viết Chương 5
scripts/           # Công cụ dòng lệnh: run_pipeline.py, measure.py
```
- `domain` và `infra/subtitles/time_format.py`, `services/segmentation` phải test được không cần Qt.
- UI không gọi trực tiếp infra; đi qua services.
- Tác vụ dài (ffmpeg, nhận dạng) chạy trong QThread/worker, báo tiến trình bằng Signal, hủy bằng cờ kiểm tra giữa các segment. UI không được đơ.

## Mô hình miền (tên phải khớp báo cáo)
- `Project(id, name, created_at, updated_at, rules: SegmentationRules, schema_version)`
- `MediaFile(path, file_size, mtime, duration_ms, width, height, fps, video_codec, audio_codec, has_audio)`
- `TranscriptionRun(id, engine, model_name, language, params, status, started_at, finished_at, elapsed_ms)`; status ∈ running|done|cancelled|failed
- `Segment(idx, start_ms, end_ms, text, avg_logprob, no_speech_prob, compression_ratio, words: list[Word])`
- `Word(idx, start_ms, end_ms, text, probability)`
- `Cue(id, start_ms, end_ms, text, source, segment_id, needs_review, edited_at)`; source ∈ ai|manual|imported; `edited_at` từ Vòng 2 (quyết định 3)
- `SegmentationRules(max_chars_per_line=42, max_lines=2, min_duration_ms=833, max_duration_ms=7000, max_cps=17.0, min_gap_ms=80, pause_ms=500)`
- `ValidationIssue(cue_id, code, severity, message)`; severity ∈ critical|warning

## Quy ước bắt buộc
1. Mọi mốc thời gian lưu dạng `int` mili-giây. Chỉ đổi sang chuỗi khi xuất tệp.
   SRT `HH:MM:SS,mmm` · VTT `HH:MM:SS.mmm` · ASS `H:MM:SS.cc`.
2. Văn bản từ AI: chuẩn hóa Unicode NFC, bỏ khoảng trắng thừa. Tệp xuất UTF-8.
3. Kết quả gốc của AI (segment, word) KHÔNG bao giờ bị ghi đè khi người dùng sửa; người dùng chỉ sửa `cue`.
4. Đường dẫn dùng `pathlib.Path`; phải chạy với đường dẫn có dấu tiếng Việt và khoảng trắng.
5. Type hints đầy đủ; dataclass cho domain; không biến toàn cục.
6. Lỗi hiển thị cho người dùng bằng tiếng Việt, dễ hiểu; chi tiết kỹ thuật ghi log (`logging`).
7. Mỗi tính năng mới phải kèm test cho phần logic thuần.
8. Cuối mỗi phiên làm việc: thêm 3–5 dòng vào `docs/devlog.md` (đã làm gì, quyết định gì, vì sao, số đo nếu có).

## Không được làm
- Không thêm đăng nhập, mạng, server, cloud, telemetry.
- Không huấn luyện/tinh chỉnh mô hình.
- Không đổi công nghệ đã chốt khi chưa hỏi.
- Không viết code UI trong `domain/` hoặc `services/`.

## Quyết định đã chốt (Vòng 1)
1. Mạng: ngoại lệ DUY NHẤT là faster-whisper tải mô hình lần đầu. Ngoài ra không dùng mạng.
   Lần đầu mà không có mạng → báo lỗi tiếng Việt.
2. `ffprobe.probe()` trả `has_audio=False` (không ném lỗi); `MediaService` báo lỗi tiếng Việt khi nhập/tạo phụ đề cho video không có âm thanh.
3. Kết quả một lần nhận dạng lưu trong MỘT giao dịch. Hủy/lỗi → không lưu segment/cue dở dang, dữ liệu cũ giữ nguyên,
   nhưng vẫn ghi một dòng `transcription_run` với status `cancelled`/`failed` và `elapsed_ms`.
4. Nhận dạng lại: thay toàn bộ cue bằng cue của lần chạy mới (Vòng 1 cue chỉ xem). Segment/word của các lần chạy cũ được giữ.
   Từ Vòng 2 (khi có cue `manual`) phải hỏi người dùng trước.
5. `Cue.segment_id` = id của segment chứa từ ĐẦU TIÊN của cue. Trong DB, segment/word/cue có khóa `id` riêng; `idx` chỉ là thứ tự.
6. Một dự án gắn cố định MỘT video (`media_file.project_id UNIQUE`); KHÔNG cho thay video — muốn video khác thì tạo dự án mới.
   Liên kết lại khi video bị di chuyển: Vòng 3.
7. Thời điểm theo đồng hồ (`created_at`, `updated_at`, `started_at`, `finished_at`) lưu `int` epoch mili-giây.
8. Vòng 1: CPS chỉ hiển thị (cột trong bảng), chưa dùng `max_cps` để ngắt hay kiểm tra. STT tính theo thứ tự `start_ms`.
9. Khi nạp/tải mô hình (không hủy được): thanh tiến trình ở chế độ chờ, ghi "Đang nạp mô hình…", rồi mới chuyển sang %.
   Ngôn ngữ "Tự động" → `language=None`; lưu ngôn ngữ nhận diện được (`info.language`) vào `TranscriptionRun.language`.
10. Tên hàm/biến bằng tiếng Anh (ví dụ `_should_break` thay cho `nen_ngat`; báo cáo ghi chú nghĩa tiếng Việt).
11. `scripts/run_pipeline.py` gọi infra trực tiếp ở Prompt 4; chuyển sang gọi services ở Prompt 6.
12. Kiểm tra "video không âm thanh": test tự sinh tệp bằng ffmpeg lavfi; kiểm tra tay dùng `samples/no_audio.mkv` (tạo bằng `ffmpeg -an`).
    `samples/silent.mkv` CÓ luồng âm thanh (chỉ im lặng).
13. Mỗi package có `__init__.py`. Cache mô hình là thuộc tính của đối tượng engine (không dùng biến cấp module).
14. Mô hình lưu trong `<thư mục gốc dự án>/models/` (máy dev: `E:\Individual_project\AI caption\models\`), không dùng
    cache HuggingFace mặc định ở ổ C. Đường dẫn truyền qua hàm khởi tạo `FasterWhisperEngine(models_dir=...)`
    → `download_root`; `run_pipeline.py --models-dir`; Prompt 7 lưu bằng QSettings. Nạp thử `local_files_only=True` trước,
    chỉ tải từ mạng khi chưa có mô hình (đúng ngoại lệ mạng ở điểm 1). `models/` nằm trong `.gitignore`.
- pytest mặc định bỏ qua test `slow` (chạy riêng: `pytest -m slow`); test cần ffmpeg đánh dấu `integration`.

## Quyết định đã chốt (Vòng 2)
1. Từ điển dự án: bảng `vocabulary_term` (lược đồ v2, migration có sao lưu `project.db.v<N>.bak`); truyền cho
   faster-whisper qua CẢ `initial_prompt` và `hotwords` (mặc định `HintMode.BOTH`), ghi vào `transcription_run.params`.
2. Dự án mới bắt buộc chọn video; probe + kiểm tra âm thanh trước khi tạo thư mục; dự án + video ghi trong một giao dịch.
3. Cue đã sửa: lược đồ v3 thêm `cue.edited_at` (epoch ms, NULL = chưa sửa). Sửa nội dung / thêm dòng → `source=manual`;
   sửa giờ, dịch mốc, tách, gộp → giữ `source`, đặt `edited_at`. Hoàn tác trả lại cả hai. Nhận dạng lại cảnh báo khi có
   cue `manual` hoặc có `edited_at`. Có bảng `edit_log` để đo thời gian sửa.
4. Cờ ⚠ needs_review tự tắt khi sửa nội dung dòng đó; có nút "Đánh dấu đã xem".
5. Phát/dừng: Space khi không gõ trong ô chữ; Ctrl+Space ở mọi nơi.
6. Nội dung đang sửa được lưu khi Ctrl+Enter và khi chuyển sang dòng khác (mỗi lần lưu là một bước hoàn tác).
7. Lịch sử hoàn tác chỉ trong bộ nhớ; mỗi lệnh/hoàn tác/làm lại lưu SQLite ngay trong một giao dịch.
8. Đồng bộ phụ đề theo thời điểm khung hình (`QVideoSink.videoFrameChanged`), không theo `positionChanged` (~20 Hz).
9. Mô hình mặc định: tiếng Việt `large-v3-turbo`, tiếng Anh/Tự động `small`; nhớ lựa chọn riêng từng ngôn ngữ (QSettings
   `last_model/<vi|en|auto>`). Lý do (clip tiếng Việt 41 s, i5-11400H, int8): WER small 16,2% · medium 13,1% ·
   turbo 7,7% (CER 3,2%), RTF turbo 0,45–0,50 ≤ 1 và nhanh hơn medium (0,67–0,84); turbo viết đúng cả 5 tên riêng không cần
   từ điển. Sửa tay toàn bộ clip từ kết quả turbo: 7 thao tác, 100 s (WER 7,7% → 1,5%).
   Tiếng Anh small đã đủ tốt (4,8%, RTF 0,12) nên không đổi. Đánh đổi: tải 1,6 GB lần đầu, RAM nhiều hơn.
   PhoWhisper-small bị loại: không dấu câu/chữ hoa (ngắt "hết câu" vô dụng), số viết bằng chữ, ảo giác cuối clip (WER 101%).
   Vẫn còn ~8% lỗi tiếng Việt → giá trị nằm ở công cụ sửa (Phần C); báo cáo phải nói rõ.

## Quyết định đã chốt (Vòng 3) — từ `rounds/VONG3_HUONG_DAN.md`
1. Tập thử ≥ 4 clip tiếng Việt; chép chuẩn theo LỜI NÓI (`docs/measurements/QUY_UOC_CHEP.md`); WER gộp = tổng lỗi / tổng từ.
2. CPS > max_cps chỉ CẢNH BÁO, không chặn xuất; lệnh "Nới thời gian" (hoàn tác được) kéo end vào khoảng trống sau, giữ min_gap.
3. ValidationService: critical (START_GE_END, OUT_OF_RANGE, OVERLAP, EMPTY_TEXT) chặn xuất; warning hỏi "Vẫn xuất?".
4. Ngắt dòng không tách từ ghép: thử tối đa 2 giờ, thư viện phải được duyệt trước (giấy phép, dung lượng, không kéo torch).
5. Turbo trả ít segment: giữ nguyên; needs_review theo xác suất từng từ. QSettings cũ: giữ nguyên.
6. Đóng gói PyInstaller onedir; mô hình mặc định `<thư mục exe>/models`; ffmpeg/ffprobe đi kèm, ưu tiên hơn PATH.
7. Sau Vòng 3 đóng băng mã (tag `v1.0`); từ 23/12 chỉ sửa lỗi.

## Vòng hiện tại
Hướng dẫn từng vòng nằm trong `rounds/` (VONG1_HUONG_DAN.md, VONG2_HUONG_DAN.md, …). Vòng đang làm: **Vòng 3**
(`rounds/VONG3_HUONG_DAN.md`). Chỉ làm phạm vi của vòng đó.
