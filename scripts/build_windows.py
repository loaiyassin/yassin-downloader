#!/usr/bin/env python3
"""
Reproducible Windows build script for Yassin Downloader (Portable + Setup Installer).
Works both locally and inside GitHub Actions (`windows-latest`).

Author  : LOAI MOHAMED ALAMIN YASSIN
License : MIT License (Free & Open Source)
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_SCRIPT = os.path.join(ROOT, "yassin_downloader.py")
SETUP_SCRIPT = os.path.join(ROOT, "yassin_setup.py")
EXT_DIR = os.path.join(ROOT, "browser_extension")
DIST_DIR = os.path.join(ROOT, "dist")


def read_app_version() -> str:
    content = open(APP_SCRIPT, "r", encoding="utf-8").read()
    m = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', content, re.MULTILINE)
    return m.group(1) if m else "2.3.0"


def make_version_file(path: str, version: str, product: str, description: str, orig_filename: str) -> None:
    parts = [int(p) for p in (version.split(".") + ["0", "0", "0", "0"])[:4]]
    ver_tuple = f"({parts[0]}, {parts[1]}, {parts[2]}, {parts[3]})"
    ver_str = f"{parts[0]}.{parts[1]}.{parts[2]}.{parts[3]}"
    text = f"""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={ver_tuple},
    prodvers={ver_tuple},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        '040904B0',
        [
          StringStruct('CompanyName', 'LOAI MOHAMED ALAMIN YASSIN'),
          StringStruct('FileDescription', '{description}'),
          StringStruct('FileVersion', '{ver_str}'),
          StringStruct('InternalName', '{product}'),
          StringStruct('LegalCopyright', 'Copyright (c) 2026 LOAI MOHAMED ALAMIN YASSIN - MIT License (Free & Open Source)'),
          StringStruct('OriginalFilename', '{orig_filename}'),
          StringStruct('ProductName', '{product}'),
          StringStruct('ProductVersion', '{ver_str}'),
        ]
      )
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def run_pyinstaller(args: list[str]) -> None:
    cmd = [sys.executable, "-m", "PyInstaller", *args]
    print(">>>", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)


def zip_extension(out_zip: str) -> None:
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in sorted(os.listdir(EXT_DIR)):
            full = os.path.join(EXT_DIR, fname)
            if os.path.isfile(full):
                zf.write(full, arcname=os.path.join("browser_extension", fname))


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Yassin Downloader Windows binaries")
    parser.add_argument("--check-only", action="store_true", help="Validate inputs and print build plan only")
    args = parser.parse_args()

    version = read_app_version()
    for p in (APP_SCRIPT, SETUP_SCRIPT, os.path.join(EXT_DIR, "manifest.json")):
        if not os.path.isfile(p):
            raise FileNotFoundError(f"Required project file missing: {p}")

    print(f"Yassin Downloader Build Plan — v{version}")
    if args.check_only:
        print("[OK] All source files and browser_extension manifest found.")
        return

    os.makedirs(DIST_DIR, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="yassin_build_")
    try:
        app_ver_file = os.path.join(tmp, "app_version.txt")
        setup_ver_file = os.path.join(tmp, "setup_version.txt")
        make_version_file(
            app_ver_file,
            version,
            "Yassin Downloader",
            "Yassin Downloader - Free & Open-Source Multi-Part Download Manager",
            "Yassin Downloader.exe",
        )
        make_version_file(
            setup_ver_file,
            version,
            "Yassin Downloader Setup",
            "Yassin Downloader Setup - Free & Open-Source Windows Installer",
            "Yassin Downloader Setup.exe",
        )

        portable_name = f"Yassin Downloader v{version}"
        run_pyinstaller([
            "--noconfirm",
            "--clean",
            "--onefile",
            "--noconsole",
            "--name", portable_name,
            "--add-data", f"{EXT_DIR};browser_extension",
            "--version-file", app_ver_file,
            APP_SCRIPT,
        ])

        portable_exe = os.path.join(DIST_DIR, f"{portable_name}.exe")
        payload_dir = os.path.join(tmp, "payload")
        os.makedirs(payload_dir, exist_ok=True)
        payload_exe = os.path.join(payload_dir, "Yassin Downloader.exe")
        shutil.copy2(portable_exe, payload_exe)

        run_pyinstaller([
            "--noconfirm",
            "--clean",
            "--onefile",
            "--noconsole",
            "--name", "Yassin Downloader Setup",
            "--add-data", f"{payload_exe};payload",
            "--add-data", f"{EXT_DIR};browser_extension",
            "--version-file", setup_ver_file,
            SETUP_SCRIPT,
        ])

        ext_zip = os.path.join(DIST_DIR, f"Yassin-Downloader-Extension-v{version}.zip")
        zip_extension(ext_zip)
        print(f"[OK] Build complete in {DIST_DIR}:")
        print(f"  - {portable_exe}")
        print(f"  - {os.path.join(DIST_DIR, 'Yassin Downloader Setup.exe')}")
        print(f"  - {ext_zip}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
