# Dữ kiện cho báo cáo — SubStudio v1.0

Mã FR, NFR, BR, UC lấy từ `REQUIREMENTS.md`. Số liệu chốt ngày 21/12/2026, máy đo: i5-11400H, 16 GB RAM, Windows 11, chỉ dùng CPU.

## 1. Phiên bản

| Thành phần | Phiên bản | Thành phần | Phiên bản |
|---|---|---|---|
| Python | 3.12.6 | underthesea | 9.5.0 |
| PySide6 (Qt) | 6.12.1 | huggingface_hub | 2.8.0 |
| faster-whisper | 1.2.1 | pytest | 9.2.0 |
| CTranslate2 | 4.9.4 | PyInstaller | 6.22.3 |
| FFmpeg (gyan.dev, full) | 9.1 | Lược đồ CSDL | v3 |

## 2. Quy mô mã nguồn

- Mã ứng dụng: 6894 dòng (ui 2857, services 1567, domain 551, infra 1649, còn lại 270). Mã test: 4705 dòng. Script: 489 dòng. Đếm cả dòng trống và chú thích.
- Test: 533 ca chạy mặc định, thêm 1 ca `slow` chạy riêng.
- Theo tệp `tests/test_*.py`: ui 74 · time_format 57 · services 50 · segmentation 42 · evaluation 33 · validation 28 · sqlite_repository 26 · editing 22 · timeline 21 · domain 20 · faster_whisper_engine 20 · ffprobe_adapter 17 · editing_service 16 · editing_controller 15 · ffmpeg_adapter 15 · timeutil 15 · vocabulary 14 · subtitle_writers 13 · compound_detector 10 · playback 10 · selfcheck 6 · architecture 4 · runtime 4 · measure_summary 1.

## 3. Lớp theo kiến trúc

**Giao diện (`app/ui`)**
- `MainWindow`: cửa sổ chính, menu, điều phối thao tác.
- `VideoPanel`, `SubtitleOverlay`: phát video và phụ đề chồng lên hình.
- `PlaybackController`: đồng bộ trình phát với bảng theo khung hình.
- `CueTableModel`: dữ liệu bảng phụ đề cho Qt.
- `CueEditorPanel`: khung sửa nội dung và mốc của một dòng.
- `EditController`, `CueCommand` (10 lớp con): lệnh biên tập, hoàn tác qua `QUndoStack`.
- `ValidationPanel`: bảng liệt kê lỗi phụ đề.
- `TranscriptionWorker`, `DownloadWorker`: chạy tác vụ dài trong `QThread`.
- `NewProjectDialog`, `TranscribeDialog`, `RetranscribeDialog`, `VocabularyDialog`: các hộp thoại.
- `RecentProjects`: danh sách dự án gần đây (QSettings).

**Dịch vụ (`app/services`)**
- `ProjectService`, `ProjectContext`: tạo, mở dự án; giữ dự án đang mở.
- `MediaService`: kiểm tra video, trích âm thanh, liên kết lại video.
- `TranscriptionService`: điều phối trích âm, nhận dạng, phân đoạn, lưu.
- `segmentation.build_cues`: thuật toán phân đoạn (hàm thuần, không phải lớp).
- `EditingService`, `CueChange`: lập và áp dụng thay đổi trên dòng phụ đề.
- `ValidationService`: kiểm tra 11 mã lỗi.
- `ExportService`: xuất tệp qua `ISubtitleWriter`.
- `CueTimeline`: tìm dòng theo thời điểm bằng tìm kiếm nhị phân.
- `Services`: gói các dịch vụ cho giao diện.

**Miền (`app/domain`)**
- `Project`, `MediaFile`, `TranscriptionRun`, `SegmentationRules`: dự án, video, lần nhận dạng, quy tắc.
- `Segment`, `Word`: kết quả gốc của AI, bất biến.
- `Cue`: dòng phụ đề, đối tượng duy nhất người dùng sửa.
- `ValidationIssue`: một lỗi trên một dòng.
- `AppError`, `OperationCancelled`: lỗi có thông điệp tiếng Việt; tín hiệu hủy.

