"""Dải dạng sóng (v1.1, B1): đỉnh biên độ, toạ độ, kéo mép khối."""

from __future__ import annotations

import os
import wave
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.domain.models import Cue  # noqa: E402
from app.infra.media.waveform import peaks_of, read_peaks  # noqa: E402
from app.services.waveform_service import Waveform  # noqa: E402
from app.ui.widgets.waveform_view import Hit, WaveformView, clamp_edge  # noqa: E402


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])  # type: ignore[return-value]


def test_peaks_of_groups_and_pads() -> None:
    s = np.array([0.1, -0.5, 0.2, 0.9, -0.3], dtype=np.float32)
    assert peaks_of(s, 2).tolist() == pytest.approx([0.5, 0.9, 0.3])
    assert peaks_of(np.zeros(0, dtype=np.float32), 4).size == 0


def test_read_peaks_from_wav(vn_dir: Path) -> None:
    path = vn_dir / "âm thanh.wav"
    rate = 16_000
    samples = np.zeros(rate, dtype="<i2")  # 1 s im lặng …
    samples[8_000:8_160] = 16_384  # … có một tiếng gõ 10 ms ở giây 0,5
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(samples.tobytes())
    peaks = read_peaks(path, 10)
    assert peaks.size == 100 and peaks[50] == pytest.approx(0.5) and peaks[:50].max() == 0
    wf = Waveform(peaks, 10)
    assert wf.duration_ms == 1000 and wf.max_between(495, 505) == pytest.approx(0.5) and wf.max_between(0, 400) == 0


def test_clamp_edge() -> None:
    cue = Cue(1, 1_000, 2_000, "x")
    assert clamp_edge(cue, "start", -50, 10_000) == (0, 2_000)
    assert clamp_edge(cue, "start", 1_950, 10_000) == (1_900, 2_000)  # giữ ≥ 100 ms
    assert clamp_edge(cue, "end", 1_020, 10_000) == (1_000, 1_100)
    assert clamp_edge(cue, "end", 99_999, 10_000) == (1_000, 10_000)  # không quá cuối video


def _view(qapp) -> WaveformView:
    v = WaveformView()
    v.resize(1000, 70)  # 20 s / 1000 px → 20 ms mỗi điểm ảnh
    v.set_duration(60_000)
    v.set_cues([Cue(1, 1_000, 3_000, "một"), Cue(2, 5_000, 6_000, "hai")])
    return v


def test_coordinates_and_hit(qapp) -> None:
    v = _view(qapp)
    assert v.ms_to_x(1_000) == 50 and v.x_to_ms(250) == 5_000
    assert v.hit(52) == Hit(v._cues[0], "start") and v.hit(149) == Hit(v._cues[0], "end")
    assert v.hit(100).edge is None and v.hit(100).cue.id == 1
    assert v.hit(200) is None
    v.set_position(25_000)  # ra ngoài cửa sổ → lật trang
    assert v.view_start == 23_000


def test_drag_edge_emits_once_on_release(qapp) -> None:
    v = _view(qapp)
    edits: list[tuple] = []
    seeks: list[int] = []
    v.timingEdited.connect(lambda i, s, e: edits.append((i, s, e)))
    v.seekRequested.connect(seeks.append)
    QTest.mousePress(v, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(150, 30))  # mép cuối dòng 1
    QTest.mouseMove(v, QPoint(170, 30))
    QTest.mouseMove(v, QPoint(190, 30))
    assert edits == []
    QTest.mouseRelease(v, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(190, 30))
    assert edits == [(1, 1_000, 3_800)] and seeks == []
    QTest.mouseClick(v, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(400, 30))  # chỗ trống
    assert seeks == [8_000] and len(edits) == 1


def test_wheel_zoom_limits(qapp) -> None:
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QWheelEvent

    v = _view(qapp)
    for _ in range(30):
        ev = QWheelEvent(QPointF(500, 30), QPointF(500, 30), QPoint(0, 0), QPoint(0, 120), Qt.MouseButton.NoButton,
                         Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)  # fmt: skip
        v.wheelEvent(ev)
    assert v.span == 5_000
    v.grab()  # vẽ không lỗi
