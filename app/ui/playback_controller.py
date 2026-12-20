"""Điều phối trình phát ↔ dòng thời gian phụ đề ↔ bảng (Vòng 2, C2). Không import infra.

- Mỗi khung hình (``frameTimeChanged``): tìm cue đang hiện bằng ``CueTimeline`` (bisect), cập nhật lớp phụ đề; đổi cue
  → phát ``currentRowChanged(row)`` để bảng chọn đúng dòng (MainWindow chặn vòng lặp chọn dòng → tua).
- Người dùng chọn dòng → ``seek_to_row`` tua tới ``start_ms``.
- "Lặp dòng": tới ``end_ms`` của dòng đang lặp → tua về ``start_ms``.
- Ghi độ lệch hiển thị (thời điểm khung hình đầu tiên hiện phụ đề − ``start_ms``) khi phát liên tục — số đo NFR-03.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from PySide6.QtCore import QObject, Signal, SignalInstance

from app.domain.models import Cue
from app.services.timeline import CueTimeline

CONTINUOUS_MAX_STEP_MS = 100  # hai khung liên tiếp cách nhau hơn mức này → coi là tua, không đo độ lệch


class IPlayerPanel(Protocol):
    frameTimeChanged: SignalInstance  # noqa: N815
    loopToggled: SignalInstance  # noqa: N815

    def set_subtitle(self, text: str) -> None: ...

    def seek(self, ms: int) -> None: ...


class PlaybackController(QObject):
    currentRowChanged = Signal(int)  # noqa: N815 — -1 khi không có cue nào đang hiện

    def __init__(self, panel: IPlayerPanel, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._panel = panel
        self._timeline = CueTimeline()
        self._current: int | None = None
        self._prev_ms: int | None = None
        self._loop = False
        self._loop_cue: Cue | None = None
        self._selected: Cue | None = None  # dòng người dùng chọn gần nhất — dòng sẽ lặp khi bật "Lặp dòng"
        self.latency_samples: list[tuple[int, int]] = []  # (cue_id, frame_ms − start_ms)
        panel.frameTimeChanged.connect(self.on_time)
        panel.loopToggled.connect(self.set_loop)

    # ------------------------------------------------------------ dữ liệu

    def set_cues(self, cues: Sequence[Cue]) -> None:
        self._timeline.set_cues(cues)
        # Giữ dòng đang lặp/đang chọn nếu nó vẫn còn (vd. sau khi sửa giờ) — lấy bản mới theo id.
        self._loop_cue = self._find(self._loop_cue)
        self._selected = self._find(self._selected)
        self._current = None
        if self._prev_ms is not None:
            self.on_time(self._prev_ms)  # cập nhật lại phụ đề ngay (nội dung có thể vừa bị sửa)

    def _find(self, cue: Cue | None) -> Cue | None:
        if cue is None or cue.id is None:
            return None
        i = self._timeline.index_of_id(cue.id)
        return self._timeline.cue(i) if i is not None else None

    @property
    def timeline(self) -> CueTimeline:
        return self._timeline

    @property
    def current_row(self) -> int | None:
        return self._current

    # ------------------------------------------------------------ trình phát → bảng

    def on_time(self, ms: int) -> None:
        if self._loop and self._loop_cue is None and self._current is not None:
            self._loop_cue = self._timeline.cue(self._current)
        if self._loop and self._loop_cue is not None:
            target = CueTimeline.loop_target(ms, self._loop_cue)
            if target is not None and (self._prev_ms is None or self._prev_ms < self._loop_cue.end_ms):
                self._prev_ms = ms
                self._panel.seek(target)
                return
        index = self._timeline.index_at(ms)
        if index != self._current:
            self._current = index
            cue = self._timeline.cue(index) if index is not None else None
            self._panel.set_subtitle(cue.text if cue else "")
            if cue is not None and self._crossed_start(cue, ms):
                self.latency_samples.append((cue.id or 0, ms - cue.start_ms))
            self.currentRowChanged.emit(index if index is not None else -1)
        self._prev_ms = ms

    def _crossed_start(self, cue: Cue, ms: int) -> bool:
        prev = self._prev_ms
        return prev is not None and prev < cue.start_ms <= ms and ms - prev <= CONTINUOUS_MAX_STEP_MS

    # ------------------------------------------------------------ bảng → trình phát

    def seek_to_row(self, row: int) -> None:
        if not 0 <= row < len(self._timeline):
            return
        cue = self._timeline.cue(row)
        self._selected = cue
        if self._loop:
            self._loop_cue = cue
        self._prev_ms = None  # tua: không tính độ lệch, không kích hoạt lặp ngay
        self._panel.seek(cue.start_ms)

    def set_loop(self, enabled: bool) -> None:
        self._loop = enabled
        if not enabled:
            self._loop_cue = None
        elif self._selected is not None:
            self._loop_cue = self._selected
        elif self._current is not None:
            self._loop_cue = self._timeline.cue(self._current)

