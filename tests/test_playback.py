"""Trình phát + đồng bộ phụ đề (Vòng 2, C2): PlaybackController với panel giả; VideoPanel với video thật (lavfi)."""

from __future__ import annotations

import os
import time
from collections.abc import Callable

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import QObject, Signal  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.domain.models import Cue  # noqa: E402
from app.ui.playback_controller import PlaybackController  # noqa: E402

CUES = [Cue(1, 1_000, 2_000, "một"), Cue(2, 2_000, 3_500, "hai\ndòng hai"), Cue(3, 5_000, 6_000, "ba")]


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])  # type: ignore[return-value]


def wait_until(cond: Callable[[], bool], timeout_s: float = 10.0) -> None:
    deadline = time.monotonic() + timeout_s
    while not cond():
        QApplication.processEvents()
        time.sleep(0.005)
        if time.monotonic() > deadline:
            raise AssertionError("Hết thời gian chờ")


class FakePanel(QObject):
    frameTimeChanged = Signal(int)  # noqa: N815
    loopToggled = Signal(bool)  # noqa: N815

    def __init__(self) -> None:
        super().__init__()
        self.subtitle = ""
        self.seeks: list[int] = []

    def set_subtitle(self, text: str) -> None:
        self.subtitle = text

    def seek(self, ms: int) -> None:
        self.seeks.append(ms)


@pytest.fixture
def ctl(qapp):
    panel = FakePanel()
    controller = PlaybackController(panel)
    controller.set_cues(CUES)
    rows: list[int] = []
    controller.currentRowChanged.connect(rows.append)
    return panel, controller, rows


def _play(panel: FakePanel, start: int, end: int, step: int = 17) -> None:
    for ms in range(start, end, step):
        panel.frameTimeChanged.emit(ms)


def test_subtitle_and_row_follow_playback(ctl) -> None:
    panel, controller, rows = ctl
    seen: list[str] = []
    panel.set_subtitle = lambda text: (seen.append(text), setattr(panel, "subtitle", text))  # type: ignore[method-assign]
    _play(panel, 0, 7_000)
    assert seen == ["một", "hai\ndòng hai", "", "ba", ""]  # khoảng trống 3,5–5 s → không phụ đề
    assert rows == [0, 1, -1, 2, -1]


def test_display_latency_within_one_frame(ctl) -> None:
    panel, controller, _ = ctl
    _play(panel, 0, 7_000, step=17)  # ~60 fps
    assert [cue_id for cue_id, _ in controller.latency_samples] == [1, 2, 3]
    assert all(0 <= lag < 17 for _, lag in controller.latency_samples)


def test_seek_does_not_count_as_latency(ctl) -> None:
    panel, controller, _ = ctl
    panel.frameTimeChanged.emit(0)
    panel.frameTimeChanged.emit(5_500)  # nhảy cóc (tua) vào giữa cue 3
    assert panel.subtitle == "ba" and controller.latency_samples == []


def test_seek_to_row(ctl) -> None:
    panel, controller, _ = ctl
    controller.seek_to_row(1)
    controller.seek_to_row(99)  # ngoài phạm vi → bỏ qua
    assert panel.seeks == [2_000]


def test_loop_current_row(ctl) -> None:
    panel, controller, _ = ctl
    controller.seek_to_row(0)
    panel.loopToggled.emit(True)
    _play(panel, 1_000, 2_100, step=20)
    assert panel.seeks == [1_000, 1_000]  # tua về đầu dòng đúng một lần khi chạm end_ms
    panel.loopToggled.emit(False)
    _play(panel, 1_000, 2_100, step=20)
    assert panel.seeks == [1_000, 1_000]


def test_loop_follows_selected_row(ctl) -> None:
    panel, controller, _ = ctl
    panel.loopToggled.emit(True)
    controller.seek_to_row(2)
    _play(panel, 5_000, 6_100, step=20)
    assert panel.seeks == [5_000, 5_000]


def test_set_cues_refreshes_current_subtitle(ctl) -> None:
    panel, controller, _ = ctl
    panel.frameTimeChanged.emit(1_500)
    assert panel.subtitle == "một"
    controller.set_cues([Cue(1, 1_000, 2_000, "một (đã sửa)"), *CUES[1:]])
    assert panel.subtitle == "một (đã sửa)"  # sửa nội dung → lớp phụ đề cập nhật ngay, không chờ khung sau


# ---------------------------------------------------------------- VideoPanel với video thật


@pytest.mark.integration
def test_video_panel_plays_and_overlays_subtitles(qapp, make_media) -> None:
    from app.ui.widgets.video_panel import VideoPanel

    video = make_media("phát thử.mp4", seconds=3.0)
    panel = VideoPanel()
    panel.resize(640, 400)
    panel.show()
    controller = PlaybackController(panel)
    controller.set_cues([Cue(1, 0, 1_000, "Xin chào"), Cue(2, 1_000, 2_500, "Phụ đề thứ hai")])
    frames: list[int] = []
    panel.frameTimeChanged.connect(frames.append)

    panel.set_source(video)
    panel.toggle_play()
    wait_until(lambda: frames and frames[-1] >= 1_200, timeout_s=15)
    assert panel.overlay.text == "Phụ đề thứ hai"
    rect, area = panel.overlay.rect(), panel.overlay._video_rect
    assert area.contains(rect)  # khung chữ nằm trong vùng video (không tràn ra viền đen)
    panel.player.pause()

    panel.seek(200)  # tua khi đang dừng vẫn cập nhật phụ đề
    wait_until(lambda: panel.overlay.text == "Xin chào", timeout_s=5)
    panel.set_source(None)
    assert not panel.has_source and panel.overlay.text == ""
    panel.close()


@pytest.mark.integration
def test_overlay_font_scales_with_view(qapp, make_media) -> None:
    from app.ui.widgets.video_panel import VideoPanel

    panel = VideoPanel()
    panel.set_subtitle("Chữ")
    sizes = []
    for w, h in ((480, 300), (960, 600)):
        panel.resize(w, h)
        panel.show()
        QApplication.processEvents()
        panel._fit()
        sizes.append(panel.overlay._text.font().pixelSize())
    assert sizes[1] > sizes[0]
    panel.close()


@pytest.mark.integration
def test_seek_before_first_play_shows_frame_and_subtitle(qapp, make_media) -> None:
    """Lỗi gặp khi chụp màn hình: chưa bấm phát (StoppedState) → tua không vẽ khung, phụ đề không hiện."""
    from app.ui.widgets.video_panel import VideoPanel

    video = make_media("phát thử.mp4", seconds=3.0)
    panel = VideoPanel()
    panel.resize(640, 400)
    panel.show()
    controller = PlaybackController(panel)
    # Cue bắt đầu ở mốc KHÔNG trùng mốc khung hình (25 fps → khung 40 ms): 1 010 nằm giữa khung [1 000, 1 040).
    controller.set_cues([Cue(1, 0, 1_000, "Xin chào"), Cue(2, 1_010, 2_500, "Phụ đề thứ hai")])
    panel.set_source(video)
    wait_until(lambda: panel.player.playbackState().name == "PausedState", timeout_s=10)
    controller.seek_to_row(1)
    wait_until(lambda: panel.overlay.text == "Phụ đề thứ hai", timeout_s=5)
    assert panel.position_ms <= 1_010  # khung đang hiện bắt đầu trước start_ms nhưng chứa start_ms
    panel.set_source(None)
    panel.close()
