# Báo cáo kết thúc Vòng 1 — SubStudio

Gửi: Claude (người lập kế hoạch 7 ngày và các prompt Vòng 1).
Thực hiện: Claude Code (Opus 5.5) trong VS Code, ngày 20/12/2026 (Ngày 1 — xong cả phần Ngày 2 của Vòng 1).
Trạng thái: **Vòng 1 xong cả 7 prompt.** Repo có 3 commit: `711d677` Vòng 1, `6ebc092` sửa .gitignore, và commit chứa chính báo cáo này.

---

## 1. Kết quả pytest

```
platform win32 -- Python 3.12.6, pytest-9.2.0
tests\test_architecture.py ....                                  (luật phụ thuộc 4 lớp, đọc import bằng AST)
tests\test_domain.py ....................
tests\test_faster_whisper_engine.py .................
tests\test_ffmpeg_adapter.py ...............
tests\test_ffprobe_adapter.py .................
tests\test_segmentation.py ......................................
tests\test_services.py ...............................
tests\test_sqlite_repository.py ...................
tests\test_subtitle_writers.py .............
tests\test_time_format.py .........................................................
tests\test_timeutil.py ...............
tests\test_ui.py ..................                               (offscreen, QThread thật, service giả)
====================== 264 passed, 1 deselected in 3.76s ======================
pytest -m slow  →  1 passed (faster-whisper tiny thật trên samples/english.mkv)
```
Đã kiểm tra trên một bản `git clone` sạch: 264 passed.

## 2. Cây thư mục (đã commit; ~3 100 dòng mã app, ~2 100 dòng test)

```
app/
  __main__.py, main.py          # python -m app; logging UTF-8 → %LOCALAPPDATA%\SubStudio\logs\substudio.log
  bootstrap.py                  # composition root: build_services(models_dir) — chỉ main.py và scripts import
  domain/   models.py (dataclass theo CLAUDE.md + StrEnum RunStatus/CueSource/Severity), errors.py (AppError,
            OperationCancelled), text.py (normalize_text NFC), timeutil.py (seconds_to_ms bằng Decimal)
  infra/
    media/      ffprobe_adapter.py, ffmpeg_adapter.py, _proc.py
    asr/        base.py (IAsrEngine Protocol, AsrInfo), faster_whisper_engine.py
    storage/    schema.sql, repository.py (IProjectRepository), sqlite_repository.py
    subtitles/  time_format.py, writer.py (ISubtitleWriter), srt_writer.py, vtt_writer.py, srt_parser.py
  services/ common.py (kiểu callback), container.py (Services), project_service.py, media_service.py,
            transcription_service.py, segmentation.py, export_service.py
  ui/       main_window.py, workers.py (TranscriptionWorker), formatting.py, recent_projects.py,
            models/cue_table_model.py, dialogs/new_project_dialog.py, dialogs/transcribe_dialog.py
scripts/run_pipeline.py         # CLI qua services: tạo/mở dự án → nhập → tạo phụ đề → xuất, in RTF + vi phạm trước/sau
tests/  conftest.py (thư mục có dấu + khoảng trắng; video sinh bằng ffmpeg lavfi), fakes.py, test_*.py
docs/devlog.md, docs/BAO_CAO_VONG1.md
CLAUDE.md (thêm mục "Quyết định đã chốt (Vòng 1)"), VONG1_HUONG_DAN.md, pyproject.toml, requirements.txt, .gitignore
```
Không commit: `samples/`, `models/` (mô hình AI), `.venv/`, `*.substudio/`.

## 3. Môi trường thực tế
Windows 11, i5-11400H (6 nhân/12 luồng), RAM 16 GB, chỉ CPU. Python 3.12.6 (venv cũ là 3.13 → đã cài 3.12 theo yêu cầu
CLAUDE.md). PySide6 6.12.1, faster-whisper 1.2.1 (ctranslate2 4.9.4, PyAV 19.1), numpy 2.5.5, pytest 9.2.0, FFmpeg 9.1.
Mô hình lưu ở `<repo>/models/` (tiny 75 MB, base 142 MB, small 464 MB; medium chưa tải).

