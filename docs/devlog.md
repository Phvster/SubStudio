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

## 2026-12-20 — Vòng 2, A1 + B1–B3 (công cụ đo, sửa lỗi Vòng 1)

- A1: `services/evaluation.py` — `normalize_for_wer` (NFC, chữ thường, bỏ dấu câu/ký hiệu Unicode P*/S*), `wer`/`cer`
  trả S/D/I/N, Levenshtein tự viết (DP hai hàng + truy vết để liệt kê lỗi từng từ); 33 test, gồm ví dụ tính tay
  "Sự cố xảy ra khi hiệp ba" ↔ "Tự cố giải ra khi hiệp": S=2, D=1, N=7 → WER 3/7. `scripts/measure.py` chạy nhiều mô hình
  × nhiều clip có `<tên>.ref.txt`, ghi CSV vào `docs/measurements/` và bản hypothesis + danh sách lỗi vào `hyp/`.
  Engine mở rộng: `KNOWN_MODELS` thêm large-v3/large-v3-turbo (đã kiểm tra bảng tên trong mã nguồn faster-whisper 1.2.1:
  turbo → mobiuslabsgmbh/faster-whisper-large-v3-turbo), nạp thư mục mô hình đã chuyển đổi cục bộ, truyền
  `initial_prompt`/`hotwords` và ghi vào `params`.
- B3 (chống mồ côi khi ngắt bắt buộc): thay "cắt ở dấu phẩy gần nhất" bằng chấm điểm mọi điểm cắt (sau dấu câu −10/−6,
  trước liên từ/giới từ −3, phạt +8 nếu để lại đuôi ≤ 2 từ trước dấu chấm, phần đầu ≥ 40% ký tự). Test dùng thời gian từ
  THẬT của lần chạy 2 (vietnamese/small) — 3 test thất bại trên thuật toán cũ. Đo trên clip thật: 11→12 cue, vi phạm 0→0,
  cue < 1 s 1→0, cue ngắn nhất 833→1280 ms, "Chiba." và "phẫu thuật" không còn bị tách sang cue sau. Còn lại cho Vòng 3:
  ngắt dòng có thể tách từ ghép ("trung | tâm").
- B1: bảng thêm cột ⚠; dòng cần xem lại đặt CẢ nền vàng lẫn chữ tối cố định (tương phản ≥ 7:1, test tính tỉ lệ WCAG —
  lỗi Vòng 1 là chữ trắng của giao diện tối trên nền vàng, tỉ lệ < 1,5); thời gian "HH:MM:SS,mmm", độ rộng cột tính bằng
  fontMetrics của chuỗi mẫu; CPS 1 chữ số thập phân, đỏ khi > max_cps của dự án. Đã chụp kiểm tra bảng màu sáng/tối (Fusion).
- B2: hộp thoại Dự án mới bắt buộc chọn video (tên mặc định = tên tệp); `MediaService.probe_for_import` chạy TRƯỚC khi tạo
  thư mục; `SqliteProjectRepository.create(..., media)` ghi dự án + video trong MỘT giao dịch; lỗi giữa chừng xóa thư mục
  vừa tạo (thư mục có sẵn giữ nguyên nội dung). Nút "Nhập video…" chỉ hiện với dự án cũ chưa có video. Kiểm tra thật:
  `run_pipeline.py samples/no_audio.mkv` báo lỗi tiếng Việt và không sinh `no_audio.substudio`. 317 test xanh.

## 2026-12-20 — Vòng 2, A3 (từ điển dự án) — phần code; chờ bản chép chuẩn để đo WER

- Lược đồ v2: bảng mới `vocabulary_term(project_id, position, term)` (không đổi dataclass `Project` vì tên trường phải khớp
  báo cáo). `migrations.py`: mỗi bước vN→vN+1 một giao dịch (DDL + `PRAGMA user_version` cùng ROLLBACK được — có test),
  sao lưu `project.db.v1.bak` bằng API backup trước khi nâng; test so sánh lược đồ sau migration == lược đồ tạo mới.
  Đã nâng thật `samples/vietnamese.substudio` (11 cue, 2 run còn nguyên). Menu Dự án → Từ điển dự án… (mỗi mục một dòng).
- Đọc mã nguồn faster-whisper 1.2.1: `hotwords` được chèn vào prompt của MỌI cửa sổ 30 s (cắt ở 224 token);
  `initial_prompt` chỉ đứng đầu ngữ cảnh văn bản trước, bị đẩy ra ở các cửa sổ sau và bị bỏ khi phải tăng nhiệt độ.
  → Mặc định truyền CẢ HAI (`HintMode.BOTH`), giới hạn chuỗi gợi ý 400 ký tự; ghi `initial_prompt`, `hotwords`,
  `vocabulary_mode`, `vocabulary_terms` vào `transcription_run.params`.
- Thử định tính (small, vietnamese 41 s, từ điển "Rizin, Sekihara, Hamada, Akira Shibata, Chiba"): không từ điển
  "Rijin" ×2 → cả 3 chế độ prompt/hotwords/both đều ra "Rizin" ×2; các tên khác vốn đã đúng. Thời gian 11,4 → 11,9–12,1 s
  (+5%). Các từ thường khác thay đổi ngẫu nhiên giữa các chế độ (vd. "anh mất ý thức" ↔ "anh quận ý thức") → chọn chế độ
  phải dựa trên WER đo bằng bản chép chuẩn (đang chờ `samples/vietnamese.ref.txt`).

## 2026-12-20 — Vòng 2, C1 (kế hoạch) + C2 (trình phát, phụ đề chồng video, đồng bộ)

