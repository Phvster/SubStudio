# Dữ kiện cho báo cáo — SubStudio v1.1

Mã FR, NFR, BR, UC lấy từ `REQUIREMENTS.md`. Số liệu v1.0 chốt ngày 21/12/2026, số liệu v1.1 chốt ngày 22/12/2026 (bản đóng băng tính năng), máy đo: i5-11400H, 16 GB RAM, Windows 11, chỉ dùng CPU.

## 1. Phiên bản

| Thành phần | Phiên bản | Thành phần | Phiên bản |
|---|---|---|---|
| Python | 3.12.6 | underthesea | 9.5.0 |
| PySide6 (Qt) | 6.12.1 | huggingface_hub | 2.8.0 |
| faster-whisper | 1.2.1 | pytest | 9.2.0 |
| CTranslate2 | 4.9.4 | PyInstaller | 6.22.3 |
| FFmpeg (gyan.dev, full, có libass) | 9.1 | Lược đồ CSDL | v3 (v1.1 không đổi) |
| numpy | 2.5.5 | Biểu tượng Lucide (ISC) | 15 tệp SVG trong `app/ui/icons/` |

v1.1 không thêm thư viện Python mới; chỉ thêm bộ biểu tượng Lucide (giấy phép ISC, ghi trong `THIRD_PARTY_LICENSES.txt`
và `app/ui/icons/LICENSE-lucide.txt`). Xuất video có phụ đề dùng bộ lọc `subtitles` (libass) của FFmpeg đã đi kèm.

## 2. Quy mô mã nguồn

- **v1.1:** mã ứng dụng 9383 dòng (ui 4608, services 1791, domain 711, infra 2003, còn lại 270). Mã test: 5764 dòng. Script: 734 dòng.
- v1.0: mã ứng dụng 6894 dòng (ui 2857, services 1567, domain 551, infra 1649, còn lại 270). Mã test: 4705 dòng. Script: 489 dòng.
- Đếm cả dòng trống và chú thích, mọi tệp `.py`.
- Test v1.1: 614 ca chạy mặc định, thêm 1 ca `slow` chạy riêng (v1.0: 533).
- Theo tệp `tests/test_*.py` (v1.1): ui 98 · time_format 57 · services 54 · segmentation 42 · evaluation 33 · validation 28 · sqlite_repository 26 · editing 22 · timeline 21 · faster_whisper_engine 21 · ffmpeg_adapter 20 · domain 20 · ffprobe_adapter 17 · editing_service 16 · editing_controller 15 · timeutil 15 · vocabulary 14 · subtitle_writers 13 · theme 10 · playback 10 · compound_detector 10 · rules 9 · subtitle_import 8 · ass_writer 8 · waveform 6 · selfcheck 6 · search 6 · architecture 4 · runtime 4 · measure_summary 1.

## 3. Lớp theo kiến trúc

**Giao diện (`app/ui`)**
- `MainWindow`: cửa sổ chính, menu, điều phối thao tác.
- `VideoPanel`, `SubtitleOverlay`: phát video và phụ đề chồng lên hình.
- `PlaybackController`: đồng bộ trình phát với bảng theo khung hình.
- `CueTableModel`: dữ liệu bảng phụ đề cho Qt.
- `CueEditorPanel`: khung sửa nội dung và mốc của một dòng.
- `EditController`, `CueCommand` (12 lớp con; v1.1 thêm `ReplaceAllCommand`, `ImportCuesCommand`): lệnh biên tập, hoàn tác qua `QUndoStack`.
- `ValidationPanel`: bảng liệt kê lỗi phụ đề.
- `TranscriptionWorker`, `DownloadWorker`, `VideoExportWorker`, `WaveformWorker`: chạy tác vụ dài trong `QThread`.
- `NewProjectDialog`, `TranscribeDialog`, `RetranscribeDialog`, `VocabularyDialog`, `SettingsDialog` (v1.1): các hộp thoại.
- `WelcomePanel`, `RecentCard` (v1.1): màn hình khởi động, thẻ dự án gần đây.
- `FindReplaceBar` (v1.1): thanh tìm và thay thế.
- `WaveformView` (v1.1): dải dạng sóng và khối phụ đề, kéo mép để đổi mốc.
- `theme` (v1.1): bảng màu sáng/tối, QSS, biểu tượng; `ThemeMode` ∈ sáng, tối, theo Windows.
- `RecentProjects`: danh sách dự án gần đây (QSettings).

