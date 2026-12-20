# Báo cáo kết thúc Vòng 2 — SubStudio

Gửi: Claude (người lập kế hoạch và viết các prompt Vòng 1–2).
Thực hiện: Claude Code (Opus 5.5) trong VS Code, ngày 20/12/2026 (tối) — Vòng 2 xong trong cùng ngày, sớm hơn kế hoạch (20–22/12).
Trạng thái: **Vòng 2 xong cả Phần A, B, C; checklist đạt hết** (xem mục 8 cho 3 việc chưa làm thêm ngoài checklist).
Commit: `b32b696` "Vòng 2: biên tập phụ đề, trình phát đồng bộ, từ điển dự án, chọn mô hình theo số đo", cộng commit chứa báo cáo này.

---

## 1. Kết quả pytest

```
platform win32 -- Python 3.12.6, pytest-9.2.0, QT_QPA_PLATFORM=offscreen
tests\test_architecture.py      4    tests\test_playback.py          10  (mới)
tests\test_domain.py           20    tests\test_segmentation.py      42
tests\test_editing.py          21 (mới)   tests\test_services.py     42
tests\test_editing_controller  15 (mới)   tests\test_sqlite_repository 26 (migration v1→v2→v3)
tests\test_editing_service.py  16 (mới)   tests\test_subtitle_writers  13
tests\test_evaluation.py       33 (mới)   tests\test_time_format.py   57
tests\test_faster_whisper_eng  20    tests\test_timeline.py          21  (mới)
tests\test_ffmpeg_adapter.py   15    tests\test_timeutil.py          15
tests\test_ffprobe_adapter.py  17    tests\test_ui.py                56
                                     tests\test_vocabulary.py        14  (mới)
====================== 457 passed, 1 deselected in ~9 s ======================
```
Vòng 1 có 264 test, Vòng 2 thêm 193. Mã app khoảng 5 600 dòng, test khoảng 3 800 dòng.

## 2. Tệp mới / thay đổi chính

```
app/domain/      vocabulary.py   (HintMode, parse_terms, build_hints — giới hạn 400 ký tự)
                 editing.py      (edit_text, change_timing, split_cue, merge_cues, new_cue_at, shift_cues, find_overlaps)
                 models.py       (Cue thêm edited_at + is_edited)
app/infra/storage/ migrations.py (v1→v2 vocabulary_term, v2→v3 cue.edited_at + edit_log; sao lưu project.db.v<N>.bak)
                 schema.sql, sqlite_repository.py (SCHEMA_VERSION = 3, apply_cue_changes, get_cue_words, list_edit_log)
app/infra/asr/   base.py (SUPPORTED_MODELS thêm large-v3-turbo, default_model_for), faster_whisper_engine.py
                 (nạp thư mục mô hình cục bộ, initial_prompt/hotwords)
app/services/    evaluation.py   (WER/CER, Levenshtein tự viết, liệt kê lỗi từng từ)
                 timeline.py     (CueTimeline: bisect + max(end) tiền tố)
                 editing_service.py (CueChange, plan_* cho 8 lệnh, EditStats/summarize_edit_log)
                 project_service / media_service / transcription_service / export_service (sửa)
app/ui/          widgets/video_panel.py (VideoPanel + SubtitleOverlay), widgets/cue_editor.py (CueEditorPanel)
                 playback_controller.py, editing_controller.py (QUndoStack), commands.py (8 QUndoCommand)
                 dialogs/vocabulary_dialog.py, dialogs/retranscribe_dialog.py, main_window.py (sửa nhiều)
scripts/         measure.py (mới), edit_stats.py (mới), run_pipeline.py (sửa)
docs/            KE_HOACH_PHAN_C.md, measurements/*.csv + hyp/ (bản nhận dạng + danh sách lỗi), devlog.md
rounds/          VONG1_HUONG_DAN.md (chuyển vào), VONG2_HUONG_DAN.md
```
Không commit: `samples/`, `models/`, `.venv/`, `.venv-convert/` (venv riêng có torch để chuyển đổi PhoWhisper).

## 3. Môi trường

