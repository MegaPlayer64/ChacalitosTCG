# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec para Chacalitos TCG (Linux x86_64).
Empaqueta el juego en modo carpeta (dist/ChacalitosTCG/) para arranque rápido
y compatibilidad con recursos de Kivy, imágenes, audio, CSV/JSON y certificados SSL.
"""

import os
import certifi
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

project_root = os.path.abspath(os.path.join(SPECPATH, ".."))

datas = [
    (os.path.join(project_root, "src", "images"), os.path.join("src", "images")),
    (os.path.join(project_root, "src", "data"), os.path.join("src", "data")),
    (certifi.where(), "certifi"),
]

# Incluir carpetas opcionales si existen (audio, fonts, kv, etc.)
for optional_dir in ("audio", "fonts", "sounds", "music", "assets", "videos"):
    full_path = os.path.join(project_root, "src", optional_dir)
    if os.path.isdir(full_path):
        datas.append((full_path, os.path.join("src", optional_dir)))

# Incluir archivos de datos de Kivy si aplica
try:
    datas += collect_data_files("kivy")
except Exception:
    pass

hiddenimports = [
    "certifi",
    "websockets",
    "websockets.client",
    "websockets.legacy",
    "websockets.legacy.client",
    "requests",
    "jwt",
    "server.cloud_sync",
    "kivy.core.window.window_sdl2",
    "kivy.core.image.img_sdl2",
    "kivy.core.text.text_sdl2",
    "kivy.core.audio.audio_sdl2",
    "kivy.core.clipboard.clipboard_sdl2",
]

hiddenimports += collect_submodules("src")

a = Analysis(
    [os.path.join(project_root, "main.py")],
    pathex=[project_root, os.path.join(project_root, "src")],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "scipy", "pandas", "pytest"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ChacalitosTCG",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(project_root, "src", "images", "app_icon.png"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ChacalitosTCG",
)
