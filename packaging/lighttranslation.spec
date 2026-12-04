# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Light Translation (onedir build).

Build with:
    pyinstaller --noconfirm --clean packaging/lighttranslation.spec
"""

import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_dynamic_libs

ROOT = Path(SPECPATH).parent
CONSOLE = os.environ.get("LIGHTTRANSLATION_CONSOLE", os.environ.get("GAMELENS_CONSOLE")) == "1"
ICON = ROOT / "src" / "lighttranslation" / "assets" / "icons" / "app.ico"
VERSION_FILE = ROOT / "packaging" / "version_info.txt"

datas = [(str(ROOT / "src" / "lighttranslation" / "assets"), "lighttranslation/assets")]
binaries = collect_dynamic_libs("ctranslate2") + collect_dynamic_libs("onnxruntime")

hiddenimports = [
    "ctranslate2",
    "ctranslate2._ext",
    "ctranslate2.tokenizers",
    "onnxruntime",
    "onnxruntime.capi._pybind_state",
    "tokenizers",
    "mss",
    "cv2",
    "PySide6.QtNetwork",
]

excluded_qt = [
    "PySide6.QtQml",
    "PySide6.QtQmlFeatures",
    "PySide6.QtQuick",
    "PySide6.QtQuickControls2",
    "PySide6.QtQuickWidgets",
    "PySide6.QtQuickTest",
    "PySide6.QtDesigner",
    "PySide6.QtHelp",
    "PySide6.QtUiTools",
    "PySide6.QtSql",
    "PySide6.QtTest",
    "PySide6.QtXml",
    "PySide6.QtDBus",
    "PySide6.QtConcurrent",
    "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets",
    "PySide6.QtPrintSupport",
    "PySide6.QtSvg",
    "PySide6.QtSvgWidgets",
]

excludes = excluded_qt + [
    "tkinter",
    "PIL",
    "pytest",
    "setuptools",
    "pip",
    "wheel",
    "huggingface_hub",
    "hf_xet",
    "httpx",
    "httpcore",
    "anyio",
    "torch",
    "paddle",
    "paddleocr",
    "matplotlib",
    "pandas",
    "scipy",
    "IPython",
    "notebook",
]

a = Analysis(
    [str(ROOT / "packaging" / "entry.py")],
    pathex=[str(ROOT / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)
# Drop binaries that a CPU-only, widget-raster application never needs.
_DROP_BINARIES = (
    "opengl32sw.dll",  # Qt software OpenGL (we use the raster paint engine)
    "opencv_videoio_ffmpeg",  # OpenCV video I/O (no video decoding here)
    "qt6svg",  # SVG module (icons are PNG)
    "qsvg",  # SVG image-format plugin
)
a.binaries = [
    entry
    for entry in a.binaries
    if not any(token in entry[0].lower() for token in _DROP_BINARIES)
]
a.datas = [
    entry
    for entry in a.datas
    if "pil" not in entry[0].lower()
    and not ("pyside6" in entry[0].lower() and "translations" in entry[0].lower())
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LightTranslation",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=CONSOLE,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON),
    version=str(VERSION_FILE),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="LightTranslation",
)