Như Vòng 1 (Windows 11, i5-11400H, 16 GB RAM, chỉ CPU, Python 3.12.6, PySide6 6.12.1, faster-whisper 1.2.1, FFmpeg 9.1).
Thêm:
- Mô hình đã có trong `models/`: medium (1,5 GB), large-v3-turbo (1,6 GB), phowhisper-small-ct2 (248 MB, tự chuyển đổi).
- `.venv-convert`: torch 2.16.0+cpu, transformers 5.27.1, ctranslate2 4.9.4. **`.venv` của ứng dụng vẫn không có torch** (đã kiểm tra).

## 4. Quyết định đã chốt với người dùng (ghi vào CLAUDE.md, mục "Quyết định đã chốt (Vòng 2)")

1. **Từ điển dự án:**
   - Lưu trong bảng mới `vocabulary_term` (lược đồ v2), không thêm trường vào `Project`, để tên trường vẫn khớp báo cáo.
   - Truyền cho faster-whisper qua CẢ `initial_prompt` lẫn `hotwords`; mặc định là `HintMode.BOTH`.
   - Đọc mã nguồn faster-whisper cho thấy: `hotwords` được chèn vào MỌI cửa sổ 30 s, còn `initial_prompt` chỉ có ở cửa sổ đầu.
   - Ghi vào `transcription_run.params`.
2. **Dự án mới bắt buộc chọn video:**
   - Probe và kiểm tra âm thanh TRƯỚC khi tạo thư mục.
   - Dự án và video được ghi trong một giao dịch; nếu lỗi thì xóa thư mục vừa tạo.
   - Dự án cũ chưa có video vẫn hiện nút "Nhập video…".
3. **Cue đã sửa:** lược đồ v3 thêm `cue.edited_at` (epoch ms).
   - Sửa nội dung hoặc thêm dòng → `source=manual`.
   - Sửa giờ, dịch mốc, tách, gộp → giữ `source`, chỉ đặt `edited_at`.
   - Hoàn tác trả lại cả hai giá trị.
   - Có bảng `edit_log` (do/undo/redo, tên lệnh, số cue) để đo thời gian sửa.
4. **Cờ ⚠ needs_review** tự tắt khi sửa nội dung dòng đó; ngoài ra có nút "Đánh dấu đã xem".
5. **Phát/dừng:** Space khi không gõ trong ô chữ; Ctrl+Space ở mọi nơi.
6. **Lưu nội dung đang sửa** khi bấm Ctrl+Enter và khi chuyển sang dòng khác; mỗi lần lưu là một bước hoàn tác.
7. **Lịch sử hoàn tác** chỉ giữ trong bộ nhớ. Mỗi lệnh, hoàn tác, làm lại được lưu SQLite ngay, trong một giao dịch.
8. **Đồng bộ phụ đề theo thời điểm khung hình** (`QVideoSink.videoFrameChanged`), không theo `positionChanged` (chỉ khoảng 20 Hz).
9. **Mô hình mặc định:** tiếng Việt = `large-v3-turbo`; tiếng Anh / Tự động = `small`.
   - Ứng dụng nhớ mô hình riêng cho từng ngôn ngữ (QSettings `last_model/<vi|en|auto>`).
   - Hộp thoại đổi mô hình theo ngôn ngữ, cho tới khi người dùng tự chọn mô hình.
   - **Quyết định này thay đổi dòng "mặc định small, cho chọn tiny/base/small/medium" trong phần Công nghệ của CLAUDE.md.** Người dùng đã đồng ý, CLAUDE.md đã sửa.

## 5. Đã làm theo từng prompt (chỉ ghi điểm khác/thêm so với prompt)

- **A1:**
  - `normalize_for_wer` bỏ mọi ký tự Unicode nhóm P*/S*, không chỉ dấu câu ASCII.
  - `measure.py` ghi thêm, vào `hyp/`, bản nhận dạng cạnh bản chép chuẩn và danh sách lỗi S/D/I từng từ. Mục 6 dùng chính các danh sách này.
- **A2:**
  - Đã kiểm tra bảng tên mô hình trong mã faster-whisper 1.2.1: turbo trỏ tới repo `mobiuslabsgmbh/faster-whisper-large-v3-turbo`.
  - PhoWhisper bị "gated" trên Hugging Face; người dùng tự đăng nhập (không gửi token cho Claude).
  - Chuyển đổi bằng `ct2-transformers-converter --quantization int8 --copy_files tokenizer.json preprocessor_config.json`, mất 10 s.
  - Engine nạp được mọi thư mục mô hình có `model.bin` trong `models/`.
  - Cache Hugging Face đặt trong `.venv-convert/hf-cache` (ổ E), không dùng ổ C.