## 4. Các quyết định đã chốt với người dùng (đã ghi vào CLAUDE.md)
1. Ngoại lệ mạng DUY NHẤT: tải mô hình lần đầu. Nạp `local_files_only=True` trước, chỉ tải khi chưa có.
2. `probe()` trả `has_audio=False`; MediaService mới báo lỗi tiếng Việt.
3. Một lần nhận dạng lưu trong MỘT giao dịch; hủy/lỗi → không lưu segment/cue dở dang, vẫn ghi dòng run cancelled/failed.
4. Nhận dạng lại: thay toàn bộ cue; segment/word các run cũ giữ nguyên. **Từ Vòng 2 (có cue manual) phải hỏi người dùng.**
5. `Cue.segment_id` = segment chứa từ ĐẦU TIÊN; DB có `id` riêng, `idx` chỉ là thứ tự (`Word.idx` đánh số trong segment).
6. Một dự án gắn cố định MỘT video (`media_file.project_id UNIQUE`), không cho thay; liên kết lại video: Vòng 3.
7. Thời điểm đồng hồ lưu int epoch ms.
8. Vòng 1: CPS chỉ hiển thị; STT theo `start_ms`.
9. Nạp mô hình → thanh tiến trình chế độ chờ; "Tự động" → `language=None`, lưu ngôn ngữ nhận diện được.
10. Tên hàm tiếng Anh (`_should_break` thay `nen_ngat`).
11. `run_pipeline.py` đã chuyển sang gọi services ở Prompt 6.
12. `samples/silent.mkv` CÓ luồng âm thanh (im lặng) → tạo thêm `samples/no_audio.mkv` (`-an`) để thử "video không âm thanh".
13. Mỗi package có `__init__.py`; cache mô hình là thuộc tính engine.
14. Thư mục mô hình: `<repo>/models/` (người dùng không muốn dùng ổ C); truyền qua hàm khởi tạo engine; UI lưu bằng QSettings.

## 5. Đã làm theo từng prompt (chỉ ghi điểm khác/thêm so với prompt)
- **P2:** `format_ass` làm tròn nửa lên bằng số nguyên `(ms+5)//10`; `parse_srt_time` chấp nhận `.` và phần lẻ 1–2 chữ số.
  Word/Segment `frozen=True` (bảo đảm quy ước 3); Cue không kiểm tra start<end trong hàm khởi tạo (việc của ValidationService).
- **P3:** ghi `audio.wav.part` rồi đổi tên; đọc `out_time_us` (`out_time_ms` của ffmpeg thực ra là µs); stderr đọc ở luồng riêng
  (tránh treo khi ống đầy); hủy/callback lỗi → terminate → kill sau 5 s, xóa tệp tạm.
- **P4:** `IAsrEngine` có thêm `load()`, `params()`, `is_downloaded()` (tách nạp mô hình để hiện chế độ chờ). **Lệch prompt:**
  không truyền đường dẫn audio cho faster-whisper mà tự đọc WAV 16 kHz bằng `wave`+numpy rồi truyền mảng float32 — vì
  faster-whisper 1.2.1 gọi `av.open(metadata_errors=...)` mà PyAV 19.1 đã bỏ (TypeError). Không phải hạ phiên bản thư viện.
- **P5:** thêm: khi ngắt "bắt buộc" (ký tự/thời lượng) lùi về dấu phẩy ở nửa sau cue; ngắt dòng chấm điểm (cân đối, dòng dưới
  dài hơn, ưu tiên sau dấu câu); dò lại `segment.text` để ghép token dính (`both` + `-European`). `count_violations()` chỉ để đo.
  Ưu tiên thời gian: không chồng lấn > min_gap > min_duration.
- **P6:** 6 bảng, CASCADE, CHECK (cue `end>start`; segment/word `end>=start` vì Whisper có từ 0 ms); `cue.run_id` (thêm, chỉ ở DB);
  SegmentationRules = 7 cột bảng project; `PRAGMA user_version`; run còn `running` khi mở dự án (app bị tắt ngang) → `failed`;
  kết nối `check_same_thread=False` + RLock. TranscriptionService trả `timings_ms` cho phép đo.
