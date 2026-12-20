# Kế hoạch Phần C — Trình phát và biên tập (Vòng 2, Prompt C1)

## 0. Kiểm tra trước: QMediaPlayer có phát được samples/*.mkv không?

Đã kiểm tra bằng PySide6 6.12.1 (backend FFmpeg của Qt Multimedia), không cần libVLC:

| Tệp | Nạp | Thời lượng | Video/Audio | Khung hình giải mã trong 3 s | Tua tới 20 s | Lỗi |
|---|---|---|---|---|---|---|
| vietnamese.mkv (h264 1080p60) | 73 ms | 41 317 ms | có / có | 172 (~57 fps) | 22 ms | không |
| english.mkv | 52 ms | 25 367 ms | có / có | 171 | 21 ms | không |
| silent.mkv | 52 ms | 89 817 ms | có / có | 171 | 22 ms | không |
| no_audio.mkv | 52 ms | 41 317 ms | có / không | 180 | 21 ms | không |

**Phát hiện quan trọng:** `QMediaPlayer.positionChanged` chỉ bắn ~20 lần/giây (mỗi ~50 ms). Nếu đổi phụ đề theo tín hiệu này,
phụ đề có thể hiện trễ tới 50 ms. Vì vậy đồng bộ phụ đề sẽ dùng **thời điểm của từng khung hình**
(`QGraphicsVideoItem.videoSink().videoFrameChanged` → `frame.startTime()`, ~16 ms ở 60 fps); `positionChanged` chỉ dùng để
cập nhật thanh thời gian.

## 1. Bố cục màn hình

```
┌───────────────────────────────────────────────────────────────────────────────┐
│ Menu: Tệp · Chỉnh sửa (Hoàn tác/Làm lại…) · Dự án · Cài đặt                     │
├──────────────────────────────────┬────────────────────────────────────────────┤
│ VideoPanel                       │ Bảng phụ đề (CueTableModel, đã có)           │
│  ┌────────────────────────────┐  │  STT ⚠ Bắt đầu Kết thúc Thời lượng CPS Nội  │
│  │  video (QGraphicsVideoItem)│  │  … dòng đang phát được chọn + cuộn tới …     │
│  │  ┌──────────────────────┐  │  │                                             │
│  │  │ phụ đề (nền mờ)      │  │  │                                             │
│  └──┴──────────────────────┴──┘  │                                             │
│ [▶] [⟲ lặp dòng] ──●───────── 00:00:12,345 / 00:00:41,317                      │
├──────────────────────────────────┴────────────────────────────────────────────┤
│ CueEditorPanel: [ô nội dung — đếm ký tự từng dòng, đỏ khi > 42]                 │
│ Bắt đầu [00:00:12,000] [−100][+100][ [ ]   Kết thúc [..] [−100][+100][ ] ]      │
│ [Tách Ctrl+T] [Gộp với dòng sau Ctrl+M] [Thêm dòng tại vị trí phát] [Xóa]       │
├───────────────────────────────────────────────────────────────────────────────┤
│ Thanh trạng thái: thông điệp · tiến trình · Hủy                                │
└───────────────────────────────────────────────────────────────────────────────┘
```
- Hai QSplitter (ngang: video | bảng; dọc: phần trên | khung sửa). Kích thước splitter lưu bằng QSettings.
- Nút "Nhập video…"/"Tạo phụ đề…" giữ ở hàng trên cùng như hiện tại.

## 2. Các lớp mới (theo 4 lớp; phụ thuộc chỉ đi xuống)