**Dịch vụ (`app/services`)**
- `ProjectService`, `ProjectContext`: tạo, mở dự án; giữ dự án đang mở.
- `MediaService`: kiểm tra video, trích âm thanh, liên kết lại video.
- `TranscriptionService`: điều phối trích âm, nhận dạng, phân đoạn, lưu.
- `segmentation.build_cues`: thuật toán phân đoạn (hàm thuần, không phải lớp).
- `EditingService`, `CueChange`: lập và áp dụng thay đổi trên dòng phụ đề.
- `ValidationService`: kiểm tra 11 mã lỗi.
- `ExportService`: xuất tệp qua `ISubtitleWriter` (SRT, VTT, ASS).
- `ImportService` (v1.1): nhập SRT/VTT thành dòng `imported`.
- `VideoExportService`, `IHardsubRenderer` (v1.1): xuất MP4 có phụ đề in sẵn.
- `WaveformService`, `Waveform` (v1.1): đọc đỉnh sóng từ `cache/audio.wav`.
- `CueTimeline`: tìm dòng theo thời điểm bằng tìm kiếm nhị phân.
- `Services`: gói các dịch vụ cho giao diện.

**Miền (`app/domain`)**
- `Project`, `MediaFile`, `TranscriptionRun`, `SegmentationRules`: dự án, video, lần nhận dạng, quy tắc.
- `Segment`, `Word`: kết quả gốc của AI, bất biến.
- `Cue`: dòng phụ đề, đối tượng duy nhất người dùng sửa.
- `ValidationIssue`: một lỗi trên một dòng.
- `rules.rule_problems`, `build_rules` (v1.1): kiểm tra giá trị quy tắc trong Cài đặt.
- `search`: `SearchOptions`, `TextMatch`, `find_matches`, `replace_all_in_text` (v1.1): tìm/thay sau chuẩn hóa NFC.
- `AppError`, `OperationCancelled`: lỗi có thông điệp tiếng Việt; tín hiệu hủy.

**Hạ tầng (`app/infra`)**
- `FfprobeAdapter`, `FfmpegAdapter`: đọc thông tin video, trích âm thanh, in phụ đề vào video (`burn_subtitles`, v1.1).
- `waveform.read_peaks` (v1.1): đọc đỉnh sóng từ WAV bằng numpy.
- `IAsrEngine`, `FasterWhisperEngine`: nhận dạng giọng nói, tải mô hình.
- `IProjectRepository`, `SqliteProjectRepository`: lưu trữ dự án.
- `ISubtitleWriter`, `SrtWriter`, `VttWriter`, `AssWriter` (v1.1): ghi tệp phụ đề.
- `read_subtitle_file`, `parse_vtt` (v1.1), `parse_srt`: đọc tệp phụ đề để nhập.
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
| FR-05 | Hoàn thành | infra/asr/faster_whisper_engine.py | test_faster_whisper_engine.py | Chọn được mô hình, ngôn ngữ, tự phát hiện. v1.1: bật/tắt VAD ở Cài đặt (mặc định bật) |
| FR-06 | Hoàn thành | ui/workers.py | test_ui.py | Hủy có thể chờ khoảng 10 s với mô hình lớn (TC-07: 9,6 s ở v1.1) |
| FR-07 | Hoàn thành | services/segmentation.py | test_segmentation.py | |
| FR-08 | Hoàn thành | ui/playback_controller.py | test_playback.py | |
| FR-09 | Hoàn thành | domain/editing.py | test_editing.py | |
| FR-10 | Hoàn thành | services/editing_service.py | test_editing_service.py | |
| FR-11 | Hoàn thành | ui/commands.py | test_editing_controller.py | Lịch sử chỉ giữ trong phiên làm việc |
| FR-12 | Hoàn thành | services/segmentation.py | test_segmentation.py | Theo xác suất từng từ |
| FR-13 | Hoàn thành | services/validation.py | test_validation.py | |
| FR-14 | Hoàn thành | services/export_service.py | test_subtitle_writers.py | |
| FR-15 | Hoàn thành | infra/subtitles/ass_writer.py | test_ass_writer.py | v1.1. Một kiểu mặc định, chỉnh font/cỡ/màu/viền ở Cài đặt |
| FR-16 | Hoàn thành | infra/storage/sqlite_repository.py | test_sqlite_repository.py | |
| FR-17 | Hoàn thành | services/import_service.py | test_subtitle_import.py | v1.1. SRT/VTT, UTF-8 (có/không BOM), không phải UTF-8 thì đọc theo cp1258; tệp lỗi báo dòng lỗi đầu tiên, không nhập gì; hoàn tác được |
| FR-18 | Hoàn thành | domain/search.py | test_search.py | v1.1. Ctrl+F / Ctrl+H; phân biệt hoa thường, nguyên từ; Thay tất cả là một bước hoàn tác |
| FR-19 | Không làm | — | — | Có điểm mở rộng `IAsrEngine` |
| FR-20 | Hoàn thành | ui/dialogs/settings_dialog.py | test_ui.py, test_rules.py | v1.1. Hộp Cài đặt: thư mục mô hình, mô hình mặc định theo ngôn ngữ, VAD, giao diện, quy tắc phụ đề theo dự án, kiểu ASS |
| FR-21 | Hoàn thành | domain/vocabulary.py | test_vocabulary.py | |
| FR-22 | Hoàn thành | services/video_export_service.py | test_ffmpeg_adapter.py, test_services.py | v1.1. MP4 h264 + aac, chạy nền, hủy được, không để lại tệp dở |

