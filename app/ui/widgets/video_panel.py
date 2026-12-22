"""Khung phát video + lớp phụ đề chồng lên video (Vòng 2, C2).

QGraphicsView + QGraphicsVideoItem; phụ đề là QGraphicsTextItem trên khung nền mờ, cỡ chữ tỉ lệ với chiều cao vùng
hiển thị video. Thời điểm khung hình lấy từ ``QVideoSink.videoFrameChanged`` (mỗi khung, ~16 ms ở 60 fps) thay vì
``QMediaPlayer.positionChanged`` (chỉ ~20 lần/giây) — xem docs/KE_HOACH_PHAN_C.md mục 0.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QRectF, QSizeF, Qt, QUrl, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QIcon, QPen, QResizeEvent, QTextOption
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoFrame
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from PySide6.QtWidgets import (
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.ui.formatting import format_clock
from app.ui.widgets.waveform_view import WaveformView

logger = logging.getLogger(__name__)

SUBTITLE_HEIGHT_RATIO = 0.05  # cỡ chữ ≈ 5% chiều cao video
SUBTITLE_BOTTOM_MARGIN_RATIO = 0.06
SUBTITLE_WIDTH_RATIO = 0.9
SUBTITLE_BACKGROUND = QColor(0, 0, 0, 160)
_MIN_FONT_PX = 10


class SubtitleOverlay(QGraphicsRectItem):
    """Khung nền mờ + chữ trắng căn giữa; ẩn khi không có phụ đề."""

    def __init__(self) -> None:
        super().__init__()
        self.setBrush(QBrush(SUBTITLE_BACKGROUND))
        self.setPen(QPen(Qt.PenStyle.NoPen))
        self.setZValue(10)
        self._text = QGraphicsTextItem(self)
        self._text.setDefaultTextColor(QColor(255, 255, 255))
        option = QTextOption(Qt.AlignmentFlag.AlignHCenter)
        option.setWrapMode(QTextOption.WrapMode.WordWrap)
        self._text.document().setDefaultTextOption(option)
        self._video_rect = QRectF()
        self.hide()

    @property
    def text(self) -> str:
        return self._text.toPlainText() if self.isVisible() else ""

    def set_text(self, text: str) -> None:
        if not text:
            self.hide()
            return
        self._text.setPlainText(text)
        self.show()
        self._layout()

    def set_video_rect(self, rect: QRectF) -> None:
        self._video_rect = rect
        self._layout()

    def _layout(self) -> None:
        rect = self._video_rect
        if rect.isEmpty():
            return
        font = QFont()
        font.setPixelSize(max(_MIN_FONT_PX, round(rect.height() * SUBTITLE_HEIGHT_RATIO)))
        self._text.setFont(font)
        max_w = rect.width() * SUBTITLE_WIDTH_RATIO
        self._text.setTextWidth(max_w)  # chỉ xuống dòng thêm khi dòng phụ đề rộng hơn 90% khung video
        doc = self._text.document()
        text_w = min(doc.idealWidth() + 1, max_w)
        text_h = doc.size().height()
        pad = font.pixelSize() * 0.3
        width, height = text_w + 2 * pad, text_h + pad
        x = rect.center().x() - width / 2
        y = rect.bottom() - rect.height() * SUBTITLE_BOTTOM_MARGIN_RATIO - height
        self.setRect(QRectF(x, y, width, height))
        # Văn bản rộng bằng khung chữ để căn giữa từng dòng trong khung.
        self._text.setTextWidth(text_w)
        self._text.setPos(x + pad, y + pad / 2)


class VideoView(QGraphicsView):
    resized = Signal()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 (tên của Qt)
        super().resizeEvent(event)
        self.resized.emit()


class VideoPanel(QWidget):
    """Trình phát. Phát ``frameTimeChanged(ms)`` mỗi khung hình hiển thị."""

    frameTimeChanged = Signal(int)  # noqa: N815 (quy ước tên Signal của Qt) — mốc cuối của khung đang hiện
    loopToggled = Signal(bool)  # noqa: N815

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self._scene.setBackgroundBrush(QBrush(QColor(0, 0, 0)))
        self._view = VideoView(self._scene)
        self._view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._view.setFrameShape(QGraphicsView.Shape.NoFrame)
        # Tối thiểu thấp để cửa sổ (thêm thanh công cụ, dạng sóng, bảng kiểm tra) vẫn vừa màn hình 1080p ở tỉ lệ 150%.
        self._view.setMinimumSize(320, 90)
        self._video = QGraphicsVideoItem()
        self._video.setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatio)
        self._scene.addItem(self._video)
        self.overlay = SubtitleOverlay()
        self._scene.addItem(self.overlay)

        self.player = QMediaPlayer(self)
        self._audio = QAudioOutput(self)
        self.player.setAudioOutput(self._audio)
        self.player.setVideoOutput(self._video)
        self._last_frame_ms = -1
        self._icons: dict[str, QIcon] = {}

        self._play_btn = QPushButton("▶")
        self._play_btn.setToolTip("Phát/Dừng (Space, Ctrl+Space)")
        self._play_btn.setFixedWidth(40)
        self._play_btn.clicked.connect(self.toggle_play)
        self.loop_btn = QPushButton("Lặp dòng")
        self.loop_btn.setCheckable(True)
        self.loop_btn.setToolTip("Lặp lại dòng phụ đề đang chọn")
        self.loop_btn.toggled.connect(self.loopToggled)
        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._slider.setRange(0, 0)
        self._slider.sliderMoved.connect(self.seek)
        self._time = QLabel(self._time_text(0, 0))
        self._time.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        controls = QHBoxLayout()
        controls.setContentsMargins(0, 6, 0, 0)
        controls.setSpacing(8)
        controls.addWidget(self._play_btn)
        controls.addWidget(self.loop_btn)
        controls.addWidget(self._slider, 1)
        controls.addWidget(self._time)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.waveform = WaveformView()  # v1.1, B1: dải dạng sóng dưới video (vẫn thuộc vùng ① của Hình 4.14)
        self.waveform.seekRequested.connect(self.seek)
        layout.addWidget(self._view, 1)
        layout.addWidget(self.waveform)
        layout.addLayout(controls)

        self._view.resized.connect(self._fit)
        self._video.nativeSizeChanged.connect(lambda _size: self._fit())
        self._video.videoSink().videoFrameChanged.connect(self._on_frame)
        self.player.positionChanged.connect(self._on_position)
        self.player.durationChanged.connect(self._on_duration)
        self.player.playbackStateChanged.connect(self._on_state)
        self.player.errorOccurred.connect(self._on_error)
        self.player.mediaStatusChanged.connect(self._on_media_status)
        self.set_controls_enabled(False)

    def set_icons(self, make: Callable[[str], QIcon]) -> None:
        """Biểu tượng theo chủ đề (v1.1): phát/dừng/lặp."""
        self._icons = {name: make(name) for name in ("play", "pause", "repeat")}
        self.loop_btn.setIcon(self._icons["repeat"])
        self._on_state(self.player.playbackState())

    # ------------------------------------------------------------ nguồn

    def set_source(self, path: Path | None) -> None:
        self.player.stop()
        self._last_frame_ms = -1
        self.overlay.set_text("")
        self.player.setSource(QUrl.fromLocalFile(str(path)) if path else QUrl())
        self.set_controls_enabled(path is not None)

    def set_controls_enabled(self, enabled: bool) -> None:
        for w in (self._play_btn, self.loop_btn, self._slider):
            w.setEnabled(enabled)

    @property
    def has_source(self) -> bool:
        return not self.player.source().isEmpty()

    # ------------------------------------------------------------ điều khiển

    def toggle_play(self) -> None:
        if not self.has_source:
            return
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def seek(self, ms: int) -> None:
        if not self.has_source:
            return
        duration = self.player.duration()
        self.player.setPosition(max(0, min(int(ms), duration if duration > 0 else int(ms))))

    def step(self, delta_ms: int) -> None:
        self.seek(self.position_ms + delta_ms)

    @property
    def position_ms(self) -> int:
        """Thời điểm khung hình đang hiện (chính xác hơn ``player.position()``)."""
        return self._last_frame_ms if self._last_frame_ms >= 0 else self.player.position()

    def set_subtitle(self, text: str) -> None:
        self.overlay.set_text(text)

    # ------------------------------------------------------------ nội bộ

    def _fit(self) -> None:
        viewport = self._view.viewport().rect()
        self._scene.setSceneRect(QRectF(viewport))
        self._video.setPos(0, 0)
        self._video.setSize(QSizeF(viewport.size()))
        native = self._video.nativeSize()
        area = QRectF(viewport)
        if native.isValid() and not native.isEmpty():
            scaled = native.scaled(area.size(), Qt.AspectRatioMode.KeepAspectRatio)
            area = QRectF(
                (area.width() - scaled.width()) / 2, (area.height() - scaled.height()) / 2,
                scaled.width(), scaled.height(),
            )  # fmt: skip
        self.overlay.set_video_rect(area)

    def _on_frame(self, frame: QVideoFrame) -> None:
        start_us, end_us = frame.startTime(), frame.endTime()
        if not frame.isValid() or start_us < 0:
            return
        start_ms = start_us // 1000
        if start_ms == self._last_frame_ms:
            return
        self._last_frame_ms = start_ms
        self._time.setText(self._time_text(start_ms, self.player.duration()))
        self.waveform.set_position(start_ms)
        # Khung hình hiện trong [start, end). Tra cue theo mốc CUỐI của khung (end − 1 ms): cue bắt đầu ở giữa khung
        # thì hiện ngay trên khung đó. Tra theo start sẽ lỡ đúng khung khi tua tới start_ms của cue (khung chứa mốc đó
        # có start < start_ms) → màn hình không có phụ đề dù đang đứng ở đầu dòng.
        self.frameTimeChanged.emit(end_us // 1000 - 1 if end_us > start_us else start_ms)

    def _on_position(self, ms: int) -> None:
        if not self._slider.isSliderDown():
            self._slider.setValue(ms)
        self._time.setText(self._time_text(self.position_ms, self.player.duration()))
        if not self.player.hasVideo():  # tệp chỉ có âm thanh: không có khung hình → dùng vị trí
            self.frameTimeChanged.emit(ms)
            self.waveform.set_position(ms)

    def _on_duration(self, ms: int) -> None:
        self._slider.setRange(0, max(0, ms))
        self.waveform.set_duration(ms)
        self._time.setText(self._time_text(self.position_ms, ms))

    def _on_media_status(self, status: QMediaPlayer.MediaStatus) -> None:
        # Ở StoppedState, Qt không giải mã khung khi tua → màn đen, phụ đề không đổi khi bấm dòng.
        # Vừa nạp xong thì chuyển sang PausedState: hiện khung đầu và mọi lần tua đều vẽ khung mới.
        if status == QMediaPlayer.MediaStatus.LoadedMedia and \
                self.player.playbackState() == QMediaPlayer.PlaybackState.StoppedState:
            self.player.pause()

    def _on_state(self, state: QMediaPlayer.PlaybackState) -> None:
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        if self._icons:
            self._play_btn.setText("")
            self._play_btn.setIcon(self._icons["pause" if playing else "play"])
        else:
            self._play_btn.setText("⏸" if playing else "▶")

    def _on_error(self, error: QMediaPlayer.Error, message: str) -> None:
        logger.error("Lỗi trình phát (%s): %s", error, message)
        self._time.setText("Không phát được video này.")

    @staticmethod
    def _time_text(pos: int, duration: int) -> str:
        return f"{format_clock(pos)} / {format_clock(duration)}"