| Lớp | Tầng | Vai trò |
|---|---|---|
| `domain/editing.py`: `split_cue`, `merge_cues`, `shift_cues`, `clamp_timing` | domain (thuần) | Logic sửa cue: tách theo word timestamps nếu có, không thì theo tỷ lệ ký tự; gộp hai cue liền kề; dịch mốc (không âm, không vượt thời lượng video) |
| `services/timeline.py`: `CueTimeline` | services (thuần, không Qt) | Danh sách `start_ms` đã sắp xếp; `index_at(ms)` bằng `bisect`; `loop_target(pos, cue)` cho "Lặp dòng hiện tại" |
| `services/editing_service.py`: `EditingService` | services | `apply(ctx, removed_ids, upserts)` lưu trong MỘT giao dịch; cấp id mới; đặt `source`/cờ đã sửa theo quy tắc ở mục 4 |
| `IProjectRepository.apply_cue_changes(removed_ids, upserts)` | infra/storage | Xóa + chèn/cập nhật cue (giữ nguyên id khi làm lại) trong một giao dịch. Segment/word không bao giờ bị chạm |
| `ui/widgets/video_panel.py`: `VideoPanel` | ui | QGraphicsView + QGraphicsVideoItem + `SubtitleOverlay` (QGraphicsTextItem trên khung nền mờ, cỡ chữ ≈ 5% chiều cao video, tự co giãn); nút điều khiển; phát tín hiệu `frameTime(ms)` |
| `ui/playback_controller.py`: `PlaybackController` | ui (không import infra) | Nối VideoPanel ↔ CueTimeline ↔ bảng: đổi phụ đề, chọn dòng; bấm dòng → tua tới `start_ms`; lặp dòng |
| `ui/commands.py`: các QUndoCommand | ui | Chỉ giữ ảnh chụp cue trước/sau và gọi `EditingService.apply` |
| `ui/widgets/cue_editor.py`: `CueEditorPanel` | ui | Khung sửa dòng (C4) |
| `ui/dialogs/retranscribe_dialog.py` | ui | Cảnh báo nhận dạng lại khi đã có chỉnh sửa (C4) |

## 3. Các QUndoCommand và cách lưu

Mỗi lệnh lưu **ảnh chụp** (bản sao `Cue`) trước và sau: `redo()` = `apply(xóa các id của "trước", ghi các cue "sau")`,
`undo()` = điều ngược lại. Mỗi lần redo/undo là MỘT giao dịch SQLite → đóng app lúc nào cũng không mất hay hỏng dữ liệu.
Id của cue mới (Thêm/Tách) được cấp ở lần redo đầu tiên rồi giữ cố định, nên undo → redo trả lại đúng id.

| Lệnh | Trước → Sau | Ghi chú |
|---|---|---|
| `EditTextCommand` | 1 cue → 1 cue (văn bản mới) | Áp dụng khi bấm Ctrl+Enter (xem quyết định Q4) |
| `ChangeTimingCommand` | 1 cue → 1 cue | Các lần ±100 ms liên tiếp trên cùng dòng được **gộp** thành một bước hoàn tác (`mergeWith`) |
| `SplitCueCommand` | 1 → 2 | Tách tại vị trí con trỏ; mốc chia = mốc từ của từ đầu tiên ở nửa sau nếu có word timestamps, không thì theo tỷ lệ ký tự |
| `MergeCuesCommand` | 2 liền kề → 1 | Văn bản nối bằng dấu cách; start = start đầu, end = end sau |
| `InsertCueCommand` | 0 → 1 | Tại vị trí phát, dài mặc định 2 s, cắt bớt để không chồng dòng sau |
| `DeleteCueCommand` | 1 → 0 | |
| `ShiftTimingCommand` | n → n | Dịch tất cả hoặc các dòng chọn; không cho mốc < 0 |

- Phím tắt: Ctrl+Z / Ctrl+Y (menu Chỉnh sửa có nhãn "Hoàn tác: Sửa nội dung dòng 5"…), Ctrl+Enter, Ctrl+T, Ctrl+M, `[` `]`.
- Lịch sử hoàn tác chỉ nằm trong bộ nhớ (mất khi đóng dự án); bản thân các sửa đổi thì đã lưu ngay.
  Nhận dạng lại hoặc mở dự án khác → xóa lịch sử hoàn tác.
- Chặn ngay `start >= end`; chồng lấn chỉ cảnh báo (tô màu/ghi ở thanh trạng thái), kiểm tra đầy đủ để Vòng 3.