**Hạ tầng (`app/infra`)**
- `FfprobeAdapter`, `FfmpegAdapter`: đọc thông tin video, trích âm thanh.
- `IAsrEngine`, `FasterWhisperEngine`: nhận dạng giọng nói, tải mô hình.
- `IProjectRepository`, `SqliteProjectRepository`: lưu trữ dự án.
- `ISubtitleWriter`, `SrtWriter`, `VttWriter`: ghi tệp phụ đề.
- `UndertheseaCompoundDetector`: tìm chỗ ngắt cắt đôi từ ghép.

## 4. Lược đồ CSDL v3 (`app/infra/storage/schema.sql`)

Mọi bảng có `id INTEGER PRIMARY KEY`. Dấu `?` là cột cho phép NULL. Mốc thời gian là INTEGER mili-giây.

| Bảng | Cột (INTEGER nếu không ghi) | Ràng buộc chính |
|---|---|---|
| project | name TEXT, created_at, updated_at, schema_version, max_chars_per_line, max_lines, min_duration_ms, max_duration_ms, max_cps REAL, min_gap_ms, pause_ms | CHECK giá trị dương; max_duration > min_duration |
| media_file | project_id, path TEXT, file_size, mtime, duration_ms, width?, height?, fps? REAL, video_codec? TEXT, audio_codec? TEXT, has_audio | FK project, UNIQUE(project_id): một video mỗi dự án |
| transcription_run | project_id, engine TEXT, model_name TEXT, language? TEXT, params_json TEXT, status TEXT, started_at, finished_at?, elapsed_ms? | FK project; status ∈ running, done, cancelled, failed |
| segment | run_id, idx, start_ms, end_ms, text TEXT, avg_logprob REAL, no_speech_prob REAL, compression_ratio REAL | FK run; UNIQUE(run_id, idx); end ≥ start |
| word | segment_id, idx, start_ms, end_ms, text TEXT, probability REAL | FK segment; UNIQUE(segment_id, idx); end ≥ start |
| cue | project_id, run_id?, segment_id?, start_ms, end_ms, text TEXT, source TEXT, needs_review, edited_at? | FK project (CASCADE), run và segment (SET NULL); end > start; source ∈ ai, manual, imported |
| vocabulary_term | project_id, position, term TEXT | FK project; UNIQUE(project_id, position); term khác rỗng |
| edit_log | project_id, at_ms, action TEXT, command TEXT, cue_count | FK project; action ∈ do, undo, redo |

## 5. Trạng thái yêu cầu chức năng

Đường dẫn mã tính từ `app/`, test tính từ `tests/`.

| Mã | Trạng thái | Mã nguồn | Test | Ghi chú |
|---|---|---|---|---|
| FR-01 | Hoàn thành | services/project_service.py | test_services.py | Lưu tự động; đóng dự án khi mở dự án khác hoặc thoát |
| FR-02 | Hoàn thành | services/media_service.py | test_ffprobe_adapter.py | |
| FR-03 | Hoàn thành | services/media_service.py | test_ui.py | Sai lệch thời lượng ≤ 100 ms |
| FR-04 | Hoàn thành | infra/media/ffmpeg_adapter.py | test_ffmpeg_adapter.py | |
| FR-05 | Một phần | infra/asr/faster_whisper_engine.py | test_faster_whisper_engine.py | Chọn được mô hình, ngôn ngữ, tự phát hiện. VAD luôn bật, không có tùy chọn |
| FR-06 | Hoàn thành | ui/workers.py | test_ui.py | Hủy có thể chờ khoảng 10 s với mô hình lớn (TC-07) |
| FR-07 | Hoàn thành | services/segmentation.py | test_segmentation.py | |
| FR-08 | Hoàn thành | ui/playback_controller.py | test_playback.py | |
| FR-09 | Hoàn thành | domain/editing.py | test_editing.py | |
| FR-10 | Hoàn thành | services/editing_service.py | test_editing_service.py | |
| FR-11 | Hoàn thành | ui/commands.py | test_editing_controller.py | Lịch sử chỉ giữ trong phiên làm việc |
| FR-12 | Hoàn thành | services/segmentation.py | test_segmentation.py | Theo xác suất từng từ |
| FR-13 | Hoàn thành | services/validation.py | test_validation.py | |
| FR-14 | Hoàn thành | services/export_service.py | test_subtitle_writers.py | |
| FR-15 | Không làm | infra/subtitles/time_format.py | test_time_format.py | Mới có hàm định dạng mốc ASS, chưa có bộ ghi |
| FR-16 | Hoàn thành | infra/storage/sqlite_repository.py | test_sqlite_repository.py | |
| FR-17 | Không làm | infra/subtitles/srt_parser.py | test_subtitle_writers.py | Bộ đọc SRT chỉ phục vụ đo WER, không có chức năng nhập |
| FR-18 | Không làm | — | — | |
| FR-19 | Không làm | — | — | Có điểm mở rộng `IAsrEngine` |
| FR-20 | Một phần | ui/main_window.py | test_ui.py | Chọn được thư mục mô hình; mô hình theo ngôn ngữ là lựa chọn gần nhất, chưa có màn hình cài đặt |
| FR-21 | Hoàn thành | domain/vocabulary.py | test_vocabulary.py | |

