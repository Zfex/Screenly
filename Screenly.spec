# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Screenly (lean single-file Windows .exe)."""

from pathlib import Path

ROOT = Path(SPECPATH)
ICON_PATH = ROOT / "assets" / "app_icon.ico"
VERSION_PATH = ROOT / "assets" / "version_info.txt"

a = Analysis(
    ["main.py"],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[],
    hiddenimports=[
        "watchdog.observers.read_directory_changes",
        "watchdog.observers.winapi",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Unused heavy data-science / dev libraries that may exist in global Python
        "tkinter",
        "unittest",
        "pytest",
        "numpy",
        "scipy",
        "pandas",
        "matplotlib",
        "tensorflow",
        "keras",
        "sklearn",
        "IPython",
        "jupyter",
        "notebook",
        "PIL",
        # Unused PyQt6 subsystems (app uses only QtCore, QtGui, QtWidgets)
        "PyQt6.QtNetwork",
        "PyQt6.QtQml",
        "PyQt6.QtQuick",
        "PyQt6.QtQuickWidgets",
        "PyQt6.QtSql",
        "PyQt6.QtWebEngineCore",
        "PyQt6.QtWebEngineWidgets",
        "PyQt6.QtMultimedia",
        "PyQt6.QtMultimediaWidgets",
        "PyQt6.QtBluetooth",
        "PyQt6.QtNfc",
        "PyQt6.QtPositioning",
        "PyQt6.QtSensors",
        "PyQt6.QtSerialPort",
        "PyQt6.QtTest",
        "PyQt6.QtXml",
        "PyQt6.QtPdf",
        "PyQt6.QtPdfWidgets",
        "PyQt6.QtOpenGL",
        "PyQt6.QtOpenGLWidgets",
        "PyQt6.QtDBus",
        "PyQt6.QtDesigner",
        "PyQt6.QtHelp",
        "PyQt6.QtPrintSupport",
    ],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Screenly",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON_PATH) if ICON_PATH.exists() else None,
    version=str(VERSION_PATH) if VERSION_PATH.exists() else None,
)