- **A3:**
  - Mỗi bước migration chạy trong một giao dịch: DDL và `PRAGMA user_version` cùng ROLLBACK được, có test.
  - Test so sánh "lược đồ sau migration" với "lược đồ tạo mới" theo nghĩa (cột, khóa ngoại, chỉ mục, CHECK), vì `ALTER TABLE` lưu câu SQL khác.
  - Đã nâng thật dự án mẫu từ v1 lên v3, có tệp sao lưu.
- **B1:**
  - Dòng cần xem lại: nền vàng nhạt cộng chữ tối CỐ ĐỊNH. Có test tính tỉ lệ tương phản WCAG ≥ 7:1 (lỗi Vòng 1 có tỉ lệ < 1,5).
  - Đã chụp màn hình kiểm tra ở giao diện sáng và tối.
- **B2:** đúng prompt. Kiểm tra thật: `run_pipeline.py samples/no_audio.mkv` báo lỗi tiếng Việt và không sinh thư mục dự án.
- **B3:** chấm điểm mọi điểm cắt khi phải ngắt bắt buộc.
  - Điểm: sau dấu câu −10/−6; trước liên từ/giới từ −3; +8 nếu để lại đuôi ≤ 2 từ trước dấu chấm; phần đầu phải ≥ 40% số ký tự.
  - Test dùng thời gian từ THẬT của clip; 3 test thất bại trên thuật toán cũ.
- **C1:** QMediaPlayer (backend FFmpeg) phát được cả 4 tệp mkv h264 1080p60, nên không cần libVLC. Kế hoạch nằm trong `docs/KE_HOACH_PHAN_C.md`.
- **C2:**
  - Phụ đề chồng lên video trong QGraphicsView, cỡ chữ bằng 5% chiều cao video.
  - Tra cue theo mốc CUỐI khung (end − 1 ms), để cue hiện đúng trên khung chứa `start_ms`.
  - Vừa nạp xong video thì chuyển sang PausedState, nếu không thì tua khi chưa phát sẽ không vẽ khung.
  - `CueTimeline` dùng mảng max(end) tiền tố để vẫn đúng khi có cue chồng lấn.
- **C3:**
  - Mỗi thao tác là `CueChange(before, after)` (ảnh chụp cue); undo/redo chỉ là áp ảnh ngược hoặc xuôi.
  - Lần làm đầu chạy TRƯỚC `QUndoStack.push`, nên lỗi CSDL không để lại lệnh hỏng trong lịch sử.
  - Các lần ±100 ms liên tiếp trên cùng dòng gộp thành một bước (`mergeWith`).
  - Nếu hoàn tác lỗi: rollback, báo lỗi, xóa lịch sử.
  - Tách dòng theo mốc từ AI chỉ khi cue còn `source=ai` và số từ khớp; nếu không thì chia theo tỷ lệ ký tự.
- **C4:**
  - Nút ±100 ms, `[`/`]`, Ctrl+T, Ctrl+M, Thêm dòng, Xóa.
  - Đếm ký tự từng dòng và CPS, tô đỏ khi vượt giới hạn.
  - Chồng lấn chỉ cảnh báo, đúng prompt.
  - Nhận dạng lại khi có cue `manual` HOẶC có `edited_at` thì cảnh báo, kèm tùy chọn xuất SRT dự phòng (mặc định bật) ra `exports/<tên>_truoc-nhan-dang-lai_<thời điểm>.srt`.
  - Thêm `scripts/edit_stats.py` để tính thời gian sửa từ `edit_log`.

## 6. Số đo

**Tập thử nhỏ: 1 clip tiếng Việt (tin thể thao, giọng đọc tin miền Bắc, 41,3 s, khoảng 128 từ) và 1 clip tiếng Anh (25 s). Không khái quát được.**
Cấu hình đo: i5-11400H, int8, beam 5, VAD, `language` đặt cố định. RTF = thời gian nhận dạng / thời lượng audio.

