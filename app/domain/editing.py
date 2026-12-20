"""Logic sửa cue (thuần Python) — Vòng 2, C3.

Mọi hàm trả về cue MỚI (không sửa đối tượng đầu vào) để lệnh hoàn tác giữ được ảnh chụp "trước". Quy tắc đánh dấu
(quyết định 3–4 Vòng 2, CLAUDE.md):

* Sửa nội dung, thêm dòng → ``source = manual``; sửa nội dung tắt cờ ⚠ ``needs_review``.
* Sửa giờ, dịch mốc, tách, gộp → giữ ``source`` (chữ vẫn là của AI), chỉ đặt ``edited_at``.
* "Đánh dấu đã xem" chỉ tắt ⚠, không tính là sửa.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import replace

from app.domain.models import Cue, CueSource, Word

DEFAULT_INSERT_MS = 2_000
MIN_INSERT_MS = 300

_SPACES = re.compile(r"[ \t\u00a0]+")


class EditError(ValueError):
    """Thao tác sửa không hợp lệ; ``args[0]`` là thông báo tiếng Việt cho người dùng."""


def normalize_cue_text(text: str) -> str:
    """NFC; gộp khoảng trắng trong từng dòng; bỏ dòng trống; giữ xuống dòng người dùng đặt."""
    text = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")
    lines = (_SPACES.sub(" ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line)


def flatten(text: str) -> str:
    return " ".join(text.split())


def edit_text(cue: Cue, text: str, now_ms: int) -> Cue:
    return replace(cue, text=normalize_cue_text(text), source=CueSource.MANUAL, needs_review=False, edited_at=now_ms)


def change_timing(cue: Cue, start_ms: int, end_ms: int, now_ms: int) -> Cue:
    validate_timing(start_ms, end_ms)
    return replace(cue, start_ms=start_ms, end_ms=end_ms, edited_at=now_ms)


def validate_timing(start_ms: int, end_ms: int) -> None:
    if start_ms < 0:
        raise EditError("Thời điểm bắt đầu không được âm.")
    if end_ms <= start_ms:
        raise EditError("Thời điểm kết thúc phải sau thời điểm bắt đầu.")


def mark_reviewed(cue: Cue) -> Cue:
    return replace(cue, needs_review=False)


def split_cue(
    cue: Cue, char_pos: int, now_ms: int, words: Sequence[tuple[int, Word]] = ()
) -> tuple[Cue, Cue]:
    """Tách ``cue`` tại vị trí ký tự ``char_pos`` trong ``cue.text``.

    Mốc chia: nếu số từ của văn bản khớp số từ AI ``words`` (văn bản chưa bị sửa lệch) → ``start_ms`` của từ đầu tiên ở
    nửa sau (và nửa sau lấy ``segment_id`` của từ đó); không thì chia theo tỷ lệ ký tự. Nửa sau có ``id = None``.
    """
    head, tail = cue.text[:char_pos], cue.text[char_pos:]
    head_n, tail_n = normalize_cue_text(head), normalize_cue_text(tail)
    if not head_n or not tail_n:
        raise EditError("Đặt con trỏ ở giữa nội dung (không ở đầu hoặc cuối dòng) để tách.")
    head_tokens, tail_tokens = head.split(), tail.split()
    # Con trỏ nằm giữa một từ ("phẫu|thuật") → từ đó tính cho nửa sau khi đối chiếu với từ AI.
    if head and tail and not head[-1].isspace() and not tail[0].isspace():
        head_tokens = head_tokens[:-1]
        tail_tokens = [head.split()[-1] + tail_tokens[0], *tail_tokens[1:]] if tail_tokens else tail_tokens
    t: int | None = None
    segment_id = cue.segment_id
    if words and len(head_tokens) + len(tail_tokens) == len(words) and 0 < len(head_tokens) < len(words):
        seg_id, first = words[len(head_tokens)]
        if cue.start_ms < first.start_ms < cue.end_ms:
            t, segment_id = first.start_ms, seg_id
    if t is None:
        a, b = len(flatten(head_n)), len(flatten(tail_n))
        t = cue.start_ms + round(cue.duration_ms * a / (a + b))
    t = min(max(t, cue.start_ms + 1), cue.end_ms - 1)
    if cue.duration_ms < 2:
        raise EditError("Dòng quá ngắn để tách.")
    first_half = replace(cue, end_ms=t, text=head_n, edited_at=now_ms)
    second_half = replace(cue, id=None, start_ms=t, text=tail_n, segment_id=segment_id, edited_at=now_ms)
    return first_half, second_half


def merge_cues(first: Cue, second: Cue, now_ms: int, text: str | None = None) -> Cue:
    """Gộp hai cue liền kề (``first`` trước ``second``). ``text`` = văn bản đã ngắt dòng lại (do lớp dịch vụ tính);
    mặc định nối hai đoạn bằng dấu cách. Giữ id của ``first``."""
    if second.start_ms < first.start_ms:
        first, second = second, first
    source = CueSource.MANUAL if CueSource.MANUAL in (first.source, second.source) else first.source
    return replace(
        first,
        end_ms=max(first.end_ms, second.end_ms),
        text=text if text is not None else f"{flatten(first.text)} {flatten(second.text)}".strip(),
        source=source,
        needs_review=first.needs_review or second.needs_review,
        edited_at=now_ms,
    )


def new_cue_at(at_ms: int, now_ms: int, next_start_ms: int | None = None, media_end_ms: int | None = None,
               duration_ms: int = DEFAULT_INSERT_MS) -> Cue:  # fmt: skip
    """Dòng mới (trống) tại vị trí phát, dài ``duration_ms`` nhưng không lấn sang dòng sau / quá cuối video."""
    if at_ms < 0:
        raise EditError("Vị trí không hợp lệ.")
    end = at_ms + duration_ms
    for limit in (next_start_ms, media_end_ms):
        if limit is not None:
            end = min(end, limit)
    if end - at_ms < MIN_INSERT_MS:
        raise EditError("Không đủ chỗ để thêm dòng ở đây (dòng sau bắt đầu ngay sau vị trí phát).")
    return Cue(None, at_ms, end, "", CueSource.MANUAL, None, False, now_ms)


def shift_cues(cues: Sequence[Cue], delta_ms: int, now_ms: int) -> list[Cue]:
    """Dịch mốc các cue ``delta_ms``. Không cho mốc nào < 0."""
    if not cues or delta_ms == 0:
        return list(cues)
    if min(c.start_ms for c in cues) + delta_ms < 0:
        raise EditError("Không thể dịch: có dòng sẽ bắt đầu trước 00:00:00,000.")
    return [replace(c, start_ms=c.start_ms + delta_ms, end_ms=c.end_ms + delta_ms, edited_at=now_ms) for c in cues]


def find_overlaps(cues: Sequence[Cue]) -> list[tuple[Cue, Cue]]:
    """Các cặp cue liền kề (theo start_ms) bị chồng lấn — Vòng 2 chỉ cảnh báo."""
    ordered = sorted(cues, key=lambda c: (c.start_ms, c.id or 0))
    return [(a, b) for a, b in zip(ordered, ordered[1:]) if b.start_ms < a.end_ms]
