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