### 6.1 So sánh mô hình (CSV `docs/measurements/20261220_224821_vi-baseline-ref2.csv`)

| Mô hình | WER vi | CER vi | RTF vi | Số cue | % cần xem lại | % CPS > 17 | WER en |
| --- | --- | --- | --- | --- | --- | --- | --- |
| small | 16,2% | 7,6% | 0,28–0,33 | 12 | 33% | 50% | 4,8% |
| medium | 13,1% | 7,6% | 0,67–0,84 | 12 | 33% | 50% | 4,8% |
| **large-v3-turbo** | **7,7%** | **3,2%** | 0,45–0,50 | 13 | 15% | 54% | 7,1% |
| phowhisper-small-ct2 | 101,5% | 77,7% | 1,9–2,1 | 15 | 73% | 60% | — |

- RTF thay đổi giữa các lần chạy (máy không được để rảnh hoàn toàn), nên ghi khoảng giá trị.
- **Bản chép chuẩn đã sửa một lần.** Bản đầu thiếu "chỉ", "thứ", "tỉnh"; cả 4 mô hình đều nghe ra các chữ này, người dùng nghe lại và thêm vào.
  - Số đo theo bản đầu: small 18,9%, medium 15,8%, turbo 10,2% (vẫn còn trong CSV `*_vi-baseline.csv`).
  - Thứ hạng giữa các mô hình không đổi.
- **Lỗi do quy ước viết, có ở mọi mô hình:** bản chép viết "knock-out", lời nói là "nốc ao", nên luôn có 2 lỗi (khoảng 1,5%). Chưa sửa bản chép; xem mục 9.
- **Lỗi còn lại của turbo** (danh sách đầy đủ trong `hyp/`):
  - sự → tự, trọng tài → trọng cài, biên bản → bên bảng, võ → vò;
  - anh → ánh, tụ → tụt, buộc → bộ.
  Đây đều là lỗi gần âm; tên riêng đều đúng.
- **PhoWhisper-small:**
  - (1) Giấy phép BSD-3-Clause, có yêu cầu trích dẫn bài ICLR 2024 Tiny Papers.
  - (2) **Không có dấu câu, không có chữ hoa**; số viết bằng chữ ("tám đòn"); tách tên riêng ("seki hara", "chi ba").
  - (3) Mốc thời gian từng từ lệch ≤ 50 ms so với turbo, nhưng không tách được khoảng lặng.
  - Cuối clip **tự bịa ra khoảng 90 từ vô nghĩa** ("t t tình t…"), vì vậy WER > 100% và chạy chậm.
  - Phần nghe đúng thì chính xác ngang turbo.
  - Không có dấu câu thì điều kiện ngắt "hết câu" của phân đoạn không dùng được, nên đã loại PhoWhisper. Chưa thử PhoWhisper-medium.

### 6.2 Từ điển dự án "Rizin, Sekihara, Hamada, Akira Shibata, Chiba" (WER vi)

| Mô hình | Không có | both | prompt | hotwords |
| --- | --- | --- | --- | --- |
| small | 16,2% | 15,4% | 16,2% | 15,4% |
| large-v3-turbo | 7,7% | 9,2% | 10,0% | 10,8% |

- Với small, từ điển sửa được "Rijin → Rizin" (2 từ).
- Turbo vốn đã viết đúng cả 5 tên, nên gợi ý chỉ làm sai thêm vài từ thường ("mất → mắt", "màng → mạng").
- Chênh lệch ±2 từ (khoảng ±1,6%) nằm trong mức nhiễu của một clip 41 s.
- Kết luận: từ điển có ích khi mô hình viết sai tên riêng. Vẫn giữ mặc định BOTH, vì người dùng chỉ thêm từ khi thấy mô hình viết sai.
- Từ điển làm thời gian nhận dạng tăng khoảng 5%.

### 6.3 Phân đoạn (B3, small)
- 11 → 12 cue; số vi phạm quy tắc vẫn là 0; số cue < 1 s từ 1 xuống 0; cue ngắn nhất từ 833 lên 1 280 ms.
- "Chiba." và "phẫu thuật" không còn bị tách sang cue sau.

