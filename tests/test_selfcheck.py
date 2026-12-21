"""Tự kiểm tra bản cài đặt (Vòng 3, E1)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from app import selfcheck


class _Transcription:
    def __init__(self, downloaded: set[str], cues: list[Any]) -> None:
        self._downloaded = downloaded
        self._cues = cues
        self.ran: list[str] = []

    def is_model_downloaded(self, model: str) -> bool:
        return model in self._downloaded

    def run(self, ctx: Any, model: str, language: str | None) -> Any:
        self.ran.append(model)
        return SimpleNamespace(cues=self._cues, run=SimpleNamespace(language="vi"), timings_ms={"asr": 1})


def test_asr_skipped_without_small_model_and_never_downloads() -> None:
    tr = _Transcription(downloaded={"large-v3-turbo"}, cues=[])
    result = selfcheck._asr(SimpleNamespace(transcription=tr), ctx=None)
    assert isinstance(result, str) and result.startswith("bỏ qua")
    assert tr.ran == []


def test_asr_uses_smallest_downloaded_model() -> None:
    tr = _Transcription(downloaded={"small", "base"}, cues=[SimpleNamespace(text="xin chào")])
    result = selfcheck._asr(SimpleNamespace(transcription=tr), ctx=None)
    assert tr.ran == ["base"]
    assert isinstance(result, dict) and result["cues"] == 1 and result["first_cue"] == "xin chào"


def test_asr_without_cues_is_failure() -> None:
    tr = _Transcription(downloaded={"tiny"}, cues=[])
    with pytest.raises(RuntimeError):
        selfcheck._asr(SimpleNamespace(transcription=tr), ctx=None)


def test_run_records_error_instead_of_raising() -> None:
    results: dict[str, Any] = {}
    selfcheck._run("boom", lambda: 1 / 0, results)
    assert results["boom"]["ok"] is False and "ZeroDivisionError" in results["boom"]["error"]


def test_compound_check_finds_compounds() -> None:
    assert selfcheck._compounds()  # "trung tâm", "cấp cứu" → có điểm ngắt bị cấm


@pytest.mark.integration
def test_self_check_without_video_writes_json(tmp_path: Path) -> None:
    out = tmp_path / "kết quả thử.json"
    code = selfcheck.run_self_check(out, None)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert code == 0 and data["all_ok"] is True
    assert data["frozen"] is False and data["tools"]["ok"] is True
