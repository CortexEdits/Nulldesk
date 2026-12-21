# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller: один windowed .exe. Сборка: build.bat (или pyinstaller NullDesk.spec)."""
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Инструменты подгружаются через importlib (tools/registry.py), поэтому
# PyInstaller их не видит сам - собираем все подмодули явно.
hidden = (collect_submodules("tools") + collect_submodules("core")
          + collect_submodules("ui"))

datas = collect_data_files("customtkinter") + [("assets", "assets")]

excludes = ["matplotlib", "scipy", "pandas", "IPython", "pytest", "unittest",
            "PyQt5", "PyQt6", "PySide2", "PySide6", "notebook", "sphinx"]

a = Analysis(
    ["main.py"],
    pathex=["."],
    datas=datas,
    hiddenimports=hidden,
    excludes=excludes,
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="NullDesk",
    icon="assets/icon.ico",
    console=False,          # --windowed
    upx=False,              # UPX чаще вызывает ложные срабатывания антивирусов
    runtime_tmpdir=None,
)