## 4. Đánh dấu cue đã sửa — đề xuất (chờ chốt, câu Q1)

Lược đồ v3 thêm cột `cue.edited_at INTEGER NULL` (epoch ms lần sửa cuối, NULL = chưa sửa) và trường `Cue.edited_at`.
- Sửa nội dung (EditText) và Thêm dòng → `source = manual`.
- Chỉ sửa giờ / dịch mốc / tách / gộp → giữ `source` (vẫn là chữ do AI nhận dạng), đặt `edited_at`.
- Hoàn tác trả lại đúng cả `source` lẫn `edited_at` cũ (vì lệnh lưu ảnh chụp).
- Nhận dạng lại (C4) cảnh báo khi có cue `manual` HOẶC có `edited_at`.

Kèm theo (đề xuất): bảng nhật ký `edit_log(at_ms, command, cue_count)` ghi mỗi lần làm/hoàn tác → tính được thời gian
và số thao tác sửa clip 41 s cho mục 5.5.2 mà không cần bấm giờ tay.

## 5. Đo đạc dự kiến

- C2 / NFR-03: với mỗi lần đổi phụ đề, ghi `(thời điểm khung hình hiện phụ đề − start_ms)`; báo cáo trung bình và lớn nhất
  trên ≥ 10 cue (kỳ vọng ≤ 1 khung hình ≈ 17 ms ở 60 fps). Ghi thêm độ trễ tua (bấm dòng → khung hình mới), hiện ~22 ms.
- C4 / 5.5.2: thời gian sửa xong toàn bộ clip tiếng Việt 41 s (bạn tự sửa; số liệu lấy từ `edit_log`).

## 6. Thứ tự làm và test — ĐÃ LÀM C2, C3, C4 (xem devlog)

1. C2: `CueTimeline` + test (bisect: trước cue đầu, đúng mốc start, đúng mốc end — end là mốc loại trừ, khoảng trống giữa
   cue, sau cue cuối); `VideoPanel`, `PlaybackController`; test offscreen với video sinh bằng lavfi (đánh dấu `integration`).
2. C3: `domain/editing.py` + test thuần; migration v3 + `apply_cue_changes` + test giao dịch; từng QUndoCommand: test
   redo → undo → redo, đóng/mở lại CSDL vẫn đúng.
3. C4: `CueEditorPanel`, hộp thoại nhận dạng lại (tùy chọn "Xuất bản hiện tại ra SRT trước khi thay", mặc định bật).

## 7. Các quyết định — ĐÃ CHỐT (2026-12-20): cả Q1–Q4 chọn phương án (a); ghi trong CLAUDE.md

- **Q1 — Đánh dấu cue đã sửa:** (a) đề xuất ở mục 4: cột `edited_at`, chỉ sửa nội dung/thêm dòng mới chuyển `manual`;
  hoặc (b) mọi sửa đổi đều chuyển `source = manual` (đơn giản, không cần cột mới, nhưng mất thông tin "chữ vẫn của AI").
- **Q2 — Cờ ⚠ needs_review:** (a) tự tắt khi người dùng sửa nội dung dòng đó, kèm nút "Đánh dấu đã xem" để tắt mà không
  sửa; hoặc (b) chỉ tắt bằng nút.
- **Q3 — Phím Space:** (a) Space = phát/dừng khi KHÔNG gõ trong ô chữ, thêm Ctrl+Space dùng được ở mọi nơi; hoặc (b) chỉ Space.
- **Q4 — Khi nào sửa nội dung được lưu:** (a) Ctrl+Enter, và tự lưu khi chuyển sang dòng khác (tránh mất chữ đã gõ);
  hoặc (b) chỉ Ctrl+Enter (chuyển dòng khi chưa lưu → bỏ thay đổi).
- Mặc định nếu không có ý kiến khác: bố cục như mục 1; lịch sử hoàn tác chỉ trong bộ nhớ; có bảng `edit_log`.