- C1: `docs/KE_HOACH_PHAN_C.md`. QMediaPlayer (backend FFmpeg, PySide6 6.12.1) phát được cả 4 tệp samples/*.mkv h264
  1080p60: nạp 52–73 ms, giải mã ~57–60 fps, tua 21–22 ms → không cần libVLC. Người dùng chốt Q1–Q4 theo đề xuất
  (cột `edited_at`; ⚠ tự tắt khi sửa chữ + nút; Space/Ctrl+Space; lưu khi Ctrl+Enter và khi chuyển dòng) — ghi CLAUDE.md.
- C2: `CueTimeline` (services, thuần: bisect + mảng max(end) tiền tố để vẫn đúng khi cue chồng lấn — test so với quét
  tuyến tính trên 200 cue ngẫu nhiên); `VideoPanel` (QGraphicsVideoItem + khung chữ nền mờ, cỡ chữ 5% chiều cao video);
  `PlaybackController` (không import infra) đồng bộ hai chiều trình phát ↔ bảng, có cờ chặn vòng lặp chọn dòng → tua;
  "Lặp dòng"; phím Space/Ctrl+Space/←/→/Shift+←/→; bố cục QSplitter lưu bằng QSettings.
- Quyết định: đồng bộ theo thời điểm KHUNG HÌNH (`videoSink().videoFrameChanged`), không theo `positionChanged` (chỉ ~20 Hz).
  Tra cue theo mốc CUỐI của khung (end − 1 ms) để cue hiện trên đúng khung chứa start_ms.
- Lỗi gặp khi chụp màn hình kiểm tra: (1) chưa bấm phát thì tua không vẽ khung (StoppedState) → vừa nạp xong chuyển sang
  PausedState; (2) tra theo mốc đầu khung → tua tới start_ms của cue lại rơi vào khung bắt đầu sớm hơn 7 ms → không hiện
  phụ đề; (3) `QTextDocument.adjustSize()` làm khung chữ hẹp, mỗi dòng 42 ký tự bị gãy đôi. Đều đã sửa, có test hồi quy.
- Số đo NFR-03 (vietnamese.mkv 1080p60, 11 cue, phát hết 41 s): phụ đề hiện trên khung chứa start_ms — khung đó bắt đầu
  sớm hơn start_ms 3–13 ms (TB 8,1 ms, < 1 khung 16,7 ms); nếu theo `positionChanged`: TRỄ TB 25,6 ms, tối đa 49–60 ms.
  Nhận 2 477 khung/41,3 s = 60,0 fps. Bấm dòng khi đang dừng → khung mới sau 30–156 ms (TB 87 ms; phụ thuộc khoảng cách
  tới keyframe h264). 375 test xanh.

## 2026-12-20 — Vòng 2, C3 (lệnh biên tập + hoàn tác) + C4 (khung sửa dòng)

- Lược đồ v3: `cue.edited_at` + bảng `edit_log`; migration v2→v3 (ALTER TABLE) có sao lưu. Test so sánh lược đồ đổi sang
  so THEO NGHĨA (cột, khóa ngoại, chỉ mục, CHECK) vì `ALTER TABLE ADD COLUMN` lưu câu SQL khác `CREATE TABLE`.
- Thiết kế: mỗi thao tác = `CueChange(before, after)` (ảnh chụp cue). `EditingService.apply` làm/hoàn tác bằng
  `repo.apply_cue_changes` trong MỘT giao dịch + một dòng `edit_log`; cue mới được cấp id ở lần làm đầu, làm lại dùng đúng id
  đó; `run_id` suy từ `segment_id` khi chèn lại cue đã xóa. Logic thuần ở `domain/editing.py` (tách theo mốc từ AI nếu số từ
  khớp, không thì theo tỷ lệ ký tự; gộp ngắt dòng lại bằng `wrap_lines`). QUndoCommand chỉ giữ CueChange; lần làm đầu chạy
  TRƯỚC `push` để lỗi CSDL không để lại lệnh hỏng; ±100 ms liên tiếp cùng dòng gộp một bước (`mergeWith`).
- C4: `CueEditorPanel` (đếm ký tự từng dòng + CPS, đỏ khi vượt; chặn start ≥ end ngay khi nhập), `[`/`]`, Ctrl+T, Ctrl+M,
  Ctrl+Enter, Dịch thời gian… (tất cả hoặc các dòng chọn), cảnh báo nhận dạng lại khi có cue đã sửa + xuất SRT dự phòng
  `exports/<tên>_truoc-nhan-dang-lai_<thời điểm>.srt` (mặc định bật). `scripts/edit_stats.py` tính thời gian sửa từ edit_log.
- Lỗi gặp phải: (1) EditController giữ `self._show_error` ĐÃ BIND trước khi test thay hàm → test mở QMessageBox thật và
  treo; sửa bằng lambda gọi trễ. (2) Tín hiệu QUndoStack nối lambda → gọi vào MainWindow đã hủy khi đóng; nối vào phương thức.
  (3) Sau hoàn tác khung sửa vẫn giữ chữ cũ: phải phân biệt "người dùng đang gõ" với "chữ nạp từ CSDL" (cờ `_typed`).
  (4) Bố cục splitter lưu từ bản trước (chưa có khung sửa) làm khung sửa cao 0 → khôi phục mặc định khi có khung = 0.
- Test: 8 lệnh × (làm → hoàn tác → làm lại → hoàn tác → làm lại) qua QUndoStack với SQLite thật; chuỗi 4 lệnh hoàn tác hết;
  lỗi khi hoàn tác → rollback + xóa lịch sử; phím Space gõ được trong ô chữ còn Ctrl+Space phát/dừng (QTest). 454 test xanh.

## 2026-12-20 — Vòng 2, A2 (chuẩn bị) — RTF 3 mô hình; chờ bản chép chuẩn để đo WER

- Tải medium (1,5 GB, 181 s) và large-v3-turbo (1,6 GB, 157 s; repo mobiuslabsgmbh theo bảng tên trong mã faster-whisper)
  vào `models/`. RTF clip vietnamese 41,3 s (i5-11400H, int8, language=vi): small 13,6 s → 0,33 · medium 33,5 s → 0,81 ·
  large-v3-turbo 21,8 s → 0,53 (nạp 2–4 s). Cả ba đạt RTF ≤ 1.
- Định tính: turbo đúng nhiều chỗ small/medium sai ("xảy ra", "8 đòn", "đập mạnh xuống thảm", "Rizin" không cần từ điển);
  medium sửa "xảy ra", "khiến", "nốc ao" nhưng ra "Ryujin". Turbo chỉ trả 2 segment rất dài (phân đoạn vẫn dựa vào mốc từng
  từ nên không ảnh hưởng). Chưa chốt mặc định: cần WER/CER từ `samples/vietnamese.ref.txt`.
- PhoWhisper (vinai/PhoWhisper-small): giấy phép BSD-3-Clause, yêu cầu trích dẫn bài ICLR 2024 Tiny Papers; repo bị "gated"
  (phải đăng nhập Hugging Face và chấp nhận điều kiện) → cần người dùng tự đăng nhập trước khi chuyển đổi trong `.venv-convert`.

## 2026-12-20 — Vòng 2, A2 + A3 — WER/CER 4 mô hình, từ điển 3 chế độ

- WER/CER clip vietnamese (ref do người dùng chép, ~128 từ; CSV `docs/measurements/20261220_222204_vi-baseline.csv`):
  small 18,9% / 10,0% (RTF 0,28) · medium 15,8% / 10,0% (0,67) · large-v3-turbo **10,2% / 5,5% (0,45)** ·
  phowhisper-small-ct2 101,6% / 74,8% (2,12). Tiếng Anh (`en-baseline`): small 4,8% · medium 4,8% · turbo 7,1% — tiếng Anh
  small đã đủ tốt, khác biệt nằm ở tiếng Việt.
- Lỗi chung của MỌI mô hình: "chỉ còn", "phút thứ 4", "tỉnh Chiba" (cả 4 mô hình đều chèn) → nghi bản chép thiếu chữ, cần
  nghe lại; "knock-out" luôn ra "nốc/độc ao" (2 lỗi cố định). Lỗi riêng: "trọng tài → trọng cài", "biên bản → bên bảng".
- PhoWhisper-small (chuyển int8 trong `.venv-convert`, 10 s; 248 MB): KHÔNG dấu câu, KHÔNG chữ hoa, số viết bằng chữ ("tám
  đòn"), tách tên ("seki hara", "chi ba"), cuối clip ảo giác ~90 từ vô nghĩa ("t t tình t…") nên WER > 100% và chậm.
  Phần đúng lời thì chính xác chữ ngang turbo; mốc từng từ lệch ≤ 50 ms so với turbo nhưng không tách khoảng lặng.
  Không có dấu câu → điều kiện ngắt "hết câu" của phân đoạn vô dụng → loại khỏi danh sách mặc định.
- A3 từ điển "Rizin, Sekihara, Hamada, Akira Shibata, Chiba": small 18,9% → 18,1% (both/hotwords; sửa "Rijin → Rizin"),
  prompt 18,9%; turbo 10,2% → 11,8% (both) / 12,6% (prompt) / 13,4% (hotwords) vì turbo vốn đúng cả 5 tên, gợi ý chỉ làm xáo
  vài từ thường ("mất → mắt", "màng → mạng"). Chênh ±2 từ ≈ ±1,6% nằm trong nhiễu của một clip 41 s — từ điển có ích khi mô
  hình sai tên, không phải phép màu; giữ mặc định BOTH vì không gây hại rõ rệt.
- Chốt (người dùng chọn): mặc định tiếng Việt = large-v3-turbo, tiếng Anh/Tự động = small; thêm turbo vào danh sách giao
  diện; hộp thoại đổi mô hình theo ngôn ngữ cho tới khi người dùng tự chọn; QSettings nhớ `last_model/<ngôn ngữ>`;
  `run_pipeline.py --model` mặc định theo `--language`. Ghi lý do vào CLAUDE.md (Vòng 2 quyết định 9). 457 test xanh.

## 2026-12-20 — Vòng 2, kết thúc — đo lại theo bản chép sửa; thời gian sửa tay clip 41 s

- Người dùng nghe lại và thêm "chỉ", "thứ", "tỉnh" vào `vietnamese.ref.txt` (cả 4 mô hình đều nghe ra → bản chép ban đầu chép
  theo văn bản báo, không theo lời nói). Đo lại (`*_ref2.csv`): small 16,2% / 7,6% · medium 13,1% / 7,6% · turbo 7,7% / 3,2% ·
  PhoWhisper 101,5%. Từ điển: small 15,4% (both/hotwords), 16,2% (prompt); turbo 9,2% / 10,0% / 10,8%. Thứ hạng không đổi.
  Lỗi cố định còn lại: bản chép ghi "knock-out", lời nói (và phụ đề người dùng sửa) là "nốc ao" → 2 lỗi do quy ước viết.
- Sửa tay toàn bộ clip (dự án "Bản tin hôm nay", run large-v3-turbo 24 s): 7 thao tác "Sửa nội dung" trên 7/13 dòng, 0 hoàn
  tác; từ thao tác đầu tới cuối 100 s (2,4× thời lượng video); tính cả lúc xem lại trước thao tác đầu (từ khi nhận dạng xong
  22:42:14 tới 22:46:07) ≈ 233 s (5,6×). WER phụ đề sau sửa so với ref: 7,7% → 1,5% (chỉ còn 2 lỗi "knock-out"). Hết ⚠.
- Ghi chú đo: `edit_stats.py` chỉ thấy khoảng giữa các thao tác ghi CSDL — thời gian nghe/đọc trước lần sửa đầu không có
  trong edit_log; báo cáo nên nêu cả hai con số. Chưa đo được thời gian gõ tay từ đầu để so sánh.

## 2026-12-21 — Vòng 3, B1 + B2 (kiểm tra lỗi phụ đề, FR-13)

- `services/validation.py` (thuần): 11 mã — critical START_GE_END, OUT_OF_RANGE, OVERLAP, EMPTY_TEXT (chặn xuất); warning
  TOO_SHORT, TOO_LONG, LINE_TOO_LONG, TOO_MANY_LINES, CPS_TOO_HIGH, GAP_TOO_SMALL, NEEDS_REVIEW. OVERLAP/GAP gắn vào dòng
  ĐỨNG TRƯỚC (dòng cần kéo kết thúc lại) — chỉ cần so với dòng kế (nếu chồng dòng k thì chắc chắn chồng dòng kế).
  Ánh xạ BR-01…BR-10 ↔ mã trong docstring là ĐỀ XUẤT (repo không có danh sách BR của báo cáo) — cần đối chiếu dàn ý.
  28 test: mỗi mã một test + 5 bảng ngẫu nhiên 500 dòng có seed so với cài đặt đối chứng viết thẳng theo định nghĩa.
- B2: cột ⚠ theo mức (✖ trắng trên nền đỏ = critical, ⚠ trên nền vàng nhạt = warning; tooltip liệt kê lỗi); dock "Kiểm tra
  phụ đề" (F7), bấm lỗi → chọn dòng + tua; F8/Shift+F8 vòng qua các dòng có lỗi; kiểm tra lại tự động sau mỗi thay đổi
  (QTimer 200 ms gom thay đổi liên tiếp). Xuất: critical → chặn, mở bảng, nhảy tới lỗi nghiêm trọng ĐẦU TIÊN; chỉ có
  warning → "Vẫn xuất?" kèm số lượng theo mã; bản SRT dự phòng trước khi nhận dạng lại vẫn xuất (không chặn).
  Lệnh hoàn tác được: "Nới thời gian" (dòng chọn / mọi dòng CPS cao: end = min(đủ ≤ max_cps, start+max_duration,
  dòng sau − min_gap, cuối video), chỉ kéo dài) và "Sửa chồng lấn" (end dòng trước = start dòng sau − min_gap; không đủ chỗ
  thì sát 0 ms; cùng lúc bắt đầu thì bỏ qua). Lỗi nhỏ gặp: emoji ⚠ màu cam không thấy trên nền hổ phách → nền vàng nhạt.
- Đo trên clip vietnamese (không có lỗi critical nào ở cả hai dự án thật): small (11 cue) CPS_TOO_HIGH 6 → 4, NEEDS_REVIEW 4
  giữ nguyên; turbo đã sửa tay (13 cue) CPS_TOO_HIGH 7 → 4. Không về 0 vì giọng đọc tin liền mạch — không còn khoảng trống
  phía sau để nới (đúng quyết định "chỉ cảnh báo"). 491 test xanh.

## 2026-12-21 — Vòng 3, C1 (liên kết lại video, FR-03)

- `MediaService.media_status` (OK / MISSING / CHANGED / NONE) + `relink_media`: tệp mới phải có âm thanh và lệch thời lượng
  ≤ 100 ms (`relink_problem` trả lý do tiếng Việt, vd. "lệch 0,10 s"); khớp → `repo.relink_media` đổi path/file_size/mtime +
  updated_at trong MỘT giao dịch; khác kích thước → xóa `cache/audio.wav` TRƯỚC khi ghi CSDL (ghi lỗi thì chỉ mất cache).
  Đã bỏ chú thích "Vòng 3" trong `require_media`.
- Giao diện: mở dự án mà video mất/đổi → hộp thoại "Không tìm thấy video" (Tìm video… / Mở không có video); chọn sai hoặc
  bỏ chọn → báo lý do rồi hỏi lại. Chế độ không có video: bảng + sửa chữ + xuất vẫn dùng được; tắt trình phát, "Tạo phụ
  đề", "Thêm dòng tại vị trí phát", "[", "]"; menu Dự án → Liên kết lại video… để nối sau.
- Test: di chuyển tệp (giữ cache), đổi tên + khác kích thước (xóa cache), khác thời lượng 101 ms (từ chối) / đúng 100 ms
  (nhận), không âm thanh, tệp không tồn tại; mở lại dự án sau khi liên kết → không hỏi nữa. 500 test xanh.

## 2026-12-21 — Vòng 3, D1 (ngắt dòng không tách từ ghép) — xong trong giới hạn 2 giờ

- Người dùng duyệt underthesea 9.5.0 (Apache-2.0; lõi Rust underthesea_core Apache-2.0; KHÔNG kéo torch/numpy/scipy;
  site-packages venv thử 77 MB). Cài thử trong venv tạm trước: `word_tokenize` chạy với HF_HUB_OFFLINE=1 + proxy chặn mạng
  → mô hình CRF có sẵn trong gói, không vi phạm "không mạng". Nạp 0,44 s, 4 câu 0,23 s. Loại pyvi (kéo scipy + scikit-learn
  ~150–200 MB, bản 0.1.1 cũ, mô hình pickle có thể không hợp scikit-learn 1.10). Kiểm tra lại: huggingface_hub không bị đổi.
- `infra/nlp/compound_detector.py`: `glued_breaks(words)` → các chỉ số điểm ngắt cắt đôi từ ghép (so khớp theo vị trí ký
  tự nên dấu câu bị tách riêng vẫn đúng); nạp trễ, thiếu thư viện/lỗi → tự tắt. `services/segmentation.wrap_lines` nhận
  `ICompoundDetector` (Protocol ở services, không import infra) và chỉ cộng `COMPOUND_PENALTY = 10` vào điểm của chỗ ngắt
  đó — không đổi chữ, không đổi mốc. Dùng ở phân đoạn sau nhận dạng và khi tách/gộp ngắt dòng lại (EditingService).
- Đo (`scripts/compound_breaks.py`, segment đã lưu của 4 run small/turbo trên clip vietnamese): 27 cue 2 dòng, ngắt giữa
  từ ghép 7 → 0 ("đối | thủ", "trung | tâm"); vi phạm quy tắc 0 → 0. Lưu ý: thước đo dùng chính underthesea nên số "sau"
  là cận dưới; cần đo lại trên các clip mới của Phần A. 510 test xanh.

## 2026-12-21 — Vòng 3, E1 (đóng gói PyInstaller onedir) + tải mô hình có tiến trình

- Tải mô hình lần đầu: `FasterWhisperEngine.download` dùng `hf_hub_download` từng tệp với thanh tiến trình theo byte
  ("Đang tải mô hình X: a/b MB"), hủy được. Tắt tạm backend xet vì nó nuốt ngoại lệ hủy. Tiny: hủy dừng ở 10,5/78 MB sau
  3,7 s; tải trọn 10,2 s; chặn mạng → lỗi tiếng Việt sau 2,6 s.
- `infra/runtime.py`: khi chạy dạng exe, `models\` và `ffmpeg\` nằm cạnh `SubStudio.exe`; ffmpeg đi kèm được ưu tiên hơn
  PATH. `packaging/SubStudio.spec` + `scripts/build.ps1` (phải lưu UTF-8 **có BOM**, nếu không PowerShell 5.1 đọc sai chữ
  tiếng Việt). Có `THIRD_PARTY_LICENSES.txt`, `docs/HUONG_DAN_CAI_DAT.md`, và lệnh `SubStudio.exe --self-check out.json
  [video]` để kiểm tra không cần giao diện.
- Lỗi chỉ bản đóng gói mới có: `import underthesea` ném `AttributeError` vì thư mục dữ liệu `agent/static` biến
  `underthesea.agent` thành namespace package rỗng, còn underthesea chỉ bắt `ImportError`. Detector khi đó **tự tắt
  không báo**, nên ngắt dòng theo từ ghép mất hẳn trong exe. Sửa: loại 7 module tùy chọn không dùng (agent có công cụ
  shell/web) cùng dữ liệu của chúng; self-check gọi `word_tokenize` trực tiếp và bắt buộc kết quả khác rỗng.
- Thử bản exe ở thư mục có dấu và khoảng trắng, PATH chỉ còn System32 (không có ffmpeg): `all_ok`; nhận dạng thật bằng
  tiny cho kết quả giống chạy từ mã nguồn (12 cue). Dung lượng 852 MB (ffmpeg full_build 441 MB, ứng dụng 412 MB), nén
  zip 331 MB. Khởi động: cửa sổ hiện sau 0,66–1,10 s (trung vị 0,87 s, 5 lần); tổng cả mở lẫn thoát ~2,0 s. Build 113 s.
  526 test xanh.

## 2026-12-21 — Vòng 3, A1 (đo tập thử mở rộng) + F1 (24 ca kiểm thử trên .exe)

- A1: 4 clip × 3 mô hình × 2 lượt. WER gộp small 19,4% · medium 11,6% · turbo 6,2%; RTF 0,27 · 0,65 · 0,43 → giữ turbo làm mặc
  định. Giọng Hà Tĩnh khó nhất (turbo 12,7%). `noise.mkv` không có tiếng người: 0 đoạn bịa. Clip ồn dựng bằng cách trộn `noise` vào
  `north` (SNR ~7 dB). Thêm `scripts/measure_summary.py`, `QUY_UOC_CHEP.md`, `KET_QUA_TONG_HOP.md` (có mục giới hạn tập thử).
- F1: chạy tự động 24 ca trên `SubStudio.exe` thật → 23 đạt, 1 không đạt (TC-07: hủy turbo mất 10,5 s).
- Lỗi chỉ lộ ra trên .exe: tải mô hình lần đầu làm **sập ứng dụng**. `worker.progress` nối vào hàm lồng → PySide6 gọi ngay trong luồng
  worker; nối vào phương thức của QObject thì chạy đúng luồng giao diện. Test cũ dùng bộ tải giả nên không thấy. Có test kiểm tra luồng.
- Sửa thêm: Ctrl+Z bị ô chữ nuốt sau khi tách (bộ lọc ShortcutOverride khi không gõ dở); câu báo hủy tải sai; tắt telemetry của
  huggingface_hub. Còn 5 lỗi chưa sửa (L5–L9 trong TEST_CASES.md). 530 test xanh.

## 2026-12-21 — Vòng 3, sửa lỗi nhẹ + G1 (dữ kiện báo cáo) — KẾT THÚC VÒNG 3

- Sửa L6–L9: nút "Có/Không"; dấu phẩy thập phân trong bảng kiểm tra; tách dòng giữ `min_gap_ms` (nửa đầu kết thúc sớm hơn mốc
  chia 80 ms, không đủ chỗ thì giữ sát); dòng cảnh báo video tự xuống hàng. TC-07: giữ cơ chế hủy, chỉ báo "Đang dừng… (có thể mất
  tới ~10 s với mô hình lớn)"; đo lại 10,2 s → "Đạt có hạn chế".
- Build lại một lần, chạy lại tự động TC-07, 10, 15, 17, 23 và phần đóng ứng dụng của TC-24. Phát hiện L10 (ô giờ nuốt Ctrl+Z,
  cùng nguyên nhân với L2) sau bản build cuối nên chỉ ghi nhận, chưa sửa.
- Chụp lại 12 ảnh có khung video bằng `samples/vietnamese_crop.mkv` (crop 1430×804, bỏ tab trình duyệt).
- Mã FR/NFR/BR/UC lấy từ `docs/report/REQUIREMENTS.md`; docstring validation đã đổi theo bảng BR mới. Thêm FACTS.md,
  CODE_EXCERPTS.md và 19 sơ đồ PlantUML. Máy có Java nhưng không có plantuml.jar → chưa render PNG, chưa kiểm tra cú pháp bằng công cụ.
- FR: 15 hoàn thành, 2 một phần (FR-05, FR-20), 4 không làm (FR-15, 17, 18, 19). 533 test xanh. Đóng băng mã, tag `v1.0`.

## 2026-12-21 — Sau v1.0: render sơ đồ PlantUML (chỉ tài liệu, không đổi mã)

- Render 19 sơ đồ ra PNG 200 dpi bằng `tools/plantuml.jar` 1.2026.10 và JDK 23 (gọi thẳng `C:\Program Files\Java\jdk-23\bin\java.exe`
  vì `java` trong PATH là Java 8, không chạy được). Lệnh, chạy trong `docs/report/`: `java -jar ..\..\tools\plantuml.jar -charset UTF-8 -tpng *.puml`.
- Sửa nội dung: h3_6 vẽ lại theo hai luồng (phân đoạn và lưu cũng chạy ở luồng nền); h4_13 đánh dấu đúng cột NOT NULL
  (`params_json`, `started_at`). Bố trí lại các hình rộng để vừa khổ A4 dọc.

## 2026-12-21 — Bàn giao Vòng 3 cho người viết báo cáo (chỉ tài liệu)

- Viết `docs/BAO_CAO_VONG3.md`: danh mục tài liệu và hình, những điều báo cáo phải viết đúng, việc cần từ người lập kế hoạch.
- Người dùng quyết định không sửa L10 → ghi vào hạn chế, giữ tag `v1.0`.
- Làm rõ WER clip `vietnamese` (turbo 7,7% → 6,9%): do bản chép đổi "knock-out" thành "nốc ao" theo QUY_UOC_CHEP, không do mô hình.

## 2026-12-22 — Viết Chương 3–5 và Phụ lục của báo cáo (chỉ tài liệu, không đổi mã)

- Vẽ 5 hình còn thiếu (1.1, 3.7, 4.14, 4.15, 5.9); chọn ảnh cho Hình 5.2–5.8: h5_02, 03, 04, 06, 07b, 09, 13b.
- Viết `docs/report/chapters/C3.md`, `C4.md`, `C5.md`, `PL.md`; thêm nguồn [18]–[25] vào `TLTK_nhap.md`, giữ nguyên [1]–[17].
- Đối chiếu tự động: chú thích hình/bảng, mã FR/NFR/BR/UC/TC, tên lớp, đoạn mã so với `app/`, và mọi con số so với nguồn.
- Ví dụ chạy tay (Bảng 4.3) dùng kết quả turbo thật trên clip `vietnamese`. Ngưỡng ⚠ 0,5 và bộ nhớ đỉnh được ghi rõ là chưa
  tối ưu / chưa đo.

## 2026-12-22 — Sửa theo rà soát, dựng Word báo cáo
- Đổi mã nguồn trong báo cáo thành "Đoạn mã x.y" (4.1, 5.1–5.5), có Danh mục đoạn mã; rút gọn 4.4.2/4.4.4/4.6.1, bỏ Bảng 4.6, bỏ số "20 Hz" (chỉ giữ số đo 25,6 ms).
- Bỏ tiêu đề trong mọi sơ đồ PlantUML cho đồng nhất; vẽ lại h4_15; che đường dẫn cá nhân trên ảnh chụp (bản sao ở docs/report/hinh/).
- Dựng `BaoCao_SubStudio.docx` bằng build_docx.py + update_docx.py (Word COM cập nhật mục lục): 86 trang; chỉ Hình 4.15 nằm ngang vì nằm ngang làm chữ 4.7 còn ~6 pt.
- Thứ tự trích dẫn đầu tiên ở C1 ([1],[6],[4]…) chưa theo thứ tự xuất hiện; không đánh lại vì C1 không thuộc phạm vi sửa.

## 2026-12-22 — v1.1 A1: giao diện (chủ đề sáng/tối, thanh công cụ, màn hình khởi động)
- Nhánh `v1.1` tách từ `v1.0` (+ commit tài liệu báo cáo trên main). `app/ui/theme.py`: Fusion + QPalette + một QSS chung;
  mặc định theo Windows (`QStyleHints.colorScheme`, đổi theo khi Windows đổi), chọn Sáng/Tối ở Cài đặt → Chủ đề (QSettings `ui/theme`).
- Màu trạng thái theo chủ đề; test `test_theme.py` kiểm tra 12 cặp màu ≥ 4,5:1 ở cả hai chủ đề. Đỏ cũ (211,47,47) chỉ đạt
  2,97:1 trên nền tối → chủ đề Tối dùng #ff8a80; ô ✖/⚠ giữ nền + chữ cố định. Nhãn đổi màu dùng thuộc tính `role` của QSS.
- Thanh công cụ 7 lệnh, biểu tượng Lucide 1.95 (ISC, tô màu lúc chạy bằng QSvgRenderer), tooltip kèm phím tắt; thêm Ctrl+R = Tạo phụ đề.
- Màn hình khởi động: thẻ dự án gần đây đọc `project.db` ở chế độ chỉ đọc (`read_summary`, URI `mode=ro`) → không nâng cấp/không sửa dự án.
- Lỗi gặp: QSS đổi cỡ chữ sau khi đã tính độ rộng cột → cột giờ bị cắt; sửa bằng `_fit_columns()` gọi lại sau mỗi lần đổi chủ đề.
  Ảnh duyệt: `scripts/chup_giao_dien.py` (dự án mẫu ở thư mục tạm, QSettings .ini riêng). 548 test xanh.

## 2026-12-22 — v1.1 A2: hộp thoại Cài đặt (FR-05, FR-20)
- `SettingsDialog` 3 thẻ: Chung (chủ đề, thư mục mô hình, mô hình mặc định vi/en/auto = khóa cũ `last_model/<…>`),
  Nhận dạng (VAD, QSettings `asr/vad_filter`, mặc định bật → số đo C5 không đổi), Quy tắc phụ đề của dự án đang mở.
- VAD truyền xuống `IAsrEngine.transcribe(vad_filter=…)`; chỉ gửi `vad_filter=False` khi tắt; ghi vào `transcription_run.params`.
- Quy tắc: `app/domain/rules.py` kiểm tra đúng 7 ràng buộc CHECK của bảng `project`, báo tiếng Việt; nút Lưu bị khóa khi sai.
  `ProjectService.update_rules` chỉ UPDATE cột có sẵn (lược đồ vẫn v3), không chia lại cue; cửa sổ nạp lại CPS và chạy kiểm tra ngay.
- Lỗi gặp: QComboBox trả `ThemeMode` (StrEnum) về dạng `str` → phải đổi lại `ThemeMode(...)`. 564 test xanh.

## 2026-12-22 — v1.1 A3: Tìm và thay thế (FR-18)
- `app/domain/search.py` (thuần): so khớp trên NFC (chuỗi tìm dạng NFD vẫn khớp), mặc định không phân biệt hoa thường
  (cả "Đ"/"đ"), "khớp nguyên từ" = `(?<!\w)…(?!\w)` Unicode; chuỗi thay là chữ thường (không hiểu `\1`).
- Thanh tìm nằm trên bảng phụ đề (vẫn vùng ② của Hình 4.14): Ctrl+F tìm, Ctrl+H thay, Enter/Shift+Enter sau/trước, Esc đóng.
- "Thay tất cả" = `plan_replace_all` → MỘT `CueChange`/`ReplaceAllCommand` (một bước hoàn tác, một giao dịch); báo số chỗ ở
  thanh trạng thái. Dòng bị thay coi như sửa tay: `source=manual`, tắt cờ ⚠. "Thay" lần đầu chỉ chọn chỗ đầu để xem trước.
- Lỗi gặp: ví dụ test "an" trong "toàn" — NFC "toàn" chứa "à" dựng sẵn nên không khớp "an" (đúng hành vi). 573 test xanh.

## 2026-12-22 — v1.1 A4: Nhập SRT/VTT (FR-17)
- Bộ đọc SRT cũ viết lại theo dòng (`SubtitleParseError.line`), thêm bộ đọc WebVTT (bỏ NOTE/STYLE/REGION, định danh, thiết lập
  vị trí, thẻ `<b>`/`<v …>`, giải mã `&amp; &lt; &gt;`; đọc lại đúng tệp do `VttWriter` ghi). Không phải UTF-8 → thử cp1258.
- `ImportService.read` → cue `source='imported'`, chuẩn hóa NFC, sắp theo giờ; `EditingService.plan_import` thay TOÀN BỘ cue
  trong MỘT bước hoàn tác (khác nhận dạng lại: hoàn tác được vì chỉ đụng bảng cue). Đã có phụ đề → hộp cảnh báo cùng kiểu
  nhận dạng lại (tùy chọn xuất SRT trước); xong chạy kiểm tra lỗi ngay, có lỗi nghiêm trọng thì mở bảng kiểm tra.
- Lỗi gặp: dòng ngược giờ làm hỏng giao dịch vì bảng `cue` có CHECK `end_ms > start_ms` → bộ đọc từ chối ngay, báo
  "Dòng N: thời điểm kết thúc phải sau…" (không đổi lược đồ). Phím mới: Ctrl+I. 584 test xanh.

## 2026-12-22 — v1.1 A5: Xuất ASS kiểu mặc định (FR-15)
- `AssWriter` (cài đặt `ISubtitleWriter`): PlayRes 1920×1080, một kiểu "Default" (font, cỡ, màu chữ, màu viền, độ dày viền,
  đậm), mốc `H:MM:SS.cc`, xuống dòng `\N`. `{ } \` trong chữ đổi sang ký tự toàn độ rộng để không thành lệnh ASS.
- Kiểu lưu QSettings `style/*` (domain `SubtitleStyle` có kiểm tra hợp lệ; giá trị hỏng → mặc định), chỉnh ở thẻ
  "Kiểu phụ đề" của Cài đặt; A6 dùng lại cho phụ đề in vào video. `ExportService.export(..., style=)`.
- Lỗi gặp: QFontComboBox thay "Arial" bằng font khác trên máy không có font đó → giữ nguyên tên đã lưu bằng `setEditText`.
  Kiểm tra mở trên VLC: để vào ca kiểm thử lúc đóng băng.

## 2026-12-22 — v1.1 A6: Xuất video có phụ đề in sẵn (FR-22, Could, extend của UC08)
- `VideoExportService`: cue → ASS tạm (cùng `AssWriter` + kiểu ở Cài đặt) → `FfmpegAdapter.burn_subtitles` (libx264 veryfast
  crf 20, AAC 160k, `+faststart`), ghi `.part` rồi đổi tên; luôn đuôi .mp4; không cho ghi đè video gốc.
- Bẫy đường dẫn trong chuỗi bộ lọc trên Windows: KHÔNG đưa đường dẫn vào `-vf`. Chép ASS vào thư mục tạm riêng với tên ASCII
  `subs.ass`, chạy ffmpeg với `cwd` = thư mục đó → bộ lọc chỉ là `ass=subs.ass` (`subtitle_filter` từ chối tên không an toàn).
  Test tích hợp với video/ASS/đầu ra ở thư mục có dấu, khoảng trắng, nháy đơn, dấu phẩy, ngoặc vuông: đạt.
- Vòng chạy ffmpeg (tiến trình, hủy, dọn `.part`) tách thành `_run` dùng chung với tách âm thanh. Chạy nền bằng
  `VideoExportWorker` (dùng chung chỗ "một tác vụ nền" với nhận dạng → khóa sửa/xuất khi đang chạy, nút Hủy cũ).
- Chặn khi còn lỗi nghiêm trọng như xuất SRT. Thử nhanh 3 s clip mẫu: chữ tiếng Việt hiện đúng. Phím: Ctrl+Alt+E. 602 test xanh.

## 2026-12-22 — v1.1 B1: Dải dạng sóng âm thanh dưới video
- A1–A6 xong ngày 22/12 (trước mốc 25/12) nên làm B1. `read_peaks` đọc `cache/audio.wav` theo khối 30 s, đỉnh mỗi 10 ms
  (1 giờ ≈ 360 000 số float32 ≈ 1,4 MB); `WaveformService` tách âm thanh nếu chưa có cache. Chạy ở luồng nền riêng
  (`WaveformWorker`) — không khóa sửa phụ đề; dừng trước khi nhận dạng vì cùng ghi `audio.wav`.
- `WaveformView` (vẫn trong vùng ① của Hình 4.14): cửa sổ 20 s tự lật theo vị trí phát, lăn chuột 5–120 s; khối = dòng phụ
  đề; bấm khối chọn dòng, bấm chỗ trống tua; kéo mép → thả chuột mới gửi MỘT `set_timing` (cùng lệnh hoàn tác như `[` `]`),
  giữ ≥ 100 ms, không quá cuối video; chồng lấn để bảng kiểm tra báo.
- Lỗi gặp: QThread đã `deleteLater` khi xong nhưng cửa sổ còn giữ tham chiếu → đóng cửa sổ gọi `quit()` trên đối tượng đã
  hủy (RuntimeError). Sửa: xóa tham chiếu trong slot `finished`. 610 test xanh.

## 2026-12-22 — v1.1 đóng băng tính năng: chạy lại TC trên .exe, ca mới, số đo, ảnh
- Chạy tự động TC-01…TC-24 và 9 ca mới TC-25…TC-33 (màn hình khởi động, quy tắc, VAD + mô hình mặc định, tìm/thay, nhập,
  ASS trên VLC, xuất video + hủy, giao diện tối, dạng sóng) trên `.exe` v1.1, QSettings máy được xóa trước để giống máy mới.
  33 ca: 32 Đạt, 1 Đạt có hạn chế (TC-07, hủy turbo 9,6 s). TC-05 tải trọn bằng `tiny` (75 MB) thay cho turbo cho nhanh.
- Lỗi lộ ra và đã sửa: L11 hủy ffmpeg phải chờ chạy hết (có từ v1.0); L12 mở F7 đẩy cửa sổ cao 798 px > màn hình;
  L13 nút ô số trong Cài đặt vẽ hỏng do QSS + CPS ghi "17.0" → bỏ QSS cho ô số, đặt locale tiếng Việt. L10 cũng sửa luôn.
- Số đo v1.1: cửa sổ hiện 0,63–0,79 s (trung vị 0,72 s); gói 852 MB, zip 332 MB; xuất video 41 s 1080p60 mất 7,8 s, luồng
  giao diện ≤ 2 ms; 614 test; mã ứng dụng 9383 dòng (v1.0: 6894). Không đo lại WER/RTF vì nhận dạng không đổi.
- Ảnh báo cáo chụp lại bằng `scripts/chup_giao_dien.py --full` (dữ liệu tạm, đường dẫn được che "…", video crop); Hình 4.14
  đánh số lại 5 vùng trên ảnh v1.1. Cập nhật `TEST_CASES.md`, `FACTS.md`.

## 2026-12-22 — v1.1 cập nhật báo cáo (C1–C5, Kết luận, Phụ lục)
- Trạng thái theo v1.1: 22 FR (thêm FR-22, 4 Could), 21 hoàn thành, còn FR-19. C3: đặc tả UC01/UC05/UC06/UC08, Bảng 3.9 UC10;
  vẽ lại Hình 3.2, 3.4 (nhập phụ đề, tìm/thay, kéo mép dạng sóng). Hình 3.1 giữ nguyên vì thêm extend làm hình rối.
- C4: Hình 4.2, 4.5 thêm AssWriter, bộ đọc phụ đề, VideoExportService/IHardsubRenderer, WaveformService; Hình 4.15 thêm Cài đặt,
  Tìm/thay, Xuất video; đoạn giao diện sáng/tối. C5: mục 5.3.7 mới (2 hình), số test/TC/đo mới, Bảng 5.4/5.7/5.8/5.9.
- Sai sót tự phát hiện khi rà: viết "thêm AssWriter không sửa ExportService" — thực tế có sửa (đăng ký bộ ghi, tham số kiểu) → sửa câu;
  TEST_CASES gán nhầm NFR-03 (lệch phụ đề) cho TC-25/32 → sửa thành FR-01, FR-20.
- Câu sửa trong MoDau/C1/C2/KetLuan ghi ở `docs/report/V11_CAU_DA_SUA.md` (16 mục; MoDau không sửa) để rà lại bằng Claude web.

## 2026-12-22 — v1.1 dựng lại Word + PDF
- `build_docx.py` thêm chế độ gọn (mặc định; `--layout v10` để so): mọi sơ đồ PlantUML in chữ 7 pt (v1.0: 8,5), nhóm 3.1, 3.5,
  3.6, 4.6–4.12 tối đa 80% bề rộng; ảnh chụp ≤ 14 cm; cột "Trường" của Bảng 3.4–3.8 rộng 3,4 cm; bảng > 8 dòng được ngắt trang.
  Trang Bìa, Nhận xét, Lời cảm ơn để trống có tiêu đề. Tiêu đề TNR đen; Word tự bỏ font/màu ở style vì trùng Normal.
- Số trang: v1.0 86; nội dung v1.1 với dàn trang cũ 97; bản gọn 91 (phần đầu 12, C5 18, PL 4). Không đạt ~70 nếu giữ quy cách
  TNR 13, giãn 1,3 và không cắt chữ → hỏi người dùng.
- Người dùng chọn A + C: mục lục chỉ còn cấp 1–2 (`TOC \o "1-2"`) → 89 trang (−2). Phần C (cắt chữ) chỉ lập danh sách đề xuất, chưa cắt.
- Thêm `docs/HUONG_DAN_SU_DUNG.md`: hướng dẫn cho người chưa từng dùng, 21 mục, đủ mọi menu/nút/phím tắt v1.1; nhãn đối chiếu
  với mã (`main_window.py`, `settings_dialog.py`, `formatting.py`, `validation.py`).