- **P7:** đủ yêu cầu (menu Tệp, Nhập video, hộp thoại model/ngôn ngữ, QThread + tiến trình + Hủy, bảng chỉ xem, needs_review tô
  vàng, QMessageBox tiếng Việt, dự án gần đây QSettings). Thêm: menu Cài đặt → Thư mục mô hình; hộp thoại ghi mô hình "đã có
  trên máy"/"chưa tải ~MB"; đóng cửa sổ khi đang chạy → hỏi, hủy, tự đóng khi worker dừng; lớp UI không import infra/bootstrap
  (đã đưa vào test kiến trúc). Mọi thao tác chia `*_dialog()` / hàm thực hiện nhận tham số để test không mở hộp thoại.

## 6. Số đo (đủ cho mục "RTF tiny/base/small" của checklist)
RTF = thời gian nhận dạng / thời lượng audio (int8, beam 5, VAD):

| Mô hình | english 25 s (en) | vietnamese 41 s (vi) | silent 90 s (auto) |
| --- | --- | --- | --- |
| tiny  | 0,028 | 0,078 | 0,006 (0 segment) |
| base  | 0,066 | 0,126 | 0,009 (0 segment) |
| small | 0,116 | 0,305 | 0,021 (0 segment) |

- Qua services (small, vietnamese): tách 125 ms, nạp mô hình 1,65 s, nhận dạng 11,65 s, phân đoạn 1 ms, lưu 4 ms; lần 2 dùng
  cache audio (tách 0 ms). Qua giao diện (tiny): 6,0 s, RTF 0,15. Tách âm thanh 25–90 s chỉ 0,12–0,20 s.
- Cue vi phạm quy tắc (không tính CPS), small: trước phân đoạn (dùng thẳng segment AI) → sau: vietnamese 6/6 (100 %) → 0/11 (0 %);
  english 3/3 (100 %) → 0/5 (0 %). Trước đó chủ yếu dòng > 42 ký tự và segment > 7 s (base có segment 16,3 s).
- CPS > 17: 6/11 cue tiếng Việt (giọng đọc tin nhanh). needs_review (từ p<0,5): 4/11 (vi), 2/5 (en).
- project.db 76 KB (2 run, 12 segment, 260 word, 11 cue); audio.wav 1,3 MB cho 41 s.

## 7. Kiểm tra tay của người dùng (VLC)
SRT/VTT hiển thị đúng dấu tiếng Việt, đúng thời gian; silent → không có phụ đề. Lỗi còn lại đều là lỗi NHẬN DẠNG của
mô hình small (không phải phân đoạn/xuất): "Sự cố xảy ra"→"Tự cố giải ra", "khiến"→"kiến", "xuống thảm"→"rung thảm",
"tung thêm 8 đòn"→"tùng thêm 8 đoàn", "trọng tài"→"trọng cài", "biên bản"→"bên bảng", "anh"→"ánh",
"tụ máu dưới màng"→"tụi máu giới màng", "khẩn cấp"→"khẳng cấp", "xấu đi"→"sống đi", "buộc các"→"bộ các", "lần 2"→"đần 2",
(+ "Rizin"→"Rijin", "võ đài"→"vô đài"); tiếng Anh "a broad European"→"the both-European". Đã ghi vào devlog (cho phần hạn chế).

## 8. Checklist Vòng 1
- [x] pytest xanh, có test time_format, ffprobe, segmentation, srt/vtt, repository (+ services, UI, kiến trúc)
- [x] Tệp giả mạo / video không âm thanh → lỗi tiếng Việt, không crash (test + chạy thật với `no_audio.mkv`)
- [x] Tạo phụ đề cho 3 clip; hủy giữa chừng hoạt động (test UI với QThread thật + CLI). *Người dùng chưa thử bằng tay trên GUI.*
- [x] Đóng app, mở lại dự án → phụ đề còn nguyên (test UI + test service)
- [x] SRT/VTT mở đúng trên VLC (người dùng kiểm tra)
- [x] RTF tiny/base/small vào devlog
- [x] Commit Git
- [ ] **Còn lại (người dùng làm tay):** chạy `.venv\Scripts\python -m app`, kéo cửa sổ/bấm menu khi đang nhận dạng, chụp ảnh
  báo cáo (hộp thoại cấu hình, thanh tiến trình, bảng phụ đề — cùng một clip).