Tổng: 15 Hoàn thành, 2 Một phần, 4 Không làm (một mục Should là FR-15, ba mục Could). Ánh xạ BR và mã lỗi: `REQUIREMENTS.md`, khớp docstring `services/validation.py`.

## 6. Số đo

CSV nằm ở `docs/measurements/`, ảnh ở `docs/screenshots/`.

| Số đo | Giá trị | Nguồn |
|---|---|---|
| WER gộp tiếng Việt, 4 clip (small, medium, turbo) | 19,4% · 11,6% · 6,2% | `20261221_155348_v3-vi-r1.csv`, `20261221_155836_v3-vi-r2.csv` |
| CER gộp | 10,1% · 5,9% · 3,2% | như trên |
| RTF trung vị, chỉ nhận dạng (NFR-02) | 0,27 · 0,65 · 0,43 | như trên |
| Tiếng Anh, small | WER 4,8%, RTF 0,12 | `20261220_222713_en-baseline.csv` |
| WER không → có từ điển, clip bản tin | small 16,2% → 15,4%; turbo 7,7% → 9,2% | `20261220_224821_vi-baseline-ref2.csv`, `20261220_225101_vi-vocab-both-ref2.csv` |
| Ngắt dòng giữa từ ghép | 7 → 0 trên 27 dòng phụ đề hai dòng chữ | `scripts/compound_breaks.py`, devlog D1 |
| Lệch hiển thị phụ đề (NFR-03) | sớm 3–13 ms, trung bình 8,1 ms | devlog Vòng 2, C2 |
| Luồng giao diện khi nhận dạng (NFR-01) | trả lời ≤ 1 ms, 88 lần đo | TC-06 |
| Hủy nhận dạng với turbo | 10,5 s; đo lại 10,2 s | TC-07 |
| Cửa sổ hiện sau khi mở .exe | 0,66–1,10 s, trung vị 0,87 s | devlog E1 |
| Dung lượng gói | 852 MB; nén zip 331 MB; chưa gồm mô hình | devlog E1 |
| Sửa tay kết quả turbo, clip 41 s | 7 thao tác, 100 s; WER 7,7% → 1,5% | devlog Vòng 2 |
| Ca kiểm thử trên .exe | 24 ca: 23 Đạt, 1 Đạt có hạn chế (TC-07) | `docs/TEST_CASES.md` |

- **Thời gian làm phụ đề: chưa đo so sánh với làm thủ công.**
- Clip `vietnamese` với turbo: 7,7% ở Vòng 2, 6,9% ở Vòng 3, vì bản chép chuẩn đổi "knock-out" thành "nốc ao". Không so chéo hai bộ số.
- Lỗi còn lại: L10, Ctrl+Z không tác dụng khi con trỏ ở ô giờ (`docs/TEST_CASES.md`).
- Ca kiểm thử chạy tự động trên `SubStudio.exe` thật, không phải người bấm tay.
- Tập thử 4 clip chỉ có 2 nội dung, đều là giọng đọc; clip ồn được trộn từ clip giọng Bắc. Chưa có hội thoại hay giọng miền Nam.
- Bản chép chuẩn của hai clip mới có vài chỗ nghi chưa đúng lời nói; giữ nguyên theo quyết định, không đo lại.
- Chưa thử .exe trên một máy Windows khác ngoài máy phát triển.