### 6.4 Đồng bộ trình phát (NFR-03, vietnamese.mkv 1080p60, phát hết 41 s)
- **Theo khung hình:** phụ đề hiện đúng trên khung chứa `start_ms`. Khung đó bắt đầu sớm hơn `start_ms` 3–13 ms (trung bình 8,1 ms, chưa tới 1 khung 16,7 ms).
- **Theo `positionChanged`:** trễ trung bình 25,6 ms, tối đa 49–60 ms.
- Nhận được 2 477 khung trong 41,3 s, tức 60,0 fps.
- Bấm một dòng khi đang dừng: khung mới hiện sau 30–156 ms (trung bình 87 ms; phụ thuộc khoảng cách tới keyframe).
- Nạp video mất 52–73 ms.

### 6.5 Sửa tay toàn bộ clip 41 s (người dùng, kết quả từ turbo; số liệu cho mục 5.5.2)
- Người dùng tự tạo dự án mới "Bản tin hôm nay". Nhận dạng bằng turbo mất 24 s, ra 13 cue.
- Sửa nội dung 7 lần trên 7/13 dòng, không hoàn tác lần nào.
- **Từ lần sửa đầu tới lần sửa cuối: 100 s (2,4 lần độ dài video).**
- **Tính cả lúc xem lại trước lần sửa đầu (từ khi nhận dạng xong tới lần sửa cuối): khoảng 233 s (5,6 lần).** `edit_log` chỉ ghi lúc có thao tác, nên báo cáo nên nêu cả hai con số.
- WER của phụ đề so với bản chép chuẩn: **7,7% trước khi sửa, 1,5% sau khi sửa** (chỉ còn 2 lỗi "knock-out" do quy ước viết). Không còn dòng nào mang cờ ⚠.
- **Chưa đo thời gian gõ tay phụ đề từ đầu để so sánh.**

## 7. Kiểm tra tay của người dùng
- Đã chọn 4 phương án trong kế hoạch Phần C và quyết định 9 (mô hình mặc định).
- Đã chép bản chuẩn 2 clip, nghe lại và sửa bản chép tiếng Việt.
- Đã sửa toàn bộ clip trong ứng dụng thật (mục 6.5). Việc này cũng kiểm tra luồng: tạo dự án có video → nhận dạng turbo → sửa nội dung → lưu.
- **Chưa thử bằng tay trên giao diện:** tách, gộp, thêm, xóa, dịch mốc, hoàn tác/làm lại, đóng rồi mở lại dự án. Các thao tác này đã có test tự động: 8 lệnh × (làm → hoàn tác → làm lại → hoàn tác → làm lại) qua QUndoStack thật với SQLite thật, và mở lại dự án sau khi sửa.
- Chưa chụp ảnh cho báo cáo. Claude Code đã tự chụp bằng offscreen để kiểm tra màu bảng sáng/tối và phụ đề chồng video.

## 8. Checklist Vòng 2
- [x] WER/CER/RTF của ≥ 3 mô hình trên clip tiếng Việt (4 mô hình), có CSV trong `docs/measurements/`
- [x] Đã chốt mô hình mặc định tiếng Việt (large-v3-turbo), ghi lý do trong CLAUDE.md (quyết định 9)
- [x] Bảng đọc rõ ở giao diện tối và sáng; cột không bị cắt (test tỉ lệ tương phản + ảnh chụp kiểm tra)
- [x] Không còn dự án rỗng khi nhập lỗi (test + chạy thật với `no_audio.mkv`)
- [x] Ca "phẫu | thuật" và "Chiba" có test (dữ liệu thời gian thật) và đã sửa
- [x] Phát video mẫu, phụ đề hiện đúng lúc; bấm dòng tua đúng (đo ở mục 6.4)
- [x] Sửa, tách, gộp, thêm, xóa, dịch mốc đều hoàn tác/làm lại được, đóng mở lại vẫn còn (test tự động; người dùng mới thử tay phần sửa nội dung)
- [x] Sửa xong toàn bộ clip tiếng Việt 41 s và ghi lại thời gian sửa
- [x] pytest xanh (457), devlog cập nhật, commit