## 9. Hạn chế đã biết / vấn đề còn vướng
1. **Chất lượng nhận dạng tiếng Việt** (mục 7) là giới hạn lớn nhất. Cách cải thiện không cần huấn luyện (hợp CLAUDE.md):
   mô hình medium (~1,5 GB, chậm ~3×), `initial_prompt`/hotwords chứa tên riêng. Cần quyết định có đưa vào Vòng 3 không.
2. **WER (Vòng 3)** cần bản chép chuẩn từng chữ của các clip. Người dùng sẵn sàng gõ ngay khi được yêu cầu — hãy báo
   thời điểm và định dạng (đề xuất: `samples/<clip>.ref.txt`, UTF-8, một đoạn văn, giữ dấu câu).
3. Phân đoạn: từ cuối câu có thể bị đẩy sang đầu cue sau ("…ở tỉnh | Chiba. Theo Rijin…"); tiếng Việt có thể bị ngắt dòng
   giữa từ ghép ("đối | thủ") vì chưa tách từ; cue < 833 ms vẫn có thể còn khi cue sau bắt đầu quá sớm (đã kéo dài hết mức).
4. Nhập video thất bại (vd. không âm thanh) sau khi đã tạo dự án → dự án rỗng vẫn tồn tại (có thể nhập video khác vào đó).
5. Vòng 2 cần quyết định: nhận dạng lại khi đã có cue `manual` (quyết định 4 chỉ nói "phải hỏi") — thay hết / giữ cue manual /
   tạo bản mới? Hiện `cue.run_id` đã có để phân biệt.
6. Vòng 2 (trình phát): chưa thử QMediaPlayer với mkv h264 1080p60 của mẫu. Đã có sẵn `QSettings`, bảng, service để nối.
7. Vòng 3 (PyInstaller): phải đóng gói `app/infra/storage/schema.sql` (đọc qua `Path(__file__)`); `DEFAULT_MODELS_DIR` hiện
   tính từ vị trí mã nguồn — cần đổi khi chạy dạng .exe; ffmpeg/ffprobe đang lấy từ PATH (winget).
8. huggingface_hub cảnh báo "unauthenticated requests" khi tải mô hình — vô hại; symlink không dùng được trên Windows thường
   nên tệp mô hình được chép (đã lọc cảnh báo).

## 10. Đoạn mã nên trích cho báo cáo
- Vòng lặp kiểm tra hủy: `app/infra/asr/faster_whisper_engine.py` → `FasterWhisperEngine.transcribe` (vòng `for raw in raw_segments`)
  và `app/ui/workers.py` → `TranscriptionWorker.run`.
- Hàm "nên ngắt": `app/services/segmentation.py` → `_should_break`.
- `format_srt`: `app/infra/subtitles/time_format.py`.

---

## Phụ lục: nội dung docs/devlog.md

# Nhật ký phát triển — SubStudio

## 2026-12-20 — Vòng 1, Prompt 1–2

- Lập kế hoạch Vòng 1; chốt 13 quyết định (ghi vào CLAUDE.md, mục "Quyết định đã chốt (Vòng 1)"). Đáng chú ý:
  ngoại lệ mạng duy nhất là tải mô hình lần đầu; mỗi dự án gắn cố định một video; hủy/lỗi không lưu kết quả dở dang
  nhưng vẫn ghi dòng `transcription_run`; thời điểm lưu epoch ms.
