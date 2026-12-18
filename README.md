<div align="center">

# ⚡ Yassin Downloader

**High-Speed, Open-Source, Multi-Part Download Manager for Windows**  
**مدير تحميلات مجاني ومفتوح المصدر وعالي السرعة لنظام Windows**

[![Version](https://img.shields.io/badge/version-2.4.0-38BDF8?style=for-the-badge)](../../releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=for-the-badge&logo=windows)](../../releases)
[![Python](https://img.shields.io/badge/Python-3.10%2B%20(Zero%20Deps)-3776AB?style=for-the-badge&logo=python&logoColor=white)](yassin_downloader.py)
[![Languages](https://img.shields.io/badge/UI-Arabic%20%2F%20English-A855F7?style=for-the-badge)](#)

Developed by **LOAI MOHAMED ALAMIN YASSIN** • **100% Free & Open Source Forever (MIT License)**  
تطوير: **LOAI MOHAMED ALAMIN YASSIN** • **مفتوح المصدر ومجاني تماماً للأبد**

</div>

---

## 🌐 Overview / نظرة عامة

**Yassin Downloader** is a lightweight, zero-dependency, high-throughput multi-part download manager written in pure Python with a modern dark-mode **Frameless Window** UI, live per-file speed limiting, crash-safe merging, instant **Arabic / English** switching, a **Manifest V3 Browser Extension** (Chrome / Edge / Brave / Opera), and a standalone **Windows Setup Installer** that works without requiring any browser store.

**Yassin Downloader** هو مدير تحميلات سريع وخفيف ومجاني تماماً، مبني بالكامل على المكتبة القياسية للغة Python بدون مكتبات خارجية، بواجهة داكنة حديثة بدون إطار (**Frameless Window**)، مع تبديل فوري بين **العربية والإنجليزية**، وتحديد سرعة التحميل لكل ملف على حدة لحظياً، وإضافة متصفح جاهزة، ومثبّت Windows مستقل يعمل مباشرة بدون الحاجة للنشر على أي متجر.

---

## ✨ Key Features / أبرز المميزات

| Feature / الميزة | Description / الوصف |
| :--- | :--- |
| ⚡ **Turbo Multi-Part Engine (v2.4.0)** | Parallel HTTP/1.1 Keep-Alive Range chunking (default 10, up to 16 connections) with **Windows TCP Auto-Tuning**, DNS caching, `1 MiB` zero-copy `readinto()`, `2 MiB` disk buffers, predictive Work Stealing (`2 MiB` fast floor), and **Zero-Merge Direct Offset Writing** (instant `0s` completion even for 10+ GB files). |
| 🎚️ **Live Per-File Speed Limiter** | Adjust the download speed cap (`KB/s`) for each file independently **while downloading** without disconnecting (`0` = unlimited). |
| 🛡️ **Crash-Safe Merging & Range Guard** | Atomic state snapshots (`state.json`), overlap trimming, `8 MiB` in-place merge, and automatic protection against servers that ignore `Range` headers (`CmpWSF`). |
| 🔄 **Auto-Refresh Expiring CDN Links** | Automatically re-resolves expired signed CDN URLs (Hugging Face / AWS S3 / CloudFront `HTTP 403`) mid-download, isolates cross-origin cookies, backs off on `429/503`, and includes a manual **🔗 Update URL** button to resume without losing progress. |
| 🧩 **Browser Extension (Chrome / Edge / Brave / Opera)** | Manifest V3 extension that auto-intercepts browser downloads via a loopback-only bridge (`127.0.0.1:47891`), forwarding `Cookie`, `Referer`, and `User-Agent` for authenticated files. |
| 📦 **Standalone Windows Setup (No Store Needed)** | `Yassin Downloader Setup.exe` installs the app + extension to `%LOCALAPPDATA%\YassinDownloader`, creates Desktop & Start Menu shortcuts, registers Apps & Features + Uninstaller, enables Windows Autostart, and opens your browser's Extensions page with the path auto-copied. |
| 🌐 **Instant Bilingual UI (AR / EN)** | One-click **`🌐 English` / `🌐 العربية`** switcher in the desktop app, setup installer, and browser extension popup with automatic preference saving. |
| 📋 **Smart Clipboard Auto-Catch** | Detects copied direct download links automatically with a live ON/OFF toggle in the main toolbar. |

---

## 🚀 Installation / التثبيت والاستخدام

### Option 1: Windows Setup Installer (Recommended / موصى به)
1. Download **`Yassin Downloader Setup.exe`** from the [**Releases**](../../releases) page.
2. Run the installer — no administrator privileges required.
3. At the end of installation, the installer automatically:
   - Installs `Yassin Downloader.exe` and `browser_extension/` permanently.
   - Copies the extension folder path to your clipboard and opens your browser's Extensions page (`chrome://extensions` / `edge://extensions`).
   - Simply toggle **Developer mode** ON → click **Load unpacked** → press `Ctrl+V` → click **Select Folder** *(one-time step)*.

### Option 2: Run from Source / التشغيل من الكود المصدري
Requires **Python 3.10+** (zero `pip` dependencies needed to run!):
```powershell
git clone https://github.com/loaiyassin/yassin-downloader.git
cd yassin-downloader
python yassin_downloader.py
```

---

## 💻 Command-Line Interface (CLI)
Send a URL directly to the running instance (single-instance bridge forwarding):
```powershell
"Yassin Downloader.exe" --url "https://example.com/archive.zip" --lang en
```
Supported optional flags: `--filename`, `--referer`, `--cookie`, `--lang` (`ar` | `en`).

---

## 🛠️ Building Windows Executables Locally / البناء محلياً
Build both the **Portable EXE**, the **Windows Setup EXE**, and the **Browser Extension ZIP** with one command:
```powershell
pip install pyinstaller
python scripts/build_windows.py
```
Outputs are generated in `dist/`:
- `Yassin Downloader v2.4.0.exe` (Portable with bundled extension)
- `Yassin Downloader Setup.exe` (Full Windows Installer)
- `Yassin-Downloader-Extension-v2.4.0.zip`

> **Automated Releases:** Pushing a version tag (e.g. `git tag v2.4.0 && git push origin v2.4.0`) triggers [`.github/workflows/build-release.yml`](.github/workflows/build-release.yml) on `windows-latest` to test, build, hash (`SHA256SUMS.txt`), and publish a GitHub Release automatically.

---

## 📁 Project Structure / هيكل المشروع
```text
yassin-downloader/
├── yassin_downloader.py           # Main multi-part engine, loopback bridge & frameless GUI
├── yassin_setup.py                # Standalone bilingual Windows installer
├── browser_extension/             # Manifest V3 extension (Chrome / Edge / Brave / Opera)
│   ├── manifest.json
│   ├── background.js
│   ├── popup.html
│   ├── popup.js
│   └── icon{16,48,128}.png
├── scripts/
│   └── build_windows.py           # Reproducible PyInstaller build script
├── .github/workflows/
│   └── build-release.yml          # GitHub Actions CI & automated Releases
├── LICENSE                        # MIT License
└── README.md
```

---

## 🤝 Contributing & License / المساهمة والترخيص
Contributions, pull requests, and feature ideas are warmly welcome!  
This project is **100% Free & Open Source** under the **[MIT License](LICENSE)**.

**Copyright © 2026 LOAI MOHAMED ALAMIN YASSIN**