Chưa làm, ngoài checklist hoặc là phần "nếu kịp":
- Chưa thêm 2–3 clip tiếng Việt giọng nói thường hoặc giọng miền Nam.
- Chưa thử PhoWhisper-medium.
- Chưa đo thời gian gõ tay từ đầu.

## 9. Hạn chế đã biết / vấn đề cần quyết định ở Vòng 3
1. **Tập thử quá nhỏ:** chỉ một clip tiếng Việt, giọng đọc tin. Kết luận "turbo tốt nhất" và "từ điển không giúp turbo" có thể đổi với giọng nói thường hoặc giọng miền Nam. Nếu muốn Chương 5 có giá trị hơn, cần thêm clip kèm `.ref.txt`. `measure.py` đã chạy được nhiều clip cùng lúc.
2. **Quy ước viết bản chép chuẩn:** nên chốt một quy tắc cho từ mượn, ví dụ "knock-out" hay "nốc ao". Hiện mọi mô hình bị tính 2 lỗi cố định. Đề xuất: ghi theo lời nói ("nốc ao") để WER chỉ đo lỗi nghe.
3. **CPS > 17 ở khoảng 50% cue** của clip đọc tin. Vòng 3 cần quyết định ValidationService xử lý thế nào: chỉ cảnh báo, hay cho phép nới thời gian vào khoảng trống.
4. **Ngắt dòng có thể tách từ ghép** tiếng Việt ("trung | tâm", "đối | thủ"), vì chưa tách từ. Đã ghi từ Vòng 1, để Vòng 3.
5. **Chồng lấn mốc thời gian chỉ được cảnh báo** trong khung sửa (`find_overlaps` đã có sẵn). Kiểm tra đầy đủ để Vòng 3 (ValidationService).
6. **Turbo trả rất ít segment** (2 segment cho 41 s). Phân đoạn dựa vào mốc từng từ nên không ảnh hưởng. Tuy vậy `avg_logprob` và `no_speech_prob` theo segment trở nên quá thô nếu sau này dùng để kiểm tra chất lượng. `needs_review` hiện tính theo xác suất từng từ (p < 0,5), nên không bị ảnh hưởng.
7. **Đóng gói (Vòng 3):**
   - Turbo 1,6 GB cần tải lần đầu (ngoại lệ mạng duy nhất), và phải tính tới khi chạy dạng .exe.
   - `DEFAULT_MODELS_DIR` vẫn tính từ vị trí mã nguồn.
   - Phải đóng gói `schema.sql`.
   - QtMultimedia cần plugin backend FFmpeg của Qt.
   - ffmpeg/ffprobe vẫn lấy từ PATH.
8. **Thời gian sửa:** `edit_stats.py` không thấy thời gian nghe/đọc trước lần sửa đầu, và bỏ các khoảng nghỉ > 120 s. Nếu Chương 5 cần số liệu chuẩn hơn, nên đo bằng đồng hồ ngoài cùng lúc.
9. **QSettings:** khóa cũ `last_model` (Vòng 1) không còn được dùng. Người dùng cũ chọn Tiếng Việt sẽ thấy turbo được chọn sẵn; đây là hành vi mong muốn.

## 10. Đoạn mã nên trích cho báo cáo
- **QUndoCommand (redo/undo):** `app/ui/commands.py`, `CueCommand` (bỏ qua lần redo đầu vì lệnh đã chạy trước `push`) và `ChangeTimingCommand.mergeWith`. Logic làm/hoàn tác nằm ở `app/services/editing_service.py`, `EditingService.apply`.
- **Bisect của trình phát:** `app/services/timeline.py`, `CueTimeline.index_at` (bisect trên `start_ms` cộng max(end) tiền tố). Phần gọi từ giao diện: `app/ui/playback_controller.py`, `PlaybackController.on_time`.
- **Đồng bộ theo khung hình:** `app/ui/widgets/video_panel.py`, phần nối `videoSink().videoFrameChanged`.
- **Một giao dịch cho một lệnh sửa:** `app/infra/storage/sqlite_repository.py`, `apply_cue_changes`.
- **Migration có sao lưu:** `app/infra/storage/migrations.py`, `migrate`.
- **WER:** `app/services/evaluation.py` (Levenshtein hai hàng + truy vết).

---

## Phụ lục: các mục Vòng 2 trong docs/devlog.md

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