- Môi trường: venv cũ là Python 3.13 (trái yêu cầu 3.11/3.12) → cài Python 3.12.6 (winget, phạm vi user), tạo lại venv.
  Phiên bản: PySide6 6.12.1, faster-whisper 1.2.1, pytest 9.2.0, FFmpeg 9.1 (Gyan). Cố định trong requirements.txt.
- Tạo khung 4 lớp; domain dùng dataclass + `StrEnum` (RunStatus, CueSource, Severity) để lưu thẳng chuỗi vào SQLite.
  Word/Segment `frozen=True` để bảo đảm kết quả gốc của AI không bị sửa (quy ước 3); Cue để mutable, không kiểm tra
  start/end trong hàm khởi tạo vì phát hiện cue sai là việc của ValidationService.
- `time_format`: ASS làm tròn nửa lên bằng số học nguyên `(ms + 5) // 10` (tránh sai số float và round kiểu ngân hàng
  của Python); `parse_srt_time` chấp nhận `.` và phần lẻ 1–2 chữ số để đọc được SRT không chuẩn.
- Thêm test kiến trúc (đọc import bằng AST) chặn domain import Qt/sqlite/subprocess và services import Qt.
  Kết quả: 80 test xanh trong 0,13 s; marker `slow` mặc định bị bỏ qua (`pytest -m slow` để chạy riêng).

## 2026-12-20 — Vòng 1, Prompt 3 (media: ffprobe + ffmpeg)

- `FfprobeAdapter.probe()` → `MediaFile`; phần phân tích JSON tách thành hàm thuần `parse_probe_json` để test không cần
  ffprobe (bỏ qua ảnh bìa `attached_pic`, fps `0/0` → None, thời lượng lấy từ format rồi mới tới stream).
  Video không có âm thanh trả `has_audio=False` (quyết định 2). Thêm `domain/timeutil.seconds_to_ms` dùng Decimal
  (1.0005 s → 1001 ms; nhân float trực tiếp cho 1000).
- `FfmpegAdapter.extract_audio()`: WAV 16 kHz mono pcm_s16le, ghi ra `<dst>.part` rồi đổi tên (không bao giờ để lại
  `audio.wav` dở dang); tiến trình đọc `out_time_us` từ `-progress pipe:1` (bẫy: `out_time_ms` thực ra là micro-giây);
  stderr đọc ở luồng riêng để ống dẫn không đầy làm ffmpeg treo; hủy/callback lỗi → terminate (5 s) → kill, xóa tệp tạm,
  ném `OperationCancelled` (không phải AppError, giao diện không hiện hộp thoại lỗi).
- Số đo (máy dev, 3 mẫu 1080p60 h264/aac): tách âm thanh 25 s → 0,12 s; 41 s → 0,13 s; 90 s → 0,16 s. Bước này không
  phải nút thắt, nhận dạng mới là bước chậm. Đã tạo `samples/no_audio.mkv` (`-an -c:v copy`) để kiểm tra tay.
- Lỗi gặp phải: in tiếng Việt ra console Windows (cp1252) → `UnicodeEncodeError`. Không phải lỗi adapter, nhưng
  ở Prompt 7 phải cấu hình logging ghi tệp UTF-8. 127 test xanh trong 2,6 s (47 test mới, 13 test `integration` dùng
  video sinh bằng lavfi trong thư mục có dấu + khoảng trắng).

## 2026-12-20 — Vòng 1, Prompt 4 (nhận dạng faster-whisper)

- `IAsrEngine` (Protocol, `infra/asr/base.py`) tách `load(model)` khỏi `transcribe(...)` để lớp trên hiện được
  "Đang nạp mô hình…" (không hủy được) rồi mới tới tiến trình % (quyết định 9). `FasterWhisperEngine` cache mô hình trong
  `self._models`, nhận `models_dir` qua hàm khởi tạo (quyết định 14: `./models/`, không dùng ổ C). Nạp `local_files_only=True`
  trước, chỉ tải khi chưa có → các lần sau không gọi mạng (nạp lại: tiny 0,75 s, base 0,9 s, small 1,6 s).
