# -*- mode: python ; coding: utf-8 -*-
# PyInstaller onedir (Vòng 3, E1). Dựng bằng scripts/build.ps1 — không gọi trực tiếp.
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

ROOT = Path(SPECPATH).resolve().parent

datas = [
    (str(ROOT / "app" / "infra" / "storage" / "schema.sql"), "app/infra/storage"),
    (str(ROOT / "app" / "ui" / "icons"), "app/ui/icons"),  # v1.1: biểu tượng SVG Lucide (ISC)
]
datas += collect_data_files("faster_whisper")  # assets/silero_vad_v6.onnx (lọc VAD)
# Mô hình CRF tách từ (chạy offline). Bỏ dữ liệu của các module bị loại ở excludes: nếu còn thư mục agent/static thì
# "underthesea.agent" thành namespace package rỗng → nạp được nhưng thiếu thuộc tính → AttributeError (đã gặp khi thử).
datas += collect_data_files("underthesea", excludes=["agent/**", "address/**"])
binaries = collect_dynamic_libs("ctranslate2") + collect_dynamic_libs("underthesea_core")

a = Analysis(
    [str(ROOT / "packaging" / "substudio_entry.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=["underthesea", "underthesea_core", "faster_whisper", "onnxruntime"],
    excludes=[
        "tkinter", "torch", "transformers", "matplotlib", "IPython", "pytest",
        # Phần tùy chọn của underthesea mà SubStudio không dùng. underthesea/__init__ nạp sẵn chúng và chỉ bắt
        # ImportError; nếu gom dở dang (agent → AttributeError) thì cả "import underthesea" hỏng. Loại hẳn → ImportError
        # → underthesea tự đặt None. underthesea.agent còn có công cụ shell/web — trái nguyên tắc không dùng mạng.
        "underthesea.agent", "underthesea.pipeline.classification", "underthesea.pipeline.sentiment",
        "underthesea.pipeline.lang_detect", "underthesea.pipeline.dependency_parse",
        "underthesea.pipeline.translate", "underthesea.address",
    ],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SubStudio",
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="SubStudio")
