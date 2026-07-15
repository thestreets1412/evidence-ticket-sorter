# -*- mode: python ; coding: utf-8 -*-
#
# Build with:  pyinstaller ETS.spec
# Output:      dist/ETS/ETS.exe  (+ config.ini, assets/, and all runtime
#              dependencies sitting flat alongside it - contents_directory='.'
#              keeps everything at the top level instead of PyInstaller 6.x's
#              default nested "_internal" folder, so config.ini stays a plain,
#              directly-editable file next to the exe.)
#
# This app depends on torch/torchvision/easyocr/opencv/scikit-image, all of
# which dynamically pull in submodules and data files PyInstaller's static
# analysis cannot see on its own. collect_all() pulls in each package's full
# submodule tree, binaries, and data unconditionally rather than guessing at
# hidden imports one at a time - the safe, standard approach for ML-heavy
# PyInstaller builds.

from PyInstaller.utils.hooks import collect_all

datas = [
    ("config.ini", "."),
    ("assets/icon.png", "assets"),
]
binaries = []
hiddenimports = []

for pkg in ("torch", "torchvision", "easyocr", "cv2", "skimage"):
    pkg_datas, pkg_binaries, pkg_hiddenimports = collect_all(pkg)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hiddenimports

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ETS",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    # UPX-compressed heavy binaries (esp. torch's DLLs) are a well-known
    # source of both runtime crashes and antivirus false positives -
    # deliberately left off for a build people other than you will run.
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/icon.png",
    version="version.txt",
    contents_directory=".",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ETS",
)