- Lỗi gặp phải: faster-whisper 1.2.1 gọi `av.open(metadata_errors=...)` nhưng PyAV 19.1 đã bỏ tham số → TypeError.
  Cách sửa: tự đọc WAV 16 kHz mono (đã do ffmpeg tạo) bằng `wave` + numpy và truyền mảng float32 cho mô hình → không phụ
  thuộc khâu giải mã PyAV, không phải hạ phiên bản thư viện. Cảnh báo symlink của huggingface_hub (Windows không bật
  Developer Mode) được lọc; hệ quả là tệp được chép thay vì symlink, dung lượng: tiny 75 MB, base 142 MB, small 464 MB.
- Hủy: kiểm tra `should_cancel` trước khi bắt đầu và sau mỗi segment; khi hủy đóng generator ngay (`close()`).
  Engine chỉ ném `OperationCancelled`; việc bỏ kết quả dở dang và ghi run `cancelled` là của service (Prompt 6).
- Số đo RTF (chỉ nhận dạng / thời lượng), i5-11400H 6 nhân/12 luồng, RAM 16 GB, int8, beam 5, VAD:

  | Mô hình | english 25 s (en) | vietnamese 41 s (vi) | silent 90 s (auto) |
  | --- | --- | --- | --- |
  | tiny  | 0,028 | 0,078 | 0,006 (0 segment) |
  | base  | 0,066 | 0,126 | 0,009 (0 segment) |
  | small | 0,116 | 0,305 | 0,021 (0 segment) |

  Nhận xét: tiếng Việt chậm hơn tiếng Anh ~2,5–3 lần (nhiều token hơn trên mỗi giây). Chất lượng tiếng Việt tăng rõ theo
  mô hình (tiny: "Seki Hara xuống sản… đập mạnh dung thảm"; small: "Hamada quật Sekihara xuống sàn… đập mạnh rung thảm").
  VAD loại hết đoạn im lặng (0 segment) nhưng nhận diện ngôn ngữ trên im lặng không đáng tin (en, p = 0,27–0,60).
  Mô hình base sinh một segment dài 16,3 s (> max_duration 7 s) → khẳng định Prompt 5 phải chia lại theo word timestamps.
- Lần đầu tải: base 17,7 s, small 51,3 s (gồm cả tải). 144 test xanh (1,7 s) + 1 test `slow` (mô hình tiny thật).

## 2026-12-20 — Vòng 1, Prompt 5 (phân đoạn + SRT/VTT)

- `services/segmentation.build_cues`: tham lam theo word timestamps; `_should_break` ("hàm nên ngắt") xét 4 điều kiện
  theo thứ tự: không xếp vừa 2×42 (đếm dòng bằng xếp tham lam, nên bước ngắt dòng luôn tìm được cách chia hợp lệ),
  lặng ≥ 500 ms, quá 7 s, hết câu và đã ≥ 833 ms. Thêm: khi ngắt "bắt buộc" (ký tự/thời lượng) mà nửa sau nhóm có dấu
  phẩy thì lùi về ngắt sau dấu phẩy. Ngắt dòng: chấm điểm mọi điểm chia (lệch độ dài, +4 nếu dòng trên dài hơn,
  −12 nếu ngắt sau dấu câu). Thời gian: ưu tiên không chồng lấn > giữ min_gap > kéo dài tới min_duration.
- Lỗi gặp phải: (1) "both -European" — Word đã chuẩn hóa mất dấu cách đầu nên không biết từ nào viết dính; sửa bằng cách
  dò lại vị trí từ trong `segment.text` và gộp phần dính thành một đơn vị (không bao giờ bị ngắt giữa). (2) Điểm thưởng
  dấu câu −6 thua ưu tiên cân đối → cắt "Cold | War,"; tăng lên −12. (3) Bộ đọc SRT hỏng khi có ≥ 2 dòng trống liền nhau.
