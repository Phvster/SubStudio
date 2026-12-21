# Đoạn mã trích cho báo cáo

Số dòng theo tag `v1.0`.

## 1. Điều kiện ngắt dòng phụ đề (FR-07)

`app/services/segmentation.py`, dòng 137–148. Quyết định có chốt dòng trước từ kế tiếp không, theo thứ tự: số ký tự, khoảng lặng, thời lượng, hết câu.

```python
def _should_break(group: Sequence[_Token], token: _Token, rules: SegmentationRules) -> _Break:
    """Có nên ngắt cue trước ``token`` không (``group`` khác rỗng)."""
    last = group[-1]
    if not _fits([t.text for t in group] + [token.text], rules):
        return _Break.CHARS
    if token.start_ms - last.end_ms >= rules.pause_ms:
        return _Break.PAUSE
    if token.end_ms - group[0].start_ms > rules.max_duration_ms:
        return _Break.DURATION
    if _ends_sentence(last.text) and last.end_ms - group[0].start_ms >= rules.min_duration_ms:
        return _Break.SENTENCE
    return _Break.NONE
```

## 2. Kiểm tra chồng lấn và khoảng cách (FR-13, BR-02)

`app/services/validation.py`, dòng 113–120. So mỗi dòng với dòng kế tiếp; chồng lấn là lỗi nghiêm trọng, quá sát chỉ là cảnh báo.

```python
if i + 1 < len(ordered):
    nxt = ordered[i + 1]
    gap = nxt.start_ms - cue.end_ms
    if gap < 0:
        found.append(_issue(cue, OVERLAP, f"Kết thúc sau khi dòng {i + 2} bắt đầu {abs(gap)} ms."))
    elif timing_ok and gap < rules.min_gap_ms:
        found.append(_issue(cue, GAP_TOO_SMALL,
                            f"Cách dòng {i + 2} chỉ {gap} ms (tối thiểu {rules.min_gap_ms} ms)."))  # fmt: skip
```

## 3. Tìm dòng đang hiện (FR-08)

`app/services/timeline.py`, dòng 39–47. Tìm kiếm nhị phân theo mốc bắt đầu, lùi lại khi có chồng lấn.

```python
def index_at(self, ms: int) -> int | None:
    """Chỉ số cue đang hiện tại ``ms`` hoặc ``None`` (khoảng trống). Nếu có chồng lấn: cue bắt đầu muộn nhất thắng,
    rồi lùi lại tìm cue trước còn đang hiện (chồng lấn chỉ cảnh báo ở Vòng 2 nên vẫn phải hiện đúng)."""
    i = bisect_right(self._starts, ms) - 1
    while i >= 0 and self._max_end[i] > ms:  # không chồng lấn: chỉ xét đúng một cue
        if ms < self._cues[i].end_ms:
            return i
        i -= 1
    return None
```

## 4. Đồng bộ theo khung hình (FR-08, NFR-03)

`app/ui/widgets/video_panel.py`, dòng 225–237. Phát tín hiệu theo mốc cuối của khung hình thay vì vị trí phát, vốn chỉ cập nhật khoảng 20 lần mỗi giây.

```python
def _on_frame(self, frame: QVideoFrame) -> None:
    start_us, end_us = frame.startTime(), frame.endTime()
    if not frame.isValid() or start_us < 0:
        return
    start_ms = start_us // 1000
    if start_ms == self._last_frame_ms:
        return
    self._last_frame_ms = start_ms
    self._time.setText(self._time_text(start_ms, self.player.duration()))
    # Khung hình hiện trong [start, end). Tra cue theo mốc CUỐI của khung (end − 1 ms): cue bắt đầu ở giữa khung
    # thì hiện ngay trên khung đó. Tra theo start sẽ lỡ đúng khung khi tua tới start_ms của cue (khung chứa mốc đó
    # có start < start_ms) → màn hình không có phụ đề dù đang đứng ở đầu dòng.
    self.frameTimeChanged.emit(end_us // 1000 - 1 if end_us > start_us else start_ms)
```

## 5. Lệnh hoàn tác (FR-11)

`app/ui/commands.py`, dòng 21–35. Lần redo đầu bị bỏ qua vì lệnh đã được áp dụng trước khi đưa vào QUndoStack.

```python
class CueCommand(QUndoCommand):
    def __init__(self, applier: Applier, applied: CueChange) -> None:
        super().__init__(applied.label)
        self._apply = applier
        self.change = applied
        self._skip_first_redo = True

    def redo(self) -> None:
        if self._skip_first_redo:
            self._skip_first_redo = False
            return
        self.change = self._apply(self.change, Action.REDO)

    def undo(self) -> None:
        self._apply(self.change, Action.UNDO)
```

## 6. Giao dịch CSDL (FR-16, NFR-04)

`app/infra/storage/sqlite_repository.py`, dòng 157–166. Mọi thao tác ghi chạy trong một giao dịch; lỗi bất kỳ thì trả lại toàn bộ.

```python
def _tx(self) -> Iterator[sqlite3.Connection]:
    """Một giao dịch: lỗi bất kỳ → ROLLBACK toàn bộ."""
    with self._lock:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield self._conn
        except BaseException:
            self._conn.execute("ROLLBACK")
            raise
        self._conn.execute("COMMIT")
```
