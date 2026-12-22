"""Dải dạng sóng âm thanh dưới video (v1.1, B1).

* Vẽ đỉnh biên độ trong một cửa sổ thời gian (mặc định 20 s, lăn chuột để phóng to/thu nhỏ 5–120 s); tự cuộn theo vị trí phát.
* Các dòng phụ đề là khối màu; bấm khối → chọn dòng; bấm chỗ trống → tua tới đó.
* Kéo MÉP khối → đổi mốc bắt đầu/kết thúc; thả chuột mới phát ``timingEdited`` một lần → MainWindow sửa qua lệnh hoàn tác
  được (cùng đường với ``[`` ``]``). Không chặn chồng lấn ở đây: bảng kiểm tra lỗi báo như mọi chỗ khác.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen, QWheelEvent
from PySide6.QtWidgets import QSizePolicy, QWidget

from app.domain.models import Cue
from app.services.waveform_service import Waveform
from app.ui.theme import current_theme

EDGE_PX = 6  # vùng bắt mép khối (điểm ảnh mỗi bên)
MIN_CUE_MS = 100
MIN_SPAN_MS, DEFAULT_SPAN_MS, MAX_SPAN_MS = 5_000, 20_000, 120_000


@dataclass(frozen=True)
class Hit:
    cue: Cue
    edge: str | None  # "start" | "end" | None (thân khối)


def clamp_edge(cue: Cue, edge: str, ms: int, duration_ms: int | None) -> tuple[int, int]:
    """Mốc mới khi kéo mép: giữ thời lượng ≥ 100 ms, không âm, không quá cuối video."""
    if edge == "start":
        return max(0, min(ms, cue.end_ms - MIN_CUE_MS)), cue.end_ms
    upper = duration_ms if duration_ms else ms
    return cue.start_ms, min(max(ms, cue.start_ms + MIN_CUE_MS), max(upper, cue.start_ms + MIN_CUE_MS))


class WaveformView(QWidget):
    seekRequested = Signal(int)  # noqa: N815
    cueClicked = Signal(object)  # noqa: N815 — id cue
    timingEdited = Signal(object, int, int)  # noqa: N815 — id cue, start_ms, end_ms

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(40)  # thấp được khi cửa sổ chật (xem VideoPanel)
        self.setMaximumHeight(84)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)
        self.setToolTip("Bấm để tua · bấm khối để chọn dòng · kéo mép khối để đổi mốc · lăn chuột để phóng to/thu nhỏ")
        self._wave: Waveform | None = None
        self._cues: list[Cue] = []
        self._duration_ms = 0
        self._selected: int | None = None
        self._position = 0
        self.view_start = 0
        self.span = DEFAULT_SPAN_MS
        self._drag: tuple[Cue, str] | None = None
        self._preview: tuple[int, int] | None = None
        self._status = "Chưa có dạng sóng."

    # ------------------------------------------------------------ dữ liệu

    def set_waveform(self, wave: Waveform | None, status: str = "") -> None:
        self._wave = wave
        self._status = status
        if wave is not None:
            self._duration_ms = max(self._duration_ms, wave.duration_ms)
        self.update()

    def set_duration(self, duration_ms: int) -> None:
        self._duration_ms = max(0, duration_ms)
        self.update()

    def set_cues(self, cues: Sequence[Cue]) -> None:
        self._cues = list(cues)
        if self._drag is not None and all(c.id != self._drag[0].id for c in self._cues):
            self._drag, self._preview = None, None
        self.update()

    def set_selected(self, cue_id: int | None) -> None:
        self._selected = cue_id
        self.update()

    def set_position(self, ms: int) -> None:
        self._position = max(0, ms)
        if not self.view_start <= self._position < self.view_start + self.span:
            self.view_start = max(0, self._position - self.span // 10)  # lật trang, giữ 10% phía trước
        self.update()

    @property
    def has_waveform(self) -> bool:
        return self._wave is not None

    # ------------------------------------------------------------ toạ độ

    def ms_to_x(self, ms: int) -> float:
        return (ms - self.view_start) * self.width() / self.span

    def x_to_ms(self, x: float) -> int:
        return max(0, round(self.view_start + x * self.span / max(1, self.width())))

    def hit(self, x: float) -> Hit | None:
        """Mép khối được ưu tiên hơn thân khối (để kéo được cả khi hai khối sát nhau)."""
        best: Hit | None = None
        for cue in self._cues:
            x0, x1 = self.ms_to_x(cue.start_ms), self.ms_to_x(cue.end_ms)
            if abs(x - x0) <= EDGE_PX:
                return Hit(cue, "start")
            if abs(x - x1) <= EDGE_PX:
                return Hit(cue, "end")
            if x0 < x < x1:
                best = Hit(cue, None)
        return best

    # ------------------------------------------------------------ chuột

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (tên của Qt)
        if event.button() != Qt.MouseButton.LeftButton:
            return
        x = event.position().x()
        h = self.hit(x)
        if h is not None and h.edge is not None:
            self._drag = (h.cue, h.edge)
            self._preview = (h.cue.start_ms, h.cue.end_ms)
            self.cueClicked.emit(h.cue.id)
            return
        if h is not None:
            self.cueClicked.emit(h.cue.id)
        self.seekRequested.emit(self.x_to_ms(x))

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        x = event.position().x()
        if self._drag is not None:
            cue, edge = self._drag
            self._preview = clamp_edge(cue, edge, self.x_to_ms(x), self._duration_ms or None)
            self.update()
            return
        h = self.hit(x)
        shape = Qt.CursorShape.SizeHorCursor if h is not None and h.edge else Qt.CursorShape.PointingHandCursor
        self.setCursor(shape)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._drag is None or event.button() != Qt.MouseButton.LeftButton:
            return
        cue, _edge = self._drag
        preview = self._preview
        self._drag, self._preview = None, None
        self.update()
        if preview is not None and preview != (cue.start_ms, cue.end_ms):
            self.timingEdited.emit(cue.id, preview[0], preview[1])

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        steps = event.angleDelta().y() / 120
        if not steps:
            return
        anchor = self.x_to_ms(event.position().x())
        new_span = int(min(MAX_SPAN_MS, max(MIN_SPAN_MS, self.span * (0.8**steps))))
        ratio = event.position().x() / max(1, self.width())
        self.span = new_span
        self.view_start = max(0, round(anchor - ratio * new_span))
        self.update()

    # ------------------------------------------------------------ vẽ

    def paintEvent(self, _event: QPaintEvent) -> None:  # noqa: N802
        t = current_theme()
        p = QPainter(self)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor(t.base))
        mid = h / 2
        # Khối phụ đề (dưới sóng).
        accent = QColor(t.accent)
        for cue in self._cues:
            start, end = (self._preview if self._drag and self._drag[0].id == cue.id and self._preview
                          else (cue.start_ms, cue.end_ms))  # fmt: skip
            x0, x1 = self.ms_to_x(start), self.ms_to_x(end)
            if x1 < 0 or x0 > w:
                continue
            selected = cue.id == self._selected
            fill = QColor(accent)
            fill.setAlpha(90 if selected else 45)
            rect = QRectF(x0, 2, max(1.0, x1 - x0), h - 4)
            p.fillRect(rect, fill)
            p.setPen(QPen(accent, 2 if selected else 1))
            p.drawLine(QPointF(x0, 2), QPointF(x0, h - 2))
            p.drawLine(QPointF(x1, 2), QPointF(x1, h - 2))
        # Sóng.
        wave = self._wave
        if wave is not None and wave.peaks.size:
            p.setPen(QPen(QColor(t.muted), 1))
            ms_per_px = self.span / max(1, w)
            for x in range(w):
                start_ms = int(self.view_start + x * ms_per_px)
                amp = wave.max_between(start_ms, int(start_ms + ms_per_px) + 1)
                half = max(0.5, amp * (mid - 3))
                p.drawLine(QPointF(x + 0.5, mid - half), QPointF(x + 0.5, mid + half))
        else:
            p.setPen(QColor(t.muted))
            p.drawText(self.rect(), int(Qt.AlignmentFlag.AlignCenter), self._status)
        # Vị trí phát.
        px = self.ms_to_x(self._position)
        if 0 <= px <= w:
            p.setPen(QPen(QColor(t.danger), 2))
            p.drawLine(QPointF(px, 0), QPointF(px, h))
        p.setPen(QPen(QColor(t.border), 1))
        p.drawRect(0, 0, w - 1, h - 1)
        p.end()