- Số đo (mô hình small): cue vi phạm quy tắc (không tính CPS) trước → sau phân đoạn: vietnamese 6/6 (100%) → 0/11 (0%);
  english 3/3 (100%) → 0/5 (0%). Trước đó vi phạm chủ yếu là dòng > 42 ký tự và segment > 7 s. Phân đoạn mất < 1 ms.
  CPS > 17: 6/11 cue tiếng Việt (giọng đọc tin nhanh) — chỉ hiển thị ở Vòng 1 (quyết định 8). Cần xem lại: 4/11 và 2/5.
- Hạn chế đã biết (để Vòng 3): từ cuối câu có thể bị đẩy sang đầu cue sau khi cue trước đã đầy ("…ở tỉnh | Chiba. Theo
  Rijin…"); tiếng Việt có thể bị ngắt dòng giữa từ ghép ("đối | thủ") vì chưa tách từ. Cue quá ngắn vẫn có thể còn
  khi cue sau bắt đầu quá sớm (đã kéo dài hết mức). SRT/VTT: UTF-8 không BOM, LF, ghi qua tệp `.part`; VTT thoát `& < >`.
  195 test xanh (1,7 s), gồm test bất biến trên 5 bộ dữ liệu ngẫu nhiên có seed và test ghi-rồi-đọc SRT giống từng byte.
- Kiểm tra tay trên VLC (người dùng): SRT/VTT hiển thị đúng dấu tiếng Việt, đúng thời gian; silent → không có phụ đề.
  Lỗi còn lại đều là lỗi NHẬN DẠNG của mô hình small (không phải phân đoạn/xuất tệp), tiếng Việt 41 s có ≥ 16 từ sai:
  "Sự cố xảy ra"→"Tự cố giải ra", "khiến"→"kiến", "xuống thảm"→"rung thảm", "tung… đòn"→"tùng… đoàn",
  "trọng tài"→"trọng cài", "biên bản"→"bên bảng", "anh"→"ánh", "tụ máu dưới màng"→"tụi máu giới màng",
  "khẩn cấp"→"khẳng cấp", "xấu đi"→"sống đi", "buộc các"→"bộ các", "lần 2"→"đần 2" (+ "Rizin"→"Rijin", "võ đài"→"vô đài");
  tiếng Anh: "a broad European"→"the both-European". Lỗi đồng âm/gần âm và tên riêng → dữ liệu cho phần hạn chế
  và phép đo WER ở Vòng 3 (cần bản chép chuẩn của clip làm tham chiếu).

## 2026-12-20 — Vòng 1, Prompt 6 (SQLite + services)

- `schema.sql`: 6 bảng project, media_file (`project_id UNIQUE` — một dự án một video), transcription_run, segment, word,
  cue; khóa ngoại + `ON DELETE CASCADE`; CHECK `cue.end_ms > start_ms` (segment/word dùng `>=` vì Whisper có từ 0 ms),
  CHECK giá trị status/source; phiên bản lược đồ ở `PRAGMA user_version` (= 1). `cue` có thêm `run_id` để biết cue sinh
  từ lần chạy nào. SegmentationRules lưu thành 7 cột của bảng project (rõ ràng hơn JSON khi vẽ sơ đồ dữ liệu Chương 4).
- `SqliteProjectRepository`: giao dịch tường minh (`BEGIN IMMEDIATE`/`COMMIT`/`ROLLBACK`); `start_run` ghi ngay dòng
  `running`; `complete_run` trong MỘT giao dịch cập nhật run → thêm segment/word → đổi `Cue.segment_id` từ `Segment.idx`
  sang id CSDL → thay toàn bộ cue; `finish_run` cho cancelled/failed. Mở dự án: run còn `running` (app bị tắt ngang) →
  `failed`. `check_same_thread=False` + `RLock` để worker QThread (Prompt 7) dùng chung kết nối.
- Services: ProjectService (thư mục dự án, cache/, exports/), MediaService (nhập video một lần, chặn video không âm thanh,
  kiểm tra video gốc còn và chưa đổi kích thước/mtime, cache `audio.wav`), TranscriptionService (điều phối + tiến trình
  chung: tách 0–5 %, nạp mô hình = None/chế độ chờ, nhận dạng 5–100 %; hủy/lỗi → run cancelled/failed, dữ liệu cũ nguyên
  vẹn; trả `timings_ms` cho phép đo), ExportService (mặc định `exports/<tên video>.srt|vtt`, tên tệp an toàn cho Windows).
  `app/bootstrap.py` là nơi lắp ráp infra thật; `run_pipeline.py` giờ chỉ gọi services (quyết định 11).
- Số đo (small, vietnamese 41 s, qua services): lần 1 tách 125 ms, nạp 1,65 s, nhận dạng 11,65 s, phân đoạn 1 ms, lưu 4 ms,
  RTF toàn bộ 0,325; lần 2 (mở lại dự án) tách 0 ms nhờ cache, RTF toàn bộ 0,316. project.db 76 KB (2 run, 12 segment,
  260 word, 11 cue); audio.wav 1,3 MB. 245 test xanh (2,9 s): 20 test kho dữ liệu (rollback, cascade, CHECK, run sót,
  phiên bản lược đồ, dùng từ luồng khác), 31 test service với infra giả (hủy giữ dữ liệu cũ, mở lại dự án còn nguyên cue).

## 2026-12-20 — Vòng 1, Prompt 7 (giao diện tối thiểu) — KẾT THÚC VÒNG 1

- MainWindow: menu Tệp (Dự án mới, Mở dự án, Mở gần đây, Xuất SRT/VTT, Thoát) + Cài đặt (Thư mục mô hình); nút Nhập video
  (hiện thời lượng/độ phân giải/fps/codec; tự tắt sau khi nhập — mỗi dự án một video) và Tạo phụ đề (hộp thoại chọn
  mô hình — ghi rõ "đã có trên máy"/"chưa tải, cần Internet ~MB" — và ngôn ngữ Tự động/Việt/Anh). Bảng QTableView +
  CueTableModel (STT, Bắt đầu, Kết thúc, Thời lượng, CPS, Nội dung), dòng needs_review tô vàng + tooltip. Dự án gần đây,
  mô hình/ngôn ngữ chọn lần trước, thư mục mô hình lưu bằng QSettings. Lỗi hiện bằng QMessageBox tiếng Việt (chi tiết kỹ
  thuật ở "Show Details" và trong log).
- Chạy nền: `TranscriptionWorker` (QObject) chuyển sang QThread; tiến trình/kết quả về luồng giao diện qua Signal; hủy
  bằng `threading.Event` mà service kiểm tra sau mỗi segment; nạp mô hình → thanh tiến trình chế độ chờ. Đóng cửa sổ khi
  đang chạy: hỏi xác nhận → hủy → tự đóng khi worker dừng (không giết luồng ngang).
- Quyết định kiến trúc: tách `Services` sang `services/container.py`, MainWindow nhận `services_factory` + thư mục mô hình
  mặc định qua tham số → lớp UI không import infra hay `bootstrap`; thêm luật này vào test kiến trúc (AST). Mọi thao tác
  chia hai tầng `*_dialog()` (hỏi người dùng) / hàm thực hiện nhận tham số → test giao diện không phải mở hộp thoại.
  Log ghi tệp UTF-8 xoay vòng tại `%LOCALAPPDATA%\SubStudio\logs\substudio.log` (sửa vấn đề cp1252 ghi ở Prompt 3).
- Lỗi gặp phải: `resizeRowsToContents` tính chiều cao dòng khi cột Nội dung chưa có độ rộng thật → dòng cao bất thường;
  sửa bằng chiều cao cố định đủ 2 dòng (cue tối đa max_lines = 2).
- Số đo: chạy thật qua giao diện (offscreen, QThread + faster-whisper tiny, vietnamese 41 s): 6,0 s, RTF 0,15, 10 cue.
  264 test xanh (3,8 s) + 1 test slow; 18 test giao diện offscreen, gồm test giao diện KHÔNG ĐƠ (QTimer của luồng giao diện
  vẫn chạy ≥ 10 lần trong khi đang nhận dạng) và hủy giữa chừng giữ nguyên phụ đề cũ.
