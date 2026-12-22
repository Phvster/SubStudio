"""Hộp thoại Cài đặt (v1.1, A2 — hoàn thành FR-05 và FR-20).

* Chung: chủ đề, thư mục mô hình, mô hình mặc định theo ngôn ngữ (QSettings).
* Nhận dạng: bật/tắt lọc VAD (mặc định bật — số đo WER/RTF ở báo cáo đo với VAD bật).
* Quy tắc phụ đề của dự án đang mở: 7 tham số, kiểm tra như ràng buộc CHECK của bảng ``project``, nút "Về mặc định
  Netflix". Không chia lại dòng phụ đề — quy tắc dùng cho kiểm tra lỗi ngay và cho lần nhận dạng sau.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.domain.models import SegmentationRules
from app.domain.rules import NETFLIX_RULES, RULE_LABELS, build_rules, rule_problems
from app.ui.formatting import MODEL_CHOICES
from app.ui.theme import THEME_LABELS, ThemeMode, set_role

# Ngôn ngữ có mô hình mặc định riêng (khóa QSettings last_model/<khóa>).
MODEL_LANGUAGES: list[tuple[str, str]] = [("vi", "Tiếng Việt"), ("en", "Tiếng Anh"), ("auto", "Tự động")]
_INT_RULES = ["max_chars_per_line", "max_lines", "min_duration_ms", "max_duration_ms", "min_gap_ms", "pause_ms"]
_RULE_ORDER = ["max_chars_per_line", "max_lines", "min_duration_ms", "max_duration_ms", "max_cps", "min_gap_ms",
               "pause_ms"]  # fmt: skip


@dataclass
class SettingsValues:
    theme: ThemeMode
    models_dir: Path
    models: dict[str, str] = field(default_factory=dict)  # "vi"/"en"/"auto" → tên mô hình
    vad_filter: bool = True
    rules: SegmentationRules | None = None  # None = chưa mở dự án


class SettingsDialog(QDialog):
    def __init__(self, values: SettingsValues, project_name: str | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Cài đặt")
        self.setMinimumWidth(560)
        self._initial = values
        self.tabs = QTabWidget()

        # ---------------- Chung
        general = QWidget()
        form = QFormLayout(general)
        self.theme = QComboBox()
        for mode in ThemeMode:
            self.theme.addItem(THEME_LABELS[mode], mode)
        self.theme.setCurrentIndex(list(ThemeMode).index(values.theme))
        self.models_dir = QLineEdit(str(values.models_dir))
        browse = QPushButton("Chọn…")
        browse.clicked.connect(self._browse_models_dir)
        row = QHBoxLayout()
        row.addWidget(self.models_dir, 1)
        row.addWidget(browse)
        form.addRow("Chủ đề", self.theme)
        form.addRow("Thư mục mô hình", row)
        self.model_boxes: dict[str, QComboBox] = {}
        for key, label in MODEL_LANGUAGES:
            box = QComboBox()
            for name, desc, _mb in MODEL_CHOICES:
                box.addItem(f"{name} — {desc}", name)
            box.setCurrentIndex(max(0, box.findData(values.models.get(key, ""))))
            self.model_boxes[key] = box
            form.addRow(f"Mô hình mặc định: {label}", box)
        self.tabs.addTab(general, "Chung")

        # ---------------- Nhận dạng
        asr = QWidget()
        asr_layout = QVBoxLayout(asr)
        self.vad = QCheckBox("Lọc đoạn không có tiếng nói (VAD) trước khi nhận dạng")
        self.vad.setChecked(values.vad_filter)
        note = QLabel("Nên bật (mặc định). Tắt VAD có thể làm AI “nghe” ra chữ ở đoạn nhạc nền hoặc im lặng; "
                      "các số đo trong báo cáo được đo khi bật VAD. Có hiệu lực ở lần tạo phụ đề tiếp theo.")  # fmt: skip
        note.setWordWrap(True)
        set_role(note, "muted")
        asr_layout.addWidget(self.vad)
        asr_layout.addWidget(note)
        asr_layout.addStretch(1)
        self.tabs.addTab(asr, "Nhận dạng")

        # ---------------- Quy tắc phụ đề
        rules_tab = QWidget()
        rules_layout = QVBoxLayout(rules_tab)
        rules_form = QFormLayout()
        self.rule_inputs: dict[str, QSpinBox | QDoubleSpinBox] = {}
        current = values.rules or NETFLIX_RULES
        for key in _RULE_ORDER:
            if key == "max_cps":
                spin: QSpinBox | QDoubleSpinBox = QDoubleSpinBox()
                spin.setDecimals(1)
                spin.setRange(0.0, 60.0)
                spin.setSingleStep(0.5)
            else:
                spin = QSpinBox()
                spin.setRange(0, 60_000 if key.endswith("_ms") else 500)
                spin.setSingleStep(10 if key.endswith("_ms") else 1)
            spin.setValue(getattr(current, key))
            spin.valueChanged.connect(self._update_problems)
            self.rule_inputs[key] = spin
            rules_form.addRow(RULE_LABELS[key], spin)
        self.netflix_btn = QPushButton("Về mặc định Netflix")
        self.netflix_btn.setToolTip("42 ký tự/dòng · 2 dòng · 833–7000 ms · 17 ký tự/giây · cách 80 ms · nghỉ 500 ms")
        self.netflix_btn.clicked.connect(self.reset_netflix)
        self.problems_label = QLabel()
        self.problems_label.setWordWrap(True)
        set_role(self.problems_label, "danger")
        scope = QLabel("Áp dụng cho dự án đang mở. Bảng kiểm tra lỗi chạy lại ngay; các dòng phụ đề hiện có KHÔNG bị "
                       "chia lại — quy tắc dùng cho lần tạo phụ đề sau.")  # fmt: skip
        scope.setWordWrap(True)
        set_role(scope, "muted")
        title = QLabel(f"Dự án: {project_name}" if project_name else "Chưa mở dự án nào.")
        set_role(title, "title")
        rules_layout.addWidget(title)
        rules_layout.addLayout(rules_form)
        rules_layout.addWidget(self.netflix_btn)
        rules_layout.addWidget(self.problems_label)
        rules_layout.addWidget(scope)
        rules_layout.addStretch(1)
        for w in (*self.rule_inputs.values(), self.netflix_btn):
            w.setEnabled(values.rules is not None)
        self.tabs.addTab(rules_tab, "Quy tắc phụ đề")

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Lưu")
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Hủy")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.tabs)
        layout.addWidget(self.buttons)
        self._update_problems()

    # ------------------------------------------------------------ quy tắc

    def _rule_values(self) -> dict[str, float]:
        return {k: (spin.value() if k == "max_cps" else int(spin.value())) for k, spin in self.rule_inputs.items()}

    def problems(self) -> list[str]:
        if self._initial.rules is None:
            return []
        v = self._rule_values()
        return rule_problems(max_cps=float(v["max_cps"]), **{k: int(v[k]) for k in _INT_RULES})

    def _update_problems(self) -> None:
        problems = self.problems()
        self.problems_label.setText("\n".join(problems))
        self.problems_label.setVisible(bool(problems))
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(not problems)

    def reset_netflix(self) -> None:
        for key, spin in self.rule_inputs.items():
            spin.setValue(getattr(NETFLIX_RULES, key))

    # ------------------------------------------------------------ kết quả

    def _browse_models_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục chứa mô hình", self.models_dir.text())
        if folder:
            self.models_dir.setText(folder)

    def values(self) -> SettingsValues:
        rules = build_rules(**self._rule_values()) if self._initial.rules is not None else None
        return SettingsValues(
            theme=ThemeMode(self.theme.currentData()),
            models_dir=Path(self.models_dir.text().strip() or str(self._initial.models_dir)),
            models={key: box.currentData() for key, box in self.model_boxes.items()},
            vad_filter=self.vad.isChecked(),
            rules=rules,
        )

    def accept(self) -> None:
        if self.problems():
            return
        super().accept()
