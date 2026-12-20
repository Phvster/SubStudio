"""Dòng thời gian phụ đề: tìm cue đang hiện tại một thời điểm (thuần Python, không Qt) — Vòng 2, C2.

Cue hiện trong nửa khoảng ``[start_ms, end_ms)``: tại đúng ``end_ms`` cue đã tắt (khớp cách trình phát SRT xử lý và
để hai cue sát nhau không cùng hiện). Tìm bằng ``bisect`` trên danh sách ``start_ms`` đã sắp xếp: O(log n) mỗi khung hình.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence

from app.domain.models import Cue


class CueTimeline:
    def __init__(self, cues: Sequence[Cue] = ()) -> None:
        self._cues: list[Cue] = []
        self._starts: list[int] = []
        self.set_cues(cues)

    def set_cues(self, cues: Sequence[Cue]) -> None:
        self._cues = sorted(cues, key=lambda c: (c.start_ms, c.id or 0))  # cùng thứ tự với bảng (STT theo start_ms)
        self._starts = [c.start_ms for c in self._cues]
        # _max_end[i] = end_ms lớn nhất trong cue 0..i → biết khi nào lùi tiếp là vô ích (chồng lấn).
        self._max_end: list[int] = []
        for c in self._cues:
            self._max_end.append(max(c.end_ms, self._max_end[-1] if self._max_end else 0))

    def __len__(self) -> int:
        return len(self._cues)

    def cue(self, index: int) -> Cue:
        return self._cues[index]

    @property
    def cues(self) -> list[Cue]:
        return list(self._cues)

    def index_at(self, ms: int) -> int | None:
        """Chỉ số cue đang hiện tại ``ms`` hoặc ``None`` (khoảng trống). Nếu có chồng lấn: cue bắt đầu muộn nhất thắng,
        rồi lùi lại tìm cue trước còn đang hiện (chồng lấn chỉ cảnh báo ở Vòng 2 nên vẫn phải hiện đúng)."""
        i = bisect_right(self._starts, ms) - 1
        while i >= 0 and self._max_end[i] > ms:  # không chồng lấn: chỉ xét đúng một cue
            if ms < self._cues[i].end_ms:
                return i
            i -= 1
        return None

    def index_of_id(self, cue_id: int) -> int | None:
        return next((i for i, c in enumerate(self._cues) if c.id == cue_id), None)

    @staticmethod
    def loop_target(ms: int, cue: Cue) -> int | None:
        """"Lặp dòng hiện tại": đã chạy tới ``end_ms`` → trả về ``start_ms`` để tua về; chưa tới → ``None``."""
        return cue.start_ms if ms >= cue.end_ms else None