Tổng v1.1: 21 Hoàn thành, 0 Một phần, 1 Không làm (FR-19, Could) trên 22 yêu cầu. v1.0: 15 Hoàn thành, 2 Một phần, 4 Không làm.
Không làm dịch phụ đề. Ánh xạ BR và mã lỗi: `REQUIREMENTS.md`, khớp docstring `services/validation.py`.

## 6. Số đo

CSV nằm ở `docs/measurements/`, ảnh ở `docs/screenshots/` (v1.1: `docs/screenshots/v1.1/`).

| Số đo | Giá trị | Nguồn |
|---|---|---|
| WER gộp tiếng Việt, 4 clip (small, medium, turbo) | 19,4% · 11,6% · 6,2% | `20261221_155348_v3-vi-r1.csv`, `20261221_155836_v3-vi-r2.csv` |
| CER gộp | 10,1% · 5,9% · 3,2% | như trên |
| RTF trung vị, chỉ nhận dạng (NFR-02) | 0,27 · 0,65 · 0,43 | như trên |
| Tiếng Anh, small | WER 4,8%, RTF 0,12 | `20261220_222713_en-baseline.csv` |
| WER không → có từ điển, clip bản tin | small 16,2% → 15,4%; turbo 7,7% → 9,2% | `20261220_224821_vi-baseline-ref2.csv`, `20261220_225101_vi-vocab-both-ref2.csv` |
| Ngắt dòng giữa từ ghép | 7 → 0 trên 27 dòng phụ đề hai dòng chữ | `scripts/compound_breaks.py`, devlog D1 |
| Lệch hiển thị phụ đề (NFR-03) | sớm 3–13 ms, trung bình 8,1 ms | devlog Vòng 2, C2 |
| Luồng giao diện khi nhận dạng (NFR-01) | v1.1: trung vị 0,6 ms, tối đa 2 ms, 174 lần đo (v1.0: ≤ 1 ms, 88 lần) | TC-06 |
| Luồng giao diện khi xuất video | tối đa 2 ms | TC-31 |
| Xuất video có phụ đề, clip 41 s 1080p60 | 7,8 s | TC-31 |
| Hủy nhận dạng với turbo | v1.0: 10,5 s, đo lại 10,2 s; v1.1: 9,6 s | TC-07 |
| Cửa sổ hiện sau khi mở .exe | v1.1: 0,63–0,79 s, trung vị 0,72 s (5 lần); v1.0: 0,66–1,10 s, trung vị 0,87 s | devlog |
| Dung lượng gói | v1.1: 852 MB, nén zip 332 MB (v1.0: 852 / 331 MB); chưa gồm mô hình | devlog |
| Sửa tay kết quả turbo, clip 41 s | 7 thao tác, 100 s; WER 7,7% → 1,5% | devlog Vòng 2 |
| Ca kiểm thử trên .exe | v1.1: 33 ca, 32 Đạt (3 ca sau khi sửa lỗi L11–L13), 1 Đạt có hạn chế (TC-07). v1.0: 24 ca, 23 Đạt, 1 Đạt có hạn chế | `docs/TEST_CASES.md` |

- **Thời gian làm phụ đề: chưa đo so sánh với làm thủ công.**
- Clip `vietnamese` với turbo: 7,7% ở Vòng 2, 6,9% ở Vòng 3, vì bản chép chuẩn đổi "knock-out" thành "nốc ao". Không so chéo hai bộ số.
- Lỗi đã biết: không còn lỗi mở. L10 (Ctrl+Z ở ô giờ) đã sửa ở v1.1; L11–L13 phát hiện và sửa khi chạy TC v1.1.
- v1.1 không đo lại WER/RTF: bộ nhận dạng, tham số mặc định và thuật toán phân đoạn không đổi.
- Ca kiểm thử chạy tự động trên `SubStudio.exe` thật, không phải người bấm tay.
- Tập thử 4 clip chỉ có 2 nội dung, đều là giọng đọc; clip ồn được trộn từ clip giọng Bắc. Chưa có hội thoại hay giọng miền Nam.
- Bản chép chuẩn của hai clip mới có vài chỗ nghi chưa đúng lời nói; giữ nguyên theo quyết định, không đo lại.
- Chưa thử .exe trên một máy Windows khác ngoài máy phát triển.
