#!/usr/bin/env python3
"""
Yassin Downloader — Open-Source High-Speed Multi-Part Download Manager
Author  : LOAI MOHAMED ALAMIN YASSIN
License : MIT License (100% Free & Open Source — Extensible Clean-Room Architecture)
Runtime : Pure Python Standard Library (Python 3.10+) — Zero external dependencies.

Core Modules:
  1. InputManager          : URL validation, redirects, zero-waste stream probe, custom headers/cookies.
  2. TokenBucketLimiter    : Live per-file speed limiter (editable at runtime, 0 = unlimited).
  3. DownloadTask Engine   : Instant parallel launch + predictive Work Stealing + live bound shrinking
                             + 256 KiB zero-copy readinto() + 1 MiB SO_RCVBUF + CmpWSF Range guard.
  4. CrashSafeMerger       : Order/size validation, overlap truncation, 8 MiB in-place atomic append.
  5. LocalBridgeServer     : Loopback-only HTTP bridge (127.0.0.1:47891) for Browser Extension
                             auto-capture (URL + Cookie + Referer + User-Agent) & single-instance CLI.
  6. QueueScheduler        : Concurrent download queue scheduler.
  7. FramelessDownloaderApp: Modern dark-mode Frameless Window GUI (Tkinter) with live chunk map
                             and Clipboard Auto-Catch toggle.
"""

from __future__ import annotations

import argparse
import ctypes
import http.client
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.request
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from tkinter import filedialog, messagebox
from typing import Callable
from urllib.parse import unquote, urljoin, urlparse

try:
    import winreg
except ImportError:
    winreg = None  # type: ignore

# =============================================================================
# APP METADATA (Open Source — Free Forever)
# =============================================================================
APP_NAME = "Yassin Downloader"
APP_VERSION = "2.4.0"
APP_AUTHOR = "LOAI MOHAMED ALAMIN YASSIN"
APP_LICENSE = "MIT License (Open Source & 100% Free)"
BRIDGE_HOST = "127.0.0.1"
BRIDGE_PORT = 47891

# =============================================================================
# 0. BILINGUAL I18N (ARABIC / ENGLISH) & USER SETTINGS PERSISTENCE
# =============================================================================
TRANSLATIONS: dict[str, dict[str, str]] = {
    "ar": {
        "lang_toggle_btn": "🌐 English",
        "badge_oss": "MIT • مجاني",
        "bridge_connected": "جسر :{port} ✓",
        "bridge_unavailable": "جسر: متوقف",
        "btn_about": "حول",
        "btn_extension": "🧩 إضافة المتصفح",
        "ext_dialog_title": "تثبيت إضافة المتصفح — {app}",
        "ext_dialog_header": "⚡ ربط المتصفح بـ Yassin Downloader (بدون متجر)",
        "ext_dialog_sub": "الإضافة مدمجة داخل البرنامج ومستخرجة في المسار الدائم أدناه:",
        "ext_btn_copy": "📋 نسخ المسار",
        "ext_btn_copied": "✓ تم النسخ!",
        "ext_btn_open_folder": "📂 فتح المجلد",
        "ext_browsers_hdr": "اضغط على متصفحك لفتح صفحة الإضافات ونسخ المسار تلقائياً:",
        "ext_open_browser_btn": "🌐 فتح إضافات {name} + نسخ المسار",
        "ext_no_browsers": "لم يتم العثور على Chrome أو Edge تلقائياً — يمكنك فتح chrome://extensions يدوياً.",
        "ext_steps": (
            "الخطوات السريعة (مرة واحدة فقط):\n"
            "1. فعّل خيار «وضع المطور / Developer mode» في أعلى صفحة الإضافات.\n"
            "2. اضغط «تحميل إضافة غير مضغوطة / Load unpacked».\n"
            "3. اضغط Ctrl+V في شريط المسار بالأعلى ثم اضغط «Select Folder»."
        ),
        "ext_autostart_lbl": "تشغيل Yassin Downloader تلقائياً مع بدء Windows (لالتقاط التحميلات دائماً)",
        "ext_btn_close": "إغلاق",
        "lbl_file_url": "رابط الملف:",
        "btn_add_download": "+ إضافة وتحميل",
        "lbl_save_dir": "مجلد الحفظ:",
        "btn_browse": "تصفح",
        "lbl_connections": "الاتصالات:",
        "lbl_speed_limit": "حد السرعة (KB/s):",
        "lbl_queue": "الطابور:",
        "clip_on": "مراقبة الحافظة: مفعّل ✓",
        "clip_off": "مراقبة الحافظة: متوقف",
        "empty_banner": (
            "{app} v{ver}\n"
            "تطوير: {author}\n\n"
            "جسر المتصفح يعمل الآن على المنفذ المحلي {port} لاستقبال التحميلات تلقائياً من Chrome / Edge.\n"
            "أو انسخ أي رابط مباشر أو الصقه في الأعلى للبدء فوراً."
        ),
        "footer_ready": "جاهز • المهام: 0 • السرعة الكلية: 0 B/s",
        "footer_stats": "المهام الكلية: {total}  •  النشطة: {active}/{max_conc}  •  السرعة الإجمالية: {speed}/s",
        "footer_copyright": "© 2026 {author}  •  مفتوح المصدر (MIT)",
        "card_speed_limit": "حد السرعة (KB/s):",
        "btn_apply": "تطبيق",
        "btn_pause": "إيقاف مؤقت",
        "btn_resume": "استئناف",
        "btn_done": "مكتمل",
        "btn_remove": "حذف",
        "btn_refresh_url": "🔗 تحديث الرابط",
        "refresh_dlg_title": "تحديث رابط التحميل — {app}",
        "refresh_dlg_header": "🔗 تحديث رابط التحميل (استكمال بدون فقدان ما تم تحميله)",
        "refresh_dlg_desc": "إذا انتهت صلاحية رابط التحميل (مثل روابط Hugging Face / AWS المؤقتة)، الصق الرابط الجديد هنا لاستكمال الملف «{name}» من آخر نقطة:",
        "refresh_dlg_apply": "✓ تحديث واستئناف التحميل",
        "refresh_dlg_cancel": "إلغاء",
        "st_queued": "في الطابور",
        "st_probing": "اتصال أولي...",
        "st_downloading": "جارٍ التحميل",
        "st_merging": "دمج الأجزاء {pct}%",
        "st_paused": "متوقف مؤقتاً",
        "st_completed": "مكتمل",
        "st_error": "خطأ",
        "st_canceled": "ملغى",
        "limit_set": "محدد: {kbps} KB/s",
        "limit_unlimited": "مفتوح",
        "unknown_size": "غير معروف",
        "card_error_prefix": "خطأ: {err}",
        "card_stats": "{dl} / {tot} ({pct:.1f}%)  •  {spd}/s ({lim})  •  اتصالات: {act}/{max_c}  •  المتبقي: {eta}",
        "card_stats_init": "0 B / --  •  0 KB/s  •  اتصالات: 0  •  المتبقي: --:--",
        "clip_dialog_title": "{app} — تم التقاط رابط",
        "clip_dialog_msg": "تم نسخ رابط تحميل مباشر:\n{url}\n\nهل تريد بدء التحميل الآن؟",
        "invalid_url_title": "رابط غير صالح",
        "invalid_url_msg": "يرجى إدخال رابط يبدأ بـ http:// أو https://",
        "about_title": "حول {app}",
        "about_body": (
            "{app} — الإصدار {ver}\n"
            "المطور: {author}\n\n"
            "الترخيص: MIT License (مفتوح المصدر ومجاني تماماً)\n"
            "برنامج مفتوح المصدر ومجاني تماماً للأبد، وقابل للتعديل والتطوير.\n\n"
            "المزايا المدمجة:\n"
            "• واجهة ثنائية اللغة (العربية / الإنجليزية) مع تبديل فوري وحفظ التفضيل\n"
            "• التقاط وإجبار التحميلات من Chrome/Edge عبر إضافة المتصفح (منفذ محلي {port})\n"
            "• نقل تلقائي للكوكيز وReferer للروابط المحمية بتسجيل دخول\n"
            "• مراقبة الحافظة التلقائية للروابط المباشرة\n"
            "• تقسيم ديناميكي متعدد الاتصالات + تحديد سرعة حي لكل ملف"
        ),
    },
    "en": {
        "lang_toggle_btn": "🌐 العربية",
        "badge_oss": "MIT • Free",
        "bridge_connected": "Bridge :{port} ✓",
        "bridge_unavailable": "Bridge: OFF",
        "btn_about": "About",
        "btn_extension": "🧩 Extension",
        "ext_dialog_title": "Browser Extension Setup — {app}",
        "ext_dialog_header": "⚡ Connect Browser to Yassin Downloader (No Store Needed)",
        "ext_dialog_sub": "The extension is bundled inside the app and synced to this permanent folder:",
        "ext_btn_copy": "📋 Copy Path",
        "ext_btn_copied": "✓ Copied!",
        "ext_btn_open_folder": "📂 Open Folder",
        "ext_browsers_hdr": "Click your browser to open its Extensions page & auto-copy the folder path:",
        "ext_open_browser_btn": "🌐 Open {name} Extensions + Copy Path",
        "ext_no_browsers": "No Chromium browser auto-detected — open chrome://extensions manually.",
        "ext_steps": (
            "Quick 1-Time Setup:\n"
            "1. Turn ON «Developer mode» at the top-right of the Extensions page.\n"
            "2. Click «Load unpacked».\n"
            "3. Press Ctrl+V in the folder path bar and click «Select Folder»."
        ),
        "ext_autostart_lbl": "Start Yassin Downloader automatically with Windows (always ready to catch downloads)",
        "ext_btn_close": "Close",
        "lbl_file_url": "File URL:",
        "btn_add_download": "+ Add & Download",
        "lbl_save_dir": "Save Folder:",
        "btn_browse": "Browse",
        "lbl_connections": "Connections:",
        "lbl_speed_limit": "Speed Limit (KB/s):",
        "lbl_queue": "Queue:",
        "clip_on": "Clipboard Watch: ON ✓",
        "clip_off": "Clipboard Watch: OFF",
        "empty_banner": (
            "{app} v{ver}\n"
            "Developed by: {author}\n\n"
            "Browser Bridge is active on local port {port} to intercept downloads from Chrome / Edge.\n"
            "Or copy any direct link / paste a URL above to start downloading immediately."
        ),
        "footer_ready": "Ready • Tasks: 0 • Total Speed: 0 B/s",
        "footer_stats": "Total Tasks: {total}  •  Active: {active}/{max_conc}  •  Total Speed: {speed}/s",
        "footer_copyright": "© 2026 {author}  •  Open Source (MIT)",
        "card_speed_limit": "Speed Limit (KB/s):",
        "btn_apply": "Apply",
        "btn_pause": "Pause",
        "btn_resume": "Resume",
        "btn_done": "Done",
        "btn_remove": "Remove",
        "btn_refresh_url": "🔗 Update URL",
        "refresh_dlg_title": "Refresh Download URL — {app}",
        "refresh_dlg_header": "🔗 Refresh Download Address (Resume Without Losing Progress)",
        "refresh_dlg_desc": "If a temporary CDN link expired (e.g. Hugging Face / AWS S3 HTTP 403), paste a fresh download URL below to resume «{name}» right where it stopped:",
        "refresh_dlg_apply": "✓ Update & Resume",
        "refresh_dlg_cancel": "Cancel",
        "st_queued": "Queued",
        "st_probing": "Connecting...",
        "st_downloading": "Downloading",
        "st_merging": "Merging {pct}%",
        "st_paused": "Paused",
        "st_completed": "Completed",
        "st_error": "Error",
        "st_canceled": "Canceled",
        "limit_set": "Limit: {kbps} KB/s",
        "limit_unlimited": "Unlimited",
        "unknown_size": "Unknown",
        "card_error_prefix": "Error: {err}",
        "card_stats": "{dl} / {tot} ({pct:.1f}%)  •  {spd}/s ({lim})  •  Conns: {act}/{max_c}  •  ETA: {eta}",
        "card_stats_init": "0 B / --  •  0 KB/s  •  Conns: 0  •  ETA: --:--",
        "clip_dialog_title": "{app} — Link Captured",
        "clip_dialog_msg": "Direct download link detected in clipboard:\n{url}\n\nStart downloading now?",
        "invalid_url_title": "Invalid URL",
        "invalid_url_msg": "Please enter a valid URL starting with http:// or https://",
        "about_title": "About {app}",
        "about_body": (
            "{app} — Version {ver}\n"
            "Developer: {author}\n\n"
            "License: MIT License (100% Free & Open Source)\n"
            "Free forever, open source, and designed to be extended.\n\n"
            "Built-in Features:\n"
            "• Bilingual UI (Arabic / English) with instant switching & saved preference\n"
            "• Automatic browser download interception for Chrome/Edge (local port {port})\n"
            "• Automatic Cookie & Referer forwarding for authenticated downloads\n"
            "• Smart Clipboard Auto-Catch for direct file links\n"
            "• Dynamic multi-part chunking + live per-file speed limiter"
        ),
    },
}


def tr(lang: str, key: str, **kwargs) -> str:
    table = TRANSLATIONS.get(lang, TRANSLATIONS["ar"])
    template = table.get(key, TRANSLATIONS["ar"].get(key, key))
    return template.format(**kwargs) if kwargs else template


def get_settings_path() -> str:
    appdata = os.environ.get("APPDATA")
    if appdata:
        return os.path.join(appdata, "YassinDownloader", "settings.json")
    return os.path.join(os.path.expanduser("~"), ".yassin_downloader_settings.json")


def load_user_settings() -> dict:
    path = get_settings_path()
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {"lang": "ar"}


def save_user_settings(data: dict) -> None:
    path = get_settings_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception:
        pass


def get_install_root() -> str:
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        return os.path.join(local_app, "YassinDownloader")
    return os.path.join(os.path.expanduser("~"), ".yassin_downloader")


def ensure_extension_extracted() -> str:
    """Sync bundled browser_extension files into a permanent user directory."""
    dest = os.path.join(get_install_root(), "browser_extension")
    candidates: list[str] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(os.path.join(meipass, "browser_extension"))
    candidates.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser_extension"))
    candidates.append(os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "browser_extension"))

    src = next((p for p in candidates if os.path.isfile(os.path.join(p, "manifest.json"))), None)
    if src and os.path.abspath(src) != os.path.abspath(dest):
        try:
            os.makedirs(dest, exist_ok=True)
            for name in os.listdir(src):
                s_item = os.path.join(src, name)
                d_item = os.path.join(dest, name)
                if os.path.isfile(s_item):
                    shutil.copy2(s_item, d_item)
        except Exception:
            if os.path.isfile(os.path.join(src, "manifest.json")):
                return src
    if os.path.isfile(os.path.join(dest, "manifest.json")):
        return dest
    return src or dest


def detect_installed_browsers() -> list[dict[str, str]]:
    """Detect installed Chromium-based browsers on Windows."""
    if sys.platform != "win32":
        return []
    pf = os.environ.get("PROGRAMFILES", r"C:\Program Files")
    pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
    local = os.environ.get("LOCALAPPDATA", "")

    specs = [
        (
            "Google Chrome",
            "chrome://extensions",
            [
                os.path.join(pf, "Google", "Chrome", "Application", "chrome.exe"),
                os.path.join(pf86, "Google", "Chrome", "Application", "chrome.exe"),
                os.path.join(local, "Google", "Chrome", "Application", "chrome.exe"),
            ],
        ),
        (
            "Microsoft Edge",
            "edge://extensions",
            [
                os.path.join(pf86, "Microsoft", "Edge", "Application", "msedge.exe"),
                os.path.join(pf, "Microsoft", "Edge", "Application", "msedge.exe"),
            ],
        ),
        (
            "Brave",
            "brave://extensions",
            [
                os.path.join(pf, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
                os.path.join(pf86, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
                os.path.join(local, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
            ],
        ),
        (
            "Opera",
            "opera://extensions",
            [
                os.path.join(local, "Programs", "Opera", "opera.exe"),
                os.path.join(local, "Programs", "Opera GX", "opera.exe"),
            ],
        ),
    ]
    found: list[dict[str, str]] = []
    for name, url, paths in specs:
        exe = next((p for p in paths if p and os.path.isfile(p)), None)
        if exe:
            found.append({"name": name, "url": url, "exe": exe})
    return found


def is_windows_autostart_enabled() -> bool:
    if sys.platform != "win32" or winreg is None:
        return False
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_READ,
        ) as key:
            val, _ = winreg.QueryValueEx(key, "YassinDownloader")
            return bool(val)
    except OSError:
        return False


def set_windows_autostart(enabled: bool, target_exe: str | None = None) -> bool:
    if sys.platform != "win32" or winreg is None:
        return False
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            if enabled:
                if target_exe:
                    cmd = f'"{target_exe}"'
                elif getattr(sys, "frozen", False):
                    cmd = f'"{os.path.abspath(sys.executable)}"'
                else:
                    cmd = f'"{sys.executable}" "{os.path.abspath(__file__)}"'
                winreg.SetValueEx(key, "YassinDownloader", 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, "YassinDownloader")
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False

# =============================================================================
# 1. HIGH-THROUGHPUT TURBO ENGINE CONSTANTS (v2.4.0)
# =============================================================================
BASE_MIN_CHUNK = 262_144              # 256 KiB minimum split floor
FAST_MIN_CHUNK = 2 * 1024 * 1024      # 2 MiB floor on high-speed links (> 1 MiB/s)
FAST_SPEED_THRESHOLD = 1024 * 1024    # 1 MiB/s threshold
LOOKAHEAD_SEC = 1.0                   # Predictive lookahead for work stealing
SPEED_GATE_RATIO = 0.85               # Do not split further if >= 85% of per-file speed limit
RECV_BLOCK_SIZE = 1024 * 1024         # 1 MiB zero-copy socket readinto() buffer
HTTP_MAKEFILE_BUF = 512 * 1024        # 512 KiB HTTPResponse socket read buffer
SOCKET_RCVBUF_SIZE = 4 * 1024 * 1024  # 4 MiB on non-Windows (Windows uses native TCP Auto-Tuning)
FILE_WRITE_BUFFER = 2 * 1024 * 1024   # 2 MiB buffered disk I/O per worker
COPY_BUF_PRIMARY = 8 * 1024 * 1024    # 8 MiB merge buffer (fallback mode)
COPY_BUF_FALLBACK = 2 * 1024 * 1024   # 2 MiB fallback merge buffer
CMP_PREFIX_BYTES = 512                # Signature length for Range-ignore (CmpWSF) guard
DNS_CACHE_TTL = 300.0                 # 5-minute DNS cache to avoid per-chunk lookups
DEFAULT_TIMEOUT = 20.0
USER_AGENT = f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) YassinDownloader/{APP_VERSION}"

CLIPBOARD_EXTENSIONS = (
    ".zip", ".rar", ".7z", ".tar", ".gz", ".xz", ".bz2",
    ".exe", ".msi", ".apk", ".dmg", ".iso", ".img", ".bin", ".deb", ".rpm",
    ".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".mp3", ".flac", ".wav",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".epub",
)

_SHARED_SSL_CONTEXT: ssl.SSLContext | None = None
_SSL_LOCK = threading.Lock()


def get_shared_ssl_context() -> ssl.SSLContext:
    global _SHARED_SSL_CONTEXT
    if _SHARED_SSL_CONTEXT is None:
        with _SSL_LOCK:
            if _SHARED_SSL_CONTEXT is None:
                ctx = ssl.create_default_context()
                ctx.check_hostname = True
                ctx.verify_mode = ssl.CERT_REQUIRED
                _SHARED_SSL_CONTEXT = ctx
    return _SHARED_SSL_CONTEXT


# =============================================================================
# 2. TURBO HTTP / HTTPS CONNECTION (DNS Cache + Windows TCP Auto-Tuning + 512 KiB Buffer)
# =============================================================================
class DNSCache:
    """Thread-safe TTL cache for DNS getaddrinfo lookups."""

    _lock = threading.Lock()
    _cache: dict[tuple[str, int], tuple[float, list]] = {}

    @classmethod
    def resolve(cls, host: str, port: int) -> list:
        key = (host.lower(), int(port))
        now = time.monotonic()
        with cls._lock:
            entry = cls._cache.get(key)
            if entry and (now - entry[0]) < DNS_CACHE_TTL:
                return entry[1]
        infos = socket.getaddrinfo(host, port, socket.AF_UNSPEC, socket.SOCK_STREAM)
        with cls._lock:
            cls._cache[key] = (now, infos)
        return infos

    @classmethod
    def invalidate(cls, host: str, port: int) -> None:
        with cls._lock:
            cls._cache.pop((host.lower(), int(port)), None)


class FastHTTPResponse(http.client.HTTPResponse):
    def __init__(self, sock, debuglevel=0, method=None, url=None):
        super().__init__(sock, debuglevel=debuglevel, method=method, url=url)
        try:
            self.fp.close()
        except Exception:
            pass
        self.fp = sock.makefile("rb", buffering=HTTP_MAKEFILE_BUF)


def _tune_socket(sock: socket.socket) -> None:
    try:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    except OSError:
        pass
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    except OSError:
        pass
    # On Windows 10/11, manually setting SO_RCVBUF disables native TCP Receive Window Auto-Tuning,
    # which throttles high-BDP (high-latency) links. Let Windows Auto-Tuning scale up to 16 MiB!
    if sys.platform != "win32":
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, SOCKET_RCVBUF_SIZE)
        except OSError:
            pass


def _create_tuned_socket(host: str, port: int, timeout: float | None) -> socket.socket:
    last_err: OSError | None = None
    infos = DNSCache.resolve(host, port)
    for af, socktype, proto, _canon, sa in infos:
        s: socket.socket | None = None
        try:
            s = socket.socket(af, socktype, proto)
            if timeout is not None:
                s.settimeout(timeout)
            _tune_socket(s)
            s.connect(sa)
            return s
        except OSError as exc:
            last_err = exc
            if s is not None:
                try:
                    s.close()
                except OSError:
                    pass
    DNSCache.invalidate(host, port)
    if last_err is not None:
        raise last_err
    raise OSError(f"Unable to connect to {host}:{port}")


class FastHTTPConnection(http.client.HTTPConnection):
    response_class = FastHTTPResponse

    def connect(self) -> None:
        try:
            self.sock = _create_tuned_socket(self.host, self.port, self.timeout)
        except OSError:
            super().connect()
            if self.sock:
                _tune_socket(self.sock)


class FastHTTPSConnection(http.client.HTTPSConnection):
    response_class = FastHTTPResponse

    def connect(self) -> None:
        try:
            raw_sock = _create_tuned_socket(self.host, self.port, self.timeout)
            server_hostname = self._tunnel_host if getattr(self, "_tunnel_host", None) else self.host
            self.sock = self._context.wrap_socket(raw_sock, server_hostname=server_hostname)
        except OSError:
            super().connect()
            if self.sock:
                _tune_socket(self.sock)


# =============================================================================
# 3. DATA MODELS & CRASH-SAFE ATOMIC PERSISTENCE
# =============================================================================
@dataclass
class ChunkNode:
    id: int
    start_pos: int
    end_pos: int
    file_path: str
    next_id: int | None = None
    downloaded: int = 0
    skip_bytes: int = 0
    completed: bool = False
    active: bool = False
    speed_bps: float = 0.0
    has_received_data: bool = False

    def to_persisted(self) -> dict:
        return {
            "id": self.id,
            "start_pos": self.start_pos,
            "end_pos": self.end_pos,
            "next_id": self.next_id,
            "file_path": self.file_path,
            "skip_bytes": self.skip_bytes,
            "completed": self.completed,
            "downloaded": self.downloaded,
        }


def save_state_atomic(state_path: str, meta: dict, do_fsync: bool = False) -> None:
    tmp_path = state_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)
        f.flush()
        if do_fsync:
            os.fsync(f.fileno())
    os.replace(tmp_path, state_path)


# =============================================================================
# 4. PER-FILE LIVE SPEED LIMITER (Lock-Free Unlimited Fast Path)
# =============================================================================
class TokenBucketLimiter:
    def __init__(self, rate_kbps: float = 0.0) -> None:
        self._lock = threading.Lock()
        self._rate_bps: float = max(0.0, rate_kbps * 1024.0)
        self._unlimited: bool = (self._rate_bps <= 0.0)
        self._tokens: float = self._rate_bps
        self._last_ts: float = time.monotonic()

    @property
    def rate_kbps(self) -> float:
        return self._rate_bps / 1024.0

    @property
    def rate_bps(self) -> float:
        return self._rate_bps

    def set_rate_kbps(self, rate_kbps: float) -> None:
        with self._lock:
            self._rate_bps = max(0.0, float(rate_kbps) * 1024.0)
            self._unlimited = (self._rate_bps <= 0.0)
            self._tokens = min(self._tokens, self._rate_bps) if not self._unlimited else 0.0
            self._last_ts = time.monotonic()

    def recommended_read_size(self) -> int:
        if self._unlimited:
            return RECV_BLOCK_SIZE
        rate = self._rate_bps
        if rate <= 65_536:
            return 8_192
        if rate <= 262_144:
            return 32_768
        if rate <= 1_048_576:
            return 65_536
        return RECV_BLOCK_SIZE

    def consume(self, num_bytes: int, stop_event: threading.Event) -> None:
        if self._unlimited or num_bytes <= 0:
            return
        while not stop_event.is_set():
            with self._lock:
                rate = self._rate_bps
                if rate <= 0.0:
                    return
                now = time.monotonic()
                elapsed = max(0.0, now - self._last_ts)
                self._last_ts = now
                capacity = max(rate * 0.5, 32_768.0)
                self._tokens = min(capacity, self._tokens + elapsed * rate)
                if self._tokens >= num_bytes:
                    self._tokens -= num_bytes
                    return
                deficit = num_bytes - self._tokens
                wait_sec = min(deficit / rate, 0.15)
            stop_event.wait(wait_sec)


# =============================================================================
# 5. INPUT MANAGER & ZERO-WASTE STREAM OPENER (Supports Browser Cookies/Referer)
# =============================================================================
class InputManager:
    @staticmethod
    def sanitize_filename(name: str) -> str:
        name = unquote(name).strip().strip('"').strip("'")
        name = re.sub(r'[\\/*?:"<>|\r\n\t]+', "_", name)
        return name or "downloaded_file.bin"

    @staticmethod
    def looks_like_download_url(text: str) -> bool:
        t = text.strip()
        if not t.startswith(("http://", "https://")) or "\n" in t or " " in t:
            return False
        path_lower = urlparse(t).path.lower()
        return any(path_lower.endswith(ext) for ext in CLIPBOARD_EXTENSIONS)

    @staticmethod
    def open_http_connection(parsed, timeout: float = DEFAULT_TIMEOUT) -> http.client.HTTPConnection:
        host = parsed.hostname
        if not host:
            raise ValueError("رابط غير صالح: اسم المضيف مفقود.")
        if parsed.scheme == "https":
            port = parsed.port or 443
            return FastHTTPSConnection(host, port, timeout=timeout, context=get_shared_ssl_context())
        if parsed.scheme == "http":
            port = parsed.port or 80
            return FastHTTPConnection(host, port, timeout=timeout)
        raise ValueError(f"بروتوكول غير مدعوم: {parsed.scheme}")

    @staticmethod
    def _same_origin_for_cookies(original_url: str, target_url: str) -> bool:
        p1 = urlparse(original_url)
        p2 = urlparse(target_url)
        h1 = (p1.hostname or "").lower()
        h2 = (p2.hostname or "").lower()
        if not h1 or not h2:
            return False
        if h1 in ("127.0.0.1", "localhost", "::1") or h2 in ("127.0.0.1", "localhost", "::1"):
            return p1.netloc.lower() == p2.netloc.lower()
        return h1 == h2 or h2.endswith("." + h1)

    @classmethod
    def build_request_headers(
        cls,
        extra_headers: dict[str, str] | None,
        original_url: str,
        target_url: str,
        connection: str = "close",
        strip_auth: bool = False,
    ) -> dict[str, str]:
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "*/*",
            "Accept-Encoding": "identity",
            "Connection": connection,
        }
        same_origin = cls._same_origin_for_cookies(original_url, target_url)
        if extra_headers:
            for k, v in extra_headers.items():
                if not v:
                    continue
                kl = k.lower()
                if kl in ("cookie", "authorization") and (not same_origin or strip_auth):
                    continue
                if kl == "referer" and strip_auth:
                    continue
                headers[k] = v
        return headers

    @classmethod
    def resolve_fresh_url(
        cls,
        url: str,
        extra_headers: dict[str, str] | None = None,
        max_redirects: int = 10,
    ) -> str:
        """Re-follow redirects from the permanent origin URL to obtain a fresh signed CDN URL."""
        original_url = url.strip()
        current_url = original_url

        for _ in range(max_redirects):
            parsed = urlparse(current_url)
            path = parsed.path or "/"
            if parsed.query:
                path += "?" + parsed.query

            req_headers = cls.build_request_headers(
                extra_headers, original_url, current_url, connection="close"
            )
            req_headers["Range"] = "bytes=0-0"

            conn = cls.open_http_connection(parsed)
            resp: http.client.HTTPResponse | None = None
            try:
                conn.request("GET", path, headers=req_headers)
                resp = conn.getresponse()
                status = resp.status
                resp_headers = {k.lower(): v for k, v in resp.getheaders()}
                if status in (301, 302, 303, 307, 308) and "location" in resp_headers:
                    current_url = urljoin(current_url, resp_headers["location"])
                    continue
                if status in (200, 206):
                    return current_url
                raise RuntimeError(f"تعذر تجديد الرابط: HTTP {status}")
            finally:
                if resp is not None:
                    try:
                        resp.close()
                    except Exception:
                        pass
                try:
                    conn.close()
                except Exception:
                    pass
        raise RuntimeError("تم تجاوز الحد الأقصى لإعادة التوجيه أثناء تجديد الرابط.")

    @classmethod
    def open_initial_stream(
        cls,
        url: str,
        extra_headers: dict[str, str] | None = None,
        suggested_filename: str | None = None,
        max_redirects: int = 10,
    ) -> tuple[http.client.HTTPConnection, http.client.HTTPResponse, str, int, bool, str]:
        original_url = url.strip()
        current_url = original_url

        for _ in range(max_redirects):
            parsed = urlparse(current_url)
            path = parsed.path or "/"
            if parsed.query:
                path += "?" + parsed.query

            req_headers = cls.build_request_headers(
                extra_headers, original_url, current_url, connection="keep-alive"
            )
            req_headers["Range"] = "bytes=0-"

            conn = cls.open_http_connection(parsed)
            try:
                conn.request("GET", path, headers=req_headers)
                resp = conn.getresponse()
                status = resp.status
                resp_headers = {k.lower(): v for k, v in resp.getheaders()}

                if status in (301, 302, 303, 307, 308) and "location" in resp_headers:
                    resp.close()
                    conn.close()
                    current_url = urljoin(current_url, resp_headers["location"])
                    continue

                if status not in (200, 206):
                    resp.close()
                    conn.close()
                    raise RuntimeError(f"رفض الخادم الطلب برمز HTTP {status}")

                total_size = -1
                accepts_ranges = False

                if status == 206:
                    accepts_ranges = True
                    cr = resp_headers.get("content-range", "")
                    m = re.search(r"/(\d+)\s*$", cr)
                    if m:
                        total_size = int(m.group(1))
                    else:
                        cl = resp_headers.get("content-length")
                        if cl and cl.isdigit():
                            total_size = int(cl)
                else:
                    cl = resp_headers.get("content-length")
                    if cl and cl.isdigit():
                        total_size = int(cl)
                    ar = resp_headers.get("accept-ranges", "").lower()
                    accepts_ranges = ("bytes" in ar) and (total_size > 0)

                filename = cls._extract_filename(current_url, resp_headers, suggested_filename)
                return conn, resp, current_url, total_size, (accepts_ranges and total_size > 0), filename
            except Exception:
                conn.close()
                raise

        raise RuntimeError("تم تجاوز الحد الأقصى لإعادة التوجيه (Redirects).")

    @classmethod
    def _extract_filename(cls, url: str, resp_headers: dict[str, str], suggested: str | None = None) -> str:
        cd = resp_headers.get("content-disposition", "")
        m_utf8 = re.search(r"filename\*\s*=\s*UTF-8''([^;]+)", cd, re.IGNORECASE)
        if m_utf8:
            return cls.sanitize_filename(m_utf8.group(1))
        m_std = re.search(r'filename\s*=\s*"?([^";]+)"?', cd, re.IGNORECASE)
        if m_std:
            return cls.sanitize_filename(m_std.group(1))
        if suggested and suggested.strip():
            return cls.sanitize_filename(os.path.basename(suggested.strip()))
        path = urlparse(url).path
        base = os.path.basename(path)
        if base:
            return cls.sanitize_filename(base)
        return f"download_{int(time.time())}.bin"

    @staticmethod
    def unique_output_path(folder: str, filename: str) -> str:
        os.makedirs(folder, exist_ok=True)
        base, ext = os.path.splitext(filename)
        candidate = os.path.join(folder, filename)
        idx = 1
        while os.path.exists(candidate):
            candidate = os.path.join(folder, f"{base} ({idx}){ext}")
            idx += 1
        return candidate


# =============================================================================
# 6. CRASH-SAFE MERGER
# =============================================================================
class CrashSafeMerger:
    @staticmethod
    def validate_and_heal(chunks: dict[int, ChunkNode], total_size: int) -> list[ChunkNode]:
        ordered: list[ChunkNode] = []
        cur_id: int | None = 0
        seen: set[int] = set()

        while cur_id is not None:
            if cur_id in seen or cur_id not in chunks:
                raise RuntimeError(f"تلف في تسلسل قائمة الأجزاء عند المعرف {cur_id}")
            seen.add(cur_id)
            node = chunks[cur_id]
            if not node.completed:
                raise RuntimeError(f"لا يمكن الدمج: الجزء {node.id} غير مكتمل بعد.")
            if not os.path.exists(node.file_path):
                raise FileNotFoundError(f"ملف الجزء المؤقت مفقود: {node.file_path}")
            ordered.append(node)
            cur_id = node.next_id

        for idx, node in enumerate(ordered):
            if total_size > 0:
                next_start = ordered[idx + 1].start_pos if idx + 1 < len(ordered) else total_size
                if next_start <= node.start_pos:
                    raise RuntimeError(f"انتهاك ترتيب الأجزاء عند id={node.id}")
                expected_len = (next_start - node.start_pos) + node.skip_bytes
                actual_len = os.path.getsize(node.file_path)
                if actual_len < expected_len:
                    raise RuntimeError(
                        f"نقص في حجم الجزء {node.id}: الفعلي={actual_len}، المتوقع={expected_len}"
                    )
                if actual_len > expected_len:
                    with open(node.file_path, "r+b") as f:
                        f.truncate(expected_len)
                        f.flush()
        return ordered

    @classmethod
    def merge(
        cls,
        chunks: dict[int, ChunkNode],
        state_path: str,
        final_output_path: str,
        total_size: int,
        persist_fn: Callable[[bool], None],
        progress_cb: Callable[[float], None] | None = None,
    ) -> None:
        ordered = cls.validate_and_heal(chunks, total_size)
        head = ordered[0]

        if head.skip_bytes > 0:
            tmp0 = head.file_path + "_tmp"
            os.replace(head.file_path, tmp0)
            try:
                with open(tmp0, "rb") as src, open(head.file_path, "wb", buffering=FILE_WRITE_BUFFER) as dst:
                    src.seek(head.skip_bytes)
                    while data := src.read(COPY_BUF_PRIMARY):
                        dst.write(data)
                    dst.flush()
                os.remove(tmp0)
                head.skip_bytes = 0
                persist_fn(True)
            except Exception:
                if os.path.exists(tmp0) and not os.path.exists(head.file_path):
                    os.replace(tmp0, head.file_path)
                raise

        try:
            buf = bytearray(COPY_BUF_PRIMARY)
        except MemoryError:
            buf = bytearray(COPY_BUF_FALLBACK)
        view = memoryview(buf)

        total_to_merge = max(1, len(ordered) - 1)
        with open(head.file_path, "r+b", buffering=FILE_WRITE_BUFFER) as dst:
            dst.seek(0, os.SEEK_END)
            for idx, node in enumerate(ordered[1:], start=1):
                start_pos_in_dst = dst.tell()
                try:
                    with open(node.file_path, "rb", buffering=FILE_WRITE_BUFFER) as src:
                        if node.skip_bytes:
                            src.seek(node.skip_bytes)
                        while True:
                            n = src.readinto(view)
                            if not n:
                                break
                            written = dst.write(view[:n])
                            if written != n:
                                raise IOError(f"فشل كتابة كامل المخزن للجزء {node.id}")
                    dst.flush()
                except Exception:
                    dst.truncate(start_pos_in_dst)
                    dst.flush()
                    raise

                head.next_id = node.next_id
                chunks.pop(node.id, None)
                persist_fn(True)
                try:
                    os.remove(node.file_path)
                except OSError:
                    pass
                if progress_cb:
                    progress_cb(idx / total_to_merge)
            os.fsync(dst.fileno())

        real_size = os.path.getsize(head.file_path)
        if total_size > 0 and real_size != total_size:
            raise RuntimeError(f"عدم تطابق الحجم النهائي: الفعلي={real_size}، المتوقع={total_size}")

        os.makedirs(os.path.dirname(os.path.abspath(final_output_path)), exist_ok=True)
        shutil.move(head.file_path, final_output_path)
        if os.path.exists(state_path):
            try:
                os.remove(state_path)
            except OSError:
                pass


# =============================================================================
# 7. HIGH-THROUGHPUT DYNAMIC MULTI-PART DOWNLOAD TASK
# =============================================================================
class DownloadTask:
    def __init__(
        self,
        task_id: int,
        url: str,
        save_dir: str,
        max_connections: int = 8,
        speed_limit_kbps: float = 0.0,
        extra_headers: dict[str, str] | None = None,
        suggested_filename: str | None = None,
        on_done_callback: Callable[["DownloadTask"], None] | None = None,
    ) -> None:
        self.task_id = task_id
        self.url = url.strip()
        self.final_url = self.url
        self.save_dir = save_dir
        self.max_connections = max(1, min(32, int(max_connections)))
        self.extra_headers: dict[str, str] = dict(extra_headers or {})
        self.suggested_filename = suggested_filename
        self.limiter = TokenBucketLimiter(speed_limit_kbps)
        self.on_done_callback = on_done_callback

        fallback_name = suggested_filename or os.path.basename(urlparse(self.url).path) or f"task_{task_id}"
        self.filename = InputManager.sanitize_filename(fallback_name)
        self.output_path = ""
        self.part_file_path = ""
        self.direct_offset_mode = False
        self.work_dir = os.path.join(self.save_dir, f".yassin_tmp_{task_id}_{int(time.time())}")
        self.state_path = os.path.join(self.work_dir, "state.json")

        self.status = "Queued"
        self.error_msg = ""
        self.total_size = -1
        self.accepts_ranges = False
        self.range_fallback_triggered = False
        self.merge_progress = 0.0

        self._lock = threading.RLock()
        self._state_io_lock = threading.Lock()
        self._url_refresh_lock = threading.Lock()
        self._last_url_refresh_ts: float = 0.0
        self._stop_event = threading.Event()
        self._cancel_requested = False

        self.chunks: dict[int, ChunkNode] = {}
        self._next_chunk_id = 1
        self._chunk0_prefix: bytes | None = None
        self._workers: list[threading.Thread] = []
        self._coordinator_thread: threading.Thread | None = None

    def set_speed_limit_kbps(self, kbps: float) -> None:
        self.limiter.set_rate_kbps(kbps)

    def start(self) -> None:
        with self._lock:
            if self.status in ("Probing", "Downloading", "Merging", "Completed"):
                return
            self._stop_event.clear()
            self._cancel_requested = False
            self.error_msg = ""
            self.status = "Probing" if self.total_size == -1 else "Downloading"
            self._coordinator_thread = threading.Thread(target=self._run_session, daemon=True)
            self._coordinator_thread.start()

    def pause(self) -> None:
        with self._lock:
            if self.status in ("Downloading", "Probing", "Queued"):
                self.status = "Paused"
                self._stop_event.set()

    def update_url(
        self,
        new_url: str,
        extra_headers: dict[str, str] | None = None,
        auto_resume: bool = True,
    ) -> None:
        """Replace an expired download URL while keeping all already-downloaded chunks intact."""
        clean = new_url.strip()
        if not clean.startswith(("http://", "https://")):
            return
        was_running = self.status in ("Downloading", "Probing")
        if was_running:
            self.pause()
        coord = self._coordinator_thread
        if coord and coord.is_alive() and coord is not threading.current_thread():
            coord.join(timeout=4.0)
        with self._lock:
            self.url = clean
            self.final_url = clean
            if extra_headers is not None:
                self.extra_headers = dict(extra_headers)
            self.error_msg = ""
            if self.status == "Error":
                self.status = "Paused"
        self._persist_state(do_fsync=False)
        if auto_resume and self.status != "Completed":
            self.start()

    def _refresh_final_url(self, failed_url: str) -> bool:
        """Thread-safe refresh of an expired presigned CDN URL from self.url."""
        with self._url_refresh_lock:
            with self._lock:
                if self.final_url != failed_url:
                    return True  # Another worker already refreshed the CDN URL
                origin_url = self.url
                headers_copy = dict(self.extra_headers)
            if time.monotonic() - self._last_url_refresh_ts < 1.5:
                with self._lock:
                    return self.final_url != failed_url
            try:
                fresh = InputManager.resolve_fresh_url(origin_url, extra_headers=headers_copy)
            except Exception:
                return False
            self._last_url_refresh_ts = time.monotonic()
            with self._lock:
                changed = (fresh != failed_url)
                self.final_url = fresh
            if changed:
                self._persist_state(do_fsync=False)
            return changed

    def cancel(self) -> None:
        with self._lock:
            self._cancel_requested = True
            self.status = "Canceled"
            self._stop_event.set()
        threading.Thread(target=self._cleanup_after_cancel, daemon=True).start()

    def _cleanup_after_cancel(self) -> None:
        if self._coordinator_thread and self._coordinator_thread.is_alive():
            self._coordinator_thread.join(timeout=3.0)
        if self.part_file_path and os.path.exists(self.part_file_path):
            try:
                os.remove(self.part_file_path)
            except OSError:
                pass
        shutil.rmtree(self.work_dir, ignore_errors=True)

    def snapshot(self) -> dict:
        with self._lock:
            downloaded = sum(c.downloaded for c in self.chunks.values())
            total_speed = sum(c.speed_bps for c in self.chunks.values() if c.active)
            active_conns = sum(1 for c in self.chunks.values() if c.active)
            segments = []
            if self.total_size > 0:
                for c in sorted(self.chunks.values(), key=lambda x: x.start_pos):
                    segments.append(
                        (
                            c.start_pos / self.total_size,
                            (c.start_pos + c.downloaded) / self.total_size,
                            (c.end_pos + 1) / self.total_size,
                            c.completed,
                        )
                    )
            return {
                "task_id": self.task_id,
                "filename": self.filename,
                "url": self.url,
                "status": self.status,
                "error": self.error_msg,
                "downloaded": downloaded,
                "total_size": self.total_size,
                "speed_bps": total_speed,
                "active_conns": active_conns,
                "max_conns": self.max_connections,
                "limit_kbps": self.limiter.rate_kbps,
                "segments": segments,
                "merge_progress": self.merge_progress,
                "output_path": self.output_path,
            }

    def _persist_state(self, do_fsync: bool = False) -> None:
        with self._lock:
            if not os.path.isdir(self.work_dir):
                return
            meta = {
                "url": self.final_url,
                "total_size": self.total_size,
                "accepts_ranges": self.accepts_ranges,
                "output_path": self.output_path,
                "chunks": {str(k): v.to_persisted() for k, v in self.chunks.items()},
            }
        with self._state_io_lock:
            if os.path.isdir(self.work_dir):
                save_state_atomic(self.state_path, meta, do_fsync=do_fsync)

    def _run_session(self) -> None:
        initial_conn: http.client.HTTPConnection | None = None
        initial_resp: http.client.HTTPResponse | None = None
        try:
            os.makedirs(self.work_dir, exist_ok=True)

            if self.total_size == -1:
                initial_conn, initial_resp, final_url, total_size, accepts_ranges, filename = (
                    InputManager.open_initial_stream(
                        self.url,
                        extra_headers=self.extra_headers,
                        suggested_filename=self.suggested_filename,
                    )
                )
                with self._lock:
                    if self._stop_event.is_set():
                        initial_resp.close()
                        initial_conn.close()
                        return
                    self.final_url = final_url
                    self.total_size = total_size
                    self.accepts_ranges = accepts_ranges
                    self.filename = filename
                    self.output_path = InputManager.unique_output_path(self.save_dir, self.filename)
                    self.status = "Downloading"
            else:
                # Resuming an existing task: refresh signed CDN redirect if origin differs or URL was updated
                try:
                    fresh = InputManager.resolve_fresh_url(self.url, extra_headers=self.extra_headers)
                    with self._lock:
                        self.final_url = fresh
                except Exception:
                    pass

            with self._lock:
                if not self.chunks:
                    if self.accepts_ranges and self.total_size > (2 * BASE_MIN_CHUNK):
                        # Zero-Merge Direct Offset Mode: all workers write directly to their exact byte
                        # offset inside one staging file on the target volume -> instant 0-second finish!
                        self.direct_offset_mode = True
                        self.part_file_path = self.output_path + ".yassin_part"
                        if not os.path.exists(self.part_file_path):
                            os.makedirs(os.path.dirname(os.path.abspath(self.part_file_path)), exist_ok=True)
                            with open(self.part_file_path, "wb"):
                                pass
                        max_useful = max(1, min(self.max_connections, self.total_size // (2 * BASE_MIN_CHUNK)))
                        slice_size = self.total_size // max_useful
                        for i in range(max_useful):
                            s_pos = i * slice_size
                            e_pos = (self.total_size - 1) if (i == max_useful - 1) else ((i + 1) * slice_size - 1)
                            nxt = (i + 1) if (i + 1 < max_useful) else None
                            self.chunks[i] = ChunkNode(
                                id=i,
                                start_pos=s_pos,
                                end_pos=e_pos,
                                file_path=self.part_file_path,
                                next_id=nxt,
                            )
                        self._next_chunk_id = max_useful
                    else:
                        self.direct_offset_mode = False
                        end0 = (self.total_size - 1) if self.total_size > 0 else -1
                        self.chunks[0] = ChunkNode(
                            id=0,
                            start_pos=0,
                            end_pos=end0,
                            file_path=os.path.join(self.work_dir, "part_0.chunk"),
                        )
                        self._next_chunk_id = 1
                else:
                    for c in self.chunks.values():
                        c.active = False
                        c.speed_bps = 0.0
                        if not self.direct_offset_mode and os.path.exists(c.file_path):
                            c.downloaded = max(0, os.path.getsize(c.file_path) - c.skip_bytes)
                        if self.total_size > 0 and c.end_pos >= c.start_pos:
                            needed = (c.end_pos - c.start_pos) + 1
                            if c.downloaded >= needed:
                                c.downloaded = needed
                                c.completed = True
            self._persist_state(do_fsync=False)

            with self._lock:
                incomplete = sorted([c for c in self.chunks.values() if not c.completed], key=lambda x: x.id)
                for ch in incomplete[: self.max_connections]:
                    if ch.id == 0 and ch.downloaded == 0 and initial_conn is not None and initial_resp is not None:
                        self._spawn_worker_for_chunk(ch, preopened=(initial_conn, initial_resp))
                        initial_conn = None
                        initial_resp = None
                    else:
                        self._spawn_worker_for_chunk(ch)

            if initial_resp is not None:
                initial_resp.close()
            if initial_conn is not None:
                initial_conn.close()

            while not self._stop_event.is_set():
                time.sleep(0.2)
                with self._lock:
                    if all(c.completed for c in self.chunks.values()):
                        break
                    alive = any(t.is_alive() for t in self._workers)
                    if not alive:
                        pending = [c for c in self.chunks.values() if not c.completed and not c.active]
                        if pending:
                            self._spawn_worker_for_chunk(pending[0])
                        else:
                            break

            for t in list(self._workers):
                t.join(timeout=5.0)

            self._persist_state(do_fsync=True)

            with self._lock:
                if self._cancel_requested:
                    self.status = "Canceled"
                    return
                if self._stop_event.is_set():
                    if self.status != "Error":
                        self.status = "Paused"
                    return
                if not all(c.completed for c in self.chunks.values()):
                    self.status = "Error"
                    if not self.error_msg:
                        self.error_msg = "لم تكتمل جميع الأجزاء."
                    return
                self.status = "Merging"

            if self.direct_offset_mode:
                # Zero-Merge instant commit: verify contiguous byte coverage and atomically rename!
                ordered = sorted(self.chunks.values(), key=lambda x: x.start_pos)
                cursor = 0
                for ch in ordered:
                    expected_len = (ch.end_pos - ch.start_pos) + 1
                    if ch.start_pos != cursor or ch.downloaded < expected_len:
                        raise RuntimeError(
                            f"فجوة في الأجزاء عند {cursor} (الجزء {ch.id}: start={ch.start_pos}, dl={ch.downloaded}/{expected_len})"
                        )
                    cursor = ch.end_pos + 1
                if self.total_size > 0 and cursor != self.total_size:
                    raise RuntimeError(f"عدم تطابق الحجم النهائي: الفعلي={cursor}، المتوقع={self.total_size}")
                with open(self.part_file_path, "r+b") as fp:
                    if self.total_size > 0:
                        fp.truncate(self.total_size)
                    fp.flush()
                    os.fsync(fp.fileno())
                os.replace(self.part_file_path, self.output_path)
            else:
                CrashSafeMerger.merge(
                    chunks=self.chunks,
                    state_path=self.state_path,
                    final_output_path=self.output_path,
                    total_size=self.total_size,
                    persist_fn=self._persist_state,
                    progress_cb=self._on_merge_progress,
                )
            shutil.rmtree(self.work_dir, ignore_errors=True)
            with self._lock:
                self.merge_progress = 1.0
                self.status = "Completed"

        except Exception as exc:
            if initial_resp is not None:
                try:
                    initial_resp.close()
                except Exception:
                    pass
            if initial_conn is not None:
                try:
                    initial_conn.close()
                except Exception:
                    pass
            with self._lock:
                if not self._cancel_requested:
                    self.status = "Error"
                    self.error_msg = str(exc)
                    self._stop_event.set()
        finally:
            if self.on_done_callback:
                self.on_done_callback(self)

    def _on_merge_progress(self, frac: float) -> None:
        with self._lock:
            self.merge_progress = frac

    def _current_min_chunk_locked(self) -> int:
        total_speed = sum(c.speed_bps for c in self.chunks.values() if c.active)
        return FAST_MIN_CHUNK if total_speed > FAST_SPEED_THRESHOLD else BASE_MIN_CHUNK

    def _find_max_free_chunk_locked(self) -> tuple[ChunkNode | None, int]:
        best: ChunkNode | None = None
        max_free = 0
        for ch in self.chunks.values():
            if ch.completed or ch.end_pos < 0:
                continue
            projected = int(ch.speed_bps * LOOKAHEAD_SEC) if ch.active else 0
            remaining = (ch.end_pos - projected) - ch.downloaded - ch.start_pos + 1
            if remaining > max_free:
                max_free = remaining
                best = ch
        return best, max_free

    def _steal_work_locked(self) -> tuple[ChunkNode | None, bool]:
        if not self.accepts_ranges or self.range_fallback_triggered or self.total_size <= 0:
            return None, False
        for ch in self.chunks.values():
            if not ch.completed and not ch.active:
                return ch, False
        limit_bps = self.limiter.rate_bps
        total_speed = sum(c.speed_bps for c in self.chunks.values() if c.active)
        if limit_bps > 0 and total_speed >= SPEED_GATE_RATIO * limit_bps:
            return None, False

        min_chunk = self._current_min_chunk_locked()
        victim, max_free = self._find_max_free_chunk_locked()
        if victim is None or max_free < (2 * min_chunk + 3):
            return None, False

        new_start = victim.end_pos - (max_free // 2)
        min_safe = victim.start_pos + victim.downloaded + max(min_chunk, RECV_BLOCK_SIZE)
        if new_start < min_safe:
            new_start = min_safe
        if new_start >= victim.end_pos:
            return None, False

        new_id = self._next_chunk_id
        self._next_chunk_id += 1
        new_path = self.part_file_path if self.direct_offset_mode else os.path.join(self.work_dir, f"part_{new_id}.chunk")
        new_chunk = ChunkNode(
            id=new_id,
            start_pos=new_start,
            end_pos=victim.end_pos,
            file_path=new_path,
            next_id=victim.next_id,
        )
        victim.end_pos = new_start - 1
        victim.next_id = new_id
        self.chunks[new_id] = new_chunk
        return new_chunk, True

    def _spawn_worker_for_chunk(self, chunk: ChunkNode, preopened=None) -> None:
        chunk.active = True
        chunk.has_received_data = False
        t = threading.Thread(target=self._worker_loop, args=(chunk, preopened), daemon=True)
        self._workers.append(t)
        t.start()

    def _worker_loop(self, chunk: ChunkNode, preopened=None) -> None:
        current: ChunkNode | None = chunk
        reuse = preopened
        pooled_conn: tuple[tuple[str, str], http.client.HTTPConnection] | None = None
        read_buf = bytearray(RECV_BLOCK_SIZE)
        read_view = memoryview(read_buf)

        try:
            while current is not None and not self._stop_event.is_set():
                ok, pooled_conn = self._download_single_chunk(
                    current, read_view, preopened=reuse, pooled_conn=pooled_conn
                )
                reuse = None
                need_persist = False
                with self._lock:
                    current.active = False
                    current.speed_bps = 0.0
                    if not ok or self._stop_event.is_set():
                        return
                    current.completed = True
                    next_work, _ = self._steal_work_locked()
                    need_persist = True
                    if next_work is not None:
                        next_work.active = True
                        next_work.has_received_data = False
                    current = next_work
                if need_persist:
                    self._persist_state(do_fsync=False)
        finally:
            if pooled_conn is not None:
                try:
                    pooled_conn[1].close()
                except Exception:
                    pass

    def _download_single_chunk(
        self,
        chunk: ChunkNode,
        read_view: memoryview,
        preopened=None,
        pooled_conn: tuple[tuple[str, str], http.client.HTTPConnection] | None = None,
    ) -> tuple[bool, tuple[tuple[str, str], http.client.HTTPConnection] | None]:
        retries = 5
        strip_auth_headers = False
        carry_conn = pooled_conn

        for attempt in range(retries):
            if self._stop_event.is_set():
                if carry_conn is not None:
                    try:
                        carry_conn[1].close()
                    except Exception:
                        pass
                return False, None

            conn: http.client.HTTPConnection | None = None
            conn_key: tuple[str, str] | None = None
            resp: http.client.HTTPResponse | None = None
            keep_alive_out: tuple[tuple[str, str], http.client.HTTPConnection] | None = None
            retry_wait: float | None = None
            req_bounded = False
            req_end_sent = -1

            try:
                if preopened is not None and attempt == 0:
                    conn, resp = preopened
                    req_start = 0
                else:
                    with self._lock:
                        cur_final_url = self.final_url
                        req_start = chunk.start_pos + chunk.downloaded
                        end_pos = chunk.end_pos
                    if self.total_size > 0 and end_pos >= 0 and req_start > end_pos:
                        return True, carry_conn

                    parsed = urlparse(cur_final_url)
                    path = parsed.path or "/"
                    if parsed.query:
                        path += "?" + parsed.query
                    conn_key = (parsed.scheme.lower(), parsed.netloc.lower())

                    headers = InputManager.build_request_headers(
                        self.extra_headers,
                        self.url,
                        cur_final_url,
                        connection="keep-alive",
                        strip_auth=strip_auth_headers,
                    )
                    if self.accepts_ranges and not self.range_fallback_triggered:
                        if self.total_size > 0 and end_pos >= req_start:
                            headers["Range"] = f"bytes={req_start}-{end_pos}"
                            req_bounded = True
                            req_end_sent = end_pos
                        else:
                            headers["Range"] = f"bytes={req_start}-"

                    # Try reusing hot Keep-Alive connection (0 ms TLS handshake!)
                    if carry_conn is not None and carry_conn[0] == conn_key:
                        conn = carry_conn[1]
                        carry_conn = None
                        try:
                            conn.request("GET", path, headers=headers)
                            resp = conn.getresponse()
                        except Exception:
                            try:
                                conn.close()
                            except Exception:
                                pass
                            conn = None
                            resp = None
                    elif carry_conn is not None:
                        try:
                            carry_conn[1].close()
                        except Exception:
                            pass
                        carry_conn = None

                    if conn is None or resp is None:
                        conn = InputManager.open_http_connection(parsed)
                        conn.request("GET", path, headers=headers)
                        resp = conn.getresponse()

                    if resp.status in (301, 302, 303, 307, 308):
                        loc = resp.getheader("Location")
                        if loc:
                            with self._lock:
                                self.final_url = urljoin(cur_final_url, loc)
                            retry_wait = 0.1
                            raise RuntimeError(f"إعادة توجيه مؤقتة للجزء {chunk.id}")

                    if resp.status in (401, 403, 410):
                        refreshed = self._refresh_final_url(cur_final_url)
                        if refreshed:
                            retry_wait = 0.25
                            raise RuntimeError(f"تم تجديد رابط CDN بعد HTTP {resp.status}")
                        if not strip_auth_headers:
                            strip_auth_headers = True
                            retry_wait = 0.4
                            raise RuntimeError(f"إعادة المحاولة بدون ترويسات الجلسة بعد HTTP {resp.status}")
                        raise RuntimeError(f"فشل تحميل الجزء {chunk.id} برمز HTTP {resp.status}")

                    if resp.status in (429, 500, 502, 503, 504):
                        ra = resp.getheader("Retry-After")
                        if ra and ra.strip().isdigit():
                            retry_wait = max(1.0, min(15.0, float(ra.strip())))
                        else:
                            retry_wait = min(10.0, 1.5 * (attempt + 1))
                        raise RuntimeError(f"ضغط مؤقت على الخادم في الجزء {chunk.id} (HTTP {resp.status})")

                    if resp.status not in (200, 206):
                        raise RuntimeError(f"فشل تحميل الجزء {chunk.id} برمز HTTP {resp.status}")
                    if resp.status == 200 and req_start > 0:
                        self._trigger_range_fallback()
                        return False, None

                mode = "r+b" if os.path.exists(chunk.file_path) else "wb"
                with open(chunk.file_path, mode, buffering=FILE_WRITE_BUFFER) as fp:
                    base_offset = chunk.start_pos if self.direct_offset_mode else chunk.skip_bytes
                    fp.seek(base_offset + chunk.downloaded)
                    win_bytes = 0
                    win_ts = time.monotonic()
                    first_bytes_checked = (chunk.downloaded > 0)
                    total_size = self.total_size

                    while not self._stop_event.is_set():
                        if self.range_fallback_triggered and chunk.id != 0:
                            return False, None

                        cur_end = chunk.end_pos
                        if total_size > 0 and cur_end >= 0:
                            remaining = (cur_end - (chunk.start_pos + chunk.downloaded)) + 1
                            if remaining <= 0:
                                fp.flush()
                                break
                            max_req = min(self.limiter.recommended_read_size(), remaining)
                        else:
                            max_req = self.limiter.recommended_read_size()

                        n = resp.readinto(read_view[:max_req])
                        if not n:
                            if total_size <= 0:
                                self.total_size = chunk.downloaded
                                chunk.end_pos = max(0, self.total_size - 1)
                                fp.flush()
                                return True, None
                            rem = (chunk.end_pos - (chunk.start_pos + chunk.downloaded)) + 1
                            if rem <= 0:
                                fp.flush()
                                break
                            raise IOError(f"انقطع الاتصال مبكراً في الجزء {chunk.id}")

                        if not first_bytes_checked:
                            first_bytes_checked = True
                            if chunk.id == 0 and chunk.start_pos == 0:
                                if self._chunk0_prefix is None:
                                    self._chunk0_prefix = bytes(read_view[: min(n, CMP_PREFIX_BYTES)])
                            elif chunk.start_pos > 0:
                                pref = self._chunk0_prefix
                                if pref and n >= len(pref) and read_view[: len(pref)].tobytes() == pref:
                                    self._trigger_range_fallback()
                                    return False, None

                        self.limiter.consume(n, self._stop_event)
                        if self._stop_event.is_set():
                            fp.flush()
                            return False, None

                        # Synchronized boundary reservation under self._lock guarantees zero overlapping
                        # writes in Direct-Offset Mode even during concurrent Work Stealing.
                        with self._lock:
                            cur_end = chunk.end_pos
                            write_len = n
                            if total_size > 0 and cur_end >= 0:
                                allowed = (cur_end - (chunk.start_pos + chunk.downloaded)) + 1
                                if allowed <= 0:
                                    fp.flush()
                                    break
                                if write_len > allowed:
                                    write_len = allowed
                            chunk.downloaded += write_len
                            chunk.has_received_data = True
                            chunk_done = (
                                total_size > 0
                                and cur_end >= 0
                                and (chunk.start_pos + chunk.downloaded) > cur_end
                            )

                        try:
                            fp.write(read_view[:write_len])
                        except OSError:
                            with self._lock:
                                chunk.downloaded -= write_len
                            raise

                        win_bytes += write_len
                        now = time.monotonic()
                        dt = now - win_ts
                        if dt >= 0.4:
                            inst = win_bytes / dt
                            chunk.speed_bps = inst if chunk.speed_bps == 0.0 else (0.65 * inst + 0.35 * chunk.speed_bps)
                            win_bytes = 0
                            win_ts = now

                        if chunk_done:
                            fp.flush()
                            break

                    else:
                        fp.flush()
                        return False, None

                # Chunk completed cleanly! Keep the hot TLS/TCP socket open if body was fully drained.
                if (
                    conn is not None
                    and conn_key is not None
                    and resp is not None
                    and req_bounded
                    and chunk.end_pos == req_end_sent
                    and not getattr(resp, "will_close", True)
                    and (resp.length == 0 or resp.isclosed())
                ):
                    try:
                        resp.close()
                    except Exception:
                        pass
                    resp = None
                    keep_alive_out = (conn_key, conn)
                    conn = None
                return True, keep_alive_out

            except (OSError, http.client.HTTPException, RuntimeError) as exc:
                if self._stop_event.is_set():
                    return False, None
                if attempt + 1 >= retries:
                    with self._lock:
                        self.error_msg = str(exc)
                        self.status = "Error"
                        self._stop_event.set()
                    return False, None
                wait_sec = retry_wait if retry_wait is not None else (0.8 * (attempt + 1))
                self._stop_event.wait(wait_sec)
            finally:
                if resp is not None:
                    try:
                        resp.close()
                    except Exception:
                        pass
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass
        return False, None

    def _trigger_range_fallback(self) -> None:
        with self._lock:
            if self.range_fallback_triggered:
                return
            self.range_fallback_triggered = True
            self.accepts_ranges = False
            for cid in list(self.chunks.keys()):
                if cid != 0:
                    ch = self.chunks.pop(cid)
                    if not self.direct_offset_mode:
                        try:
                            if os.path.exists(ch.file_path):
                                os.remove(ch.file_path)
                        except OSError:
                            pass
            if 0 in self.chunks:
                self.chunks[0].next_id = None
                if self.total_size > 0:
                    self.chunks[0].end_pos = self.total_size - 1
        self._persist_state(do_fsync=False)


# =============================================================================
# 8. QUEUE SCHEDULER
# =============================================================================
class QueueScheduler:
    def __init__(self, max_concurrent: int = 2) -> None:
        self._lock = threading.Lock()
        self.max_concurrent = max(1, max_concurrent)
        self.tasks: list[DownloadTask] = []
        self._next_id = 1

    def set_max_concurrent(self, n: int) -> None:
        with self._lock:
            self.max_concurrent = max(1, int(n))
        self.tick()

    def add_task(
        self,
        url: str,
        save_dir: str,
        max_conns: int,
        speed_limit_kbps: float,
        extra_headers: dict[str, str] | None = None,
        suggested_filename: str | None = None,
        start_immediately: bool = True,
    ) -> DownloadTask:
        with self._lock:
            task = DownloadTask(
                task_id=self._next_id,
                url=url,
                save_dir=save_dir,
                max_connections=max_conns,
                speed_limit_kbps=speed_limit_kbps,
                extra_headers=extra_headers,
                suggested_filename=suggested_filename,
                on_done_callback=lambda _t: self.tick(),
            )
            self._next_id += 1
            self.tasks.append(task)
        if start_immediately:
            self.tick()
        return task

    def tick(self) -> None:
        to_start: list[DownloadTask] = []
        with self._lock:
            running = sum(1 for t in self.tasks if t.status in ("Probing", "Downloading", "Merging"))
            for t in self.tasks:
                if running >= self.max_concurrent:
                    break
                if t.status == "Queued":
                    to_start.append(t)
                    running += 1
        for t in to_start:
            t.start()

    def remove_task(self, task_id: int) -> None:
        with self._lock:
            target = next((t for t in self.tasks if t.task_id == task_id), None)
            if target:
                if target.status not in ("Completed", "Error", "Canceled"):
                    target.cancel()
                self.tasks.remove(target)
        self.tick()


# =============================================================================
# 9. LOCAL BROWSER INTEGRATION BRIDGE (127.0.0.1:47891)
# =============================================================================
class LocalBridgeServer:
    """Loopback-only HTTP bridge receiving intercepted downloads from the Browser Extension."""

    def __init__(self, on_receive_download: Callable[[dict], None], port: int = BRIDGE_PORT) -> None:
        self.on_receive_download = on_receive_download
        self.port = port
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.running = False

    def start(self) -> bool:
        callback = self.on_receive_download

        class BridgeHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                pass

            def _send_json(self, code: int, payload: dict) -> None:
                raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.end_headers()
                self.wfile.write(raw)

            def do_OPTIONS(self):
                self._send_json(200, {"ok": True})

            def do_GET(self):
                if self.path == "/ping":
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "app": APP_NAME,
                            "version": APP_VERSION,
                            "author": APP_AUTHOR,
                        },
                    )
                    return
                self._send_json(404, {"ok": False, "error": "not_found"})

            def do_POST(self):
                if self.path != "/add":
                    self._send_json(404, {"ok": False, "error": "not_found"})
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if length <= 0 or length > 2 * 1024 * 1024:
                        self._send_json(400, {"ok": False, "error": "invalid_payload_size"})
                        return
                    body = self.rfile.read(length)
                    data = json.loads(body.decode("utf-8"))
                    url = str(data.get("url", "")).strip()
                    if not url.startswith(("http://", "https://")):
                        self._send_json(400, {"ok": False, "error": "invalid_url"})
                        return
                    callback(data)
                    self._send_json(200, {"ok": True, "queued": True})
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})

        try:
            self._server = ThreadingHTTPServer((BRIDGE_HOST, self.port), BridgeHandler)
            self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
            self._thread.start()
            self.running = True
            return True
        except OSError:
            self.running = False
            return False

    def stop(self) -> None:
        if self._server:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception:
                pass
            self.running = False


def try_forward_to_running_instance(payload: dict) -> bool:
    """If Yassin Downloader is already open, forward CLI URL directly to its local bridge."""
    try:
        raw = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"http://{BRIDGE_HOST}:{BRIDGE_PORT}/add",
            data=raw,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=1.2) as r:
            return r.status == 200
    except Exception:
        return False


# =============================================================================
# 10. MODERN FRAMELESS GUI — YASSIN DOWNLOADER
# =============================================================================
BG_ROOT = "#0B1120"
BG_PANEL = "#131C31"
BG_CARD = "#1A2540"
BG_INPUT = "#0F172A"
BORDER = "#273554"
TEXT_MAIN = "#F1F5F9"
TEXT_MUTED = "#94A3B8"
ACCENT = "#38BDF8"
ACCENT_HOVER = "#0EA5E9"
GREEN = "#22C55E"
AMBER = "#F59E0B"
RED = "#EF4444"
PURPLE = "#A855F7"


def format_bytes(n: float, lang: str = "ar") -> str:
    if n < 0:
        return tr(lang, "unknown_size")
    units = ["B", "KB", "MB", "GB", "TB"]
    v = float(n)
    for u in units:
        if v < 1024.0 or u == units[-1]:
            return f"{v:.2f} {u}" if u != "B" else f"{int(v)} B"
        v /= 1024.0
    return f"{v:.2f} TB"


def format_eta(remaining_bytes: float, speed_bps: float) -> str:
    if remaining_bytes <= 0 or speed_bps <= 1.0:
        return "--:--"
    secs = int(remaining_bytes / speed_bps)
    if secs > 86400:
        return ">24h"
    m, s = divmod(secs, 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


class TaskCard(tk.Frame):
    def __init__(
        self,
        parent,
        task: DownloadTask,
        on_remove: Callable[[int], None],
        on_refresh_url: Callable[[DownloadTask], None],
        get_lang: Callable[[], str],
    ) -> None:
        super().__init__(parent, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=14, pady=10)
        self.task = task
        self.on_remove = on_remove
        self.on_refresh_url = on_refresh_url
        self.get_lang = get_lang
        lang = self.get_lang()

        top = tk.Frame(self, bg=BG_CARD)
        top.pack(fill="x")

        self.lbl_name = tk.Label(
            top, text=task.filename, bg=BG_CARD, fg=TEXT_MAIN,
            font=("Segoe UI", 10, "bold"), anchor="w"
        )
        self.lbl_name.pack(side="left", fill="x", expand=True)

        self.lbl_status = tk.Label(
            top, text=task.status, bg="#1E3A5F", fg=ACCENT,
            font=("Segoe UI", 8, "bold"), padx=8, pady=2
        )
        self.lbl_status.pack(side="right")

        short_url = task.url if len(task.url) <= 88 else task.url[:85] + "..."
        self.lbl_url_text = tk.Label(
            self, text=short_url, bg=BG_CARD, fg=TEXT_MUTED,
            font=("Segoe UI", 8), anchor="w"
        )
        self.lbl_url_text.pack(fill="x", pady=(2, 6))

        self.seg_canvas = tk.Canvas(self, height=14, bg=BG_INPUT, highlightthickness=1, highlightbackground=BORDER)
        self.seg_canvas.pack(fill="x", pady=(0, 6))

        bot = tk.Frame(self, bg=BG_CARD)
        bot.pack(fill="x")

        self.lbl_stats = tk.Label(
            bot, text=tr(lang, "card_stats_init"),
            bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8), anchor="w"
        )
        self.lbl_stats.pack(side="left", fill="x", expand=True)

        lim_box = tk.Frame(bot, bg=BG_CARD)
        lim_box.pack(side="left", padx=(8, 10))
        self.lbl_limit = tk.Label(
            lim_box, text=tr(lang, "card_speed_limit"), bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8)
        )
        self.lbl_limit.pack(side="left")

        self.limit_var = tk.StringVar(value=str(int(task.limiter.rate_kbps)))
        self.ent_limit = tk.Entry(
            lim_box, textvariable=self.limit_var, width=7,
            bg=BG_INPUT, fg=TEXT_MAIN, insertbackground=ACCENT,
            relief="flat", highlightbackground=BORDER, highlightthickness=1,
            font=("Segoe UI", 8), justify="center"
        )
        self.ent_limit.pack(side="left", padx=4)
        self.ent_limit.bind("<Return>", lambda _e: self._apply_speed_limit())

        self.btn_apply = tk.Button(
            lim_box, text=tr(lang, "btn_apply"), command=self._apply_speed_limit,
            bg="#1E3A5F", fg=ACCENT, activebackground=ACCENT, activeforeground="#0B1120",
            relief="flat", font=("Segoe UI", 8, "bold"), padx=6, pady=1, cursor="hand2"
        )
        self.btn_apply.pack(side="left")

        btns = tk.Frame(bot, bg=BG_CARD)
        btns.pack(side="right")

        self.btn_refresh_url = tk.Button(
            btns, text=tr(lang, "btn_refresh_url"), command=lambda: self.on_refresh_url(self.task),
            bg=BG_INPUT, fg=ACCENT, relief="flat", font=("Segoe UI", 8, "bold"),
            padx=8, pady=2, cursor="hand2"
        )
        self.btn_refresh_url.pack(side="left", padx=3)

        self.btn_toggle = tk.Button(
            btns, text=tr(lang, "btn_pause"), command=self._toggle_pause,
            bg=BG_INPUT, fg=AMBER, relief="flat", font=("Segoe UI", 8, "bold"),
            padx=8, pady=2, cursor="hand2"
        )
        self.btn_toggle.pack(side="left", padx=3)

        self.btn_remove = tk.Button(
            btns, text=tr(lang, "btn_remove"), command=lambda: self.on_remove(self.task.task_id),
            bg=BG_INPUT, fg=RED, relief="flat", font=("Segoe UI", 8, "bold"),
            padx=8, pady=2, cursor="hand2"
        )
        self.btn_remove.pack(side="left", padx=3)

    def apply_language(self) -> None:
        lang = self.get_lang()
        self.lbl_limit.config(text=tr(lang, "card_speed_limit"))
        self.btn_apply.config(text=tr(lang, "btn_apply"))
        self.btn_refresh_url.config(text=tr(lang, "btn_refresh_url"))
        self.btn_remove.config(text=tr(lang, "btn_remove"))
        self.refresh(self.task.snapshot())

    def sync_url_label(self) -> None:
        short_url = self.task.url if len(self.task.url) <= 88 else self.task.url[:85] + "..."
        self.lbl_url_text.config(text=short_url)

    def _apply_speed_limit(self) -> None:
        raw = self.limit_var.get().strip()
        try:
            val = max(0.0, float(raw)) if raw else 0.0
            self.task.set_speed_limit_kbps(val)
            self.limit_var.set(str(int(val)) if val == int(val) else f"{val:.1f}")
        except ValueError:
            self.limit_var.set(str(int(self.task.limiter.rate_kbps)))

    def _toggle_pause(self) -> None:
        st = self.task.status
        if st in ("Downloading", "Probing"):
            self.task.pause()
        elif st in ("Paused", "Error", "Queued"):
            self.task.start()

    def refresh(self, snap: dict) -> None:
        lang = self.get_lang()
        self.lbl_name.config(text=snap["filename"])
        st = snap["status"]
        status_map = {
            "Queued": (tr(lang, "st_queued"), "#334155", TEXT_MAIN),
            "Probing": (tr(lang, "st_probing"), "#1E3A5F", ACCENT),
            "Downloading": (tr(lang, "st_downloading"), "#064E3B", GREEN),
            "Merging": (tr(lang, "st_merging", pct=int(snap["merge_progress"] * 100)), "#3B0764", PURPLE),
            "Paused": (tr(lang, "st_paused"), "#451A03", AMBER),
            "Completed": (tr(lang, "st_completed"), "#14532D", GREEN),
            "Error": (tr(lang, "st_error"), "#450A0A", RED),
            "Canceled": (tr(lang, "st_canceled"), "#334155", TEXT_MUTED),
        }
        txt, bg_c, fg_c = status_map.get(st, (st, "#1E3A5F", ACCENT))
        self.lbl_status.config(text=txt, bg=bg_c, fg=fg_c)

        if st in ("Downloading", "Probing"):
            self.btn_toggle.config(text=tr(lang, "btn_pause"), fg=AMBER, state="normal")
        elif st in ("Paused", "Error", "Queued"):
            self.btn_toggle.config(text=tr(lang, "btn_resume"), fg=GREEN, state="normal")
        else:
            self.btn_toggle.config(text=tr(lang, "btn_done"), fg=TEXT_MUTED, state="disabled")

        dl = snap["downloaded"]
        tot = snap["total_size"]
        spd = snap["speed_bps"]
        pct = (dl / tot * 100.0) if tot > 0 else (100.0 if st == "Completed" else 0.0)
        eta = format_eta(tot - dl, spd) if (tot > 0 and st == "Downloading") else "--:--"
        lim_str = (
            tr(lang, "limit_set", kbps=int(snap["limit_kbps"]))
            if snap["limit_kbps"] > 0
            else tr(lang, "limit_unlimited")
        )

        if st == "Error" and snap["error"]:
            self.lbl_stats.config(text=tr(lang, "card_error_prefix", err=snap["error"]), fg=RED)
        else:
            self.lbl_stats.config(
                text=tr(
                    lang,
                    "card_stats",
                    dl=format_bytes(dl, lang),
                    tot=format_bytes(tot, lang),
                    pct=pct,
                    spd=format_bytes(spd, lang),
                    lim=lim_str,
                    act=snap["active_conns"],
                    max_c=snap["max_conns"],
                    eta=eta,
                ),
                fg=TEXT_MUTED,
            )
        self._draw_segments(snap)

    def _draw_segments(self, snap: dict) -> None:
        c = self.seg_canvas
        c.delete("all")
        w = max(1, c.winfo_width())
        h = max(1, c.winfo_height())

        if snap["status"] == "Completed":
            c.create_rectangle(0, 0, w, h, fill=GREEN, outline="")
            return
        if snap["status"] == "Merging":
            mw = int(w * snap["merge_progress"])
            c.create_rectangle(0, 0, mw, h, fill=PURPLE, outline="")
            return

        segs = snap["segments"]
        if not segs:
            return
        for s_frac, cur_frac, e_frac, is_done in segs:
            x0 = int(s_frac * w)
            xc = int(min(cur_frac, e_frac) * w)
            x1 = int(e_frac * w)
            if xc > x0:
                c.create_rectangle(x0, 1, xc, h - 1, fill=GREEN if is_done else ACCENT, outline="")
            if x1 < w:
                c.create_line(x1, 0, x1, h, fill=BG_ROOT, width=1)


class FramelessDownloaderApp(tk.Tk):
    def __init__(self, initial_payload: dict | None = None, initial_lang: str | None = None) -> None:
        super().__init__()
        self.title(f"{APP_NAME} — {APP_AUTHOR}")
        self.geometry("1120x680")
        self.minsize(980, 560)
        self.configure(bg=BG_ROOT)

        self.overrideredirect(True)
        self._drag_x = 0
        self._drag_y = 0
        self._is_maximized = False
        self._normal_geom = "1120x680+100+60"
        self.geometry(self._normal_geom)

        # Load persisted UI language ("ar" or "en")
        self.user_settings = load_user_settings()
        saved_lang = str(self.user_settings.get("lang", "ar")).lower()
        if initial_lang in ("ar", "en"):
            self.lang = initial_lang
        elif saved_lang in ("ar", "en"):
            self.lang = saved_lang
        else:
            self.lang = "ar"

        self.scheduler = QueueScheduler(max_concurrent=2)
        self.save_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        self.cards: dict[int, TaskCard] = {}

        # Clipboard auto-catch state
        self.clipboard_watch_enabled = True
        self._last_clipboard_text = ""

        # Ensure bundled browser_extension is synced to a permanent path
        self.extension_dir = ensure_extension_extracted()

        # Start loopback Browser Extension Bridge (127.0.0.1:47891)
        self.bridge = LocalBridgeServer(on_receive_download=self._on_external_download)
        self.bridge_ok = self.bridge.start()

        threading.Thread(target=get_shared_ssl_context, daemon=True).start()

        self._build_ui()
        self._apply_language()
        self.after(60, self._apply_windows_frameless_polish)
        self.after(300, self._ui_refresh_loop)
        self.after(900, self._clipboard_watch_loop)

        if initial_payload and initial_payload.get("url"):
            self.after(200, lambda: self._enqueue_external_payload(initial_payload))

    def _get_lang(self) -> str:
        return self.lang

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "ar" else "ar"
        self.user_settings["lang"] = self.lang
        save_user_settings(self.user_settings)
        self._apply_language()

    def _apply_language(self) -> None:
        lang = self.lang
        self.lbl_oss_badge.config(text=tr(lang, "badge_oss"))
        bridge_txt = (
            tr(lang, "bridge_connected", port=BRIDGE_PORT)
            if self.bridge_ok
            else tr(lang, "bridge_unavailable")
        )
        self.lbl_bridge_badge.config(text=bridge_txt)
        self.btn_lang.config(text=tr(lang, "lang_toggle_btn"))
        self.btn_ext.config(text=tr(lang, "btn_extension"))
        self.btn_about.config(text=tr(lang, "btn_about"))
        self.lbl_url.config(text=tr(lang, "lbl_file_url"))
        self.btn_add.config(text=tr(lang, "btn_add_download"))
        self.lbl_dir.config(text=tr(lang, "lbl_save_dir"))
        self.btn_browse.config(text=tr(lang, "btn_browse"))
        self.lbl_conns.config(text=tr(lang, "lbl_connections"))
        self.lbl_init_limit.config(text=tr(lang, "lbl_speed_limit"))
        self.lbl_queue.config(text=tr(lang, "lbl_queue"))
        self._refresh_clipboard_btn()
        self.lbl_empty.config(
            text=tr(
                lang,
                "empty_banner",
                app=APP_NAME,
                ver=APP_VERSION,
                author=APP_AUTHOR,
                port=BRIDGE_PORT,
            )
        )
        self.lbl_copyright.config(text=tr(lang, "footer_copyright", author=APP_AUTHOR))
        for card in list(self.cards.values()):
            card.apply_language()
        self._update_footer_summary()

    def _refresh_clipboard_btn(self) -> None:
        if self.clipboard_watch_enabled:
            self.btn_clip.config(text=tr(self.lang, "clip_on"), bg="#064E3B", fg=GREEN)
        else:
            self.btn_clip.config(text=tr(self.lang, "clip_off"), bg=BG_CARD, fg=TEXT_MUTED)

    def _on_external_download(self, payload: dict) -> None:
        """Called from LocalBridgeServer thread — marshal safely onto Tk main thread."""
        self.after(0, lambda: self._enqueue_external_payload(payload))

    def _enqueue_external_payload(self, payload: dict) -> None:
        url = str(payload.get("url", "")).strip()
        if not url.startswith(("http://", "https://")):
            return
        headers: dict[str, str] = {}
        if payload.get("cookie"):
            headers["Cookie"] = str(payload["cookie"])
        if payload.get("referer"):
            headers["Referer"] = str(payload["referer"])
        if payload.get("user_agent"):
            headers["User-Agent"] = str(payload["user_agent"])

        suggested = payload.get("filename") or None
        try:
            max_conns = max(1, min(16, int(self.conns_var.get())))
        except ValueError:
            max_conns = 8
        try:
            limit_kbps = max(0.0, float(self.init_limit_var.get() or 0.0))
        except ValueError:
            limit_kbps = 0.0

        save_dir = self.dir_var.get().strip() or self.save_dir
        task = self.scheduler.add_task(
            url=url,
            save_dir=save_dir,
            max_conns=max_conns,
            speed_limit_kbps=limit_kbps,
            extra_headers=headers,
            suggested_filename=suggested,
            start_immediately=True,
        )
        self._mount_task_card(task)
        # Bring window to front cleanly when browser intercepts a download
        try:
            if self.state() == "iconic":
                self.deiconify()
            self.lift()
            self.attributes("-topmost", True)
            self.after(250, lambda: self.attributes("-topmost", False))
        except Exception:
            pass

    def _mount_task_card(self, task: DownloadTask) -> None:
        self.lbl_empty.pack_forget()
        card = TaskCard(
            self.cards_frame,
            task,
            on_remove=self._remove_task,
            on_refresh_url=self._open_refresh_url_dialog,
            get_lang=self._get_lang,
        )
        card.pack(fill="x", pady=5)
        self.cards[task.task_id] = card

    def _open_refresh_url_dialog(self, task: DownloadTask) -> None:
        lang = self.lang
        dlg = tk.Toplevel(self)
        dlg.title(tr(lang, "refresh_dlg_title", app=APP_NAME))
        dlg.configure(bg=BG_ROOT)
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()

        wrap = tk.Frame(dlg, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1, padx=20, pady=16)
        wrap.pack(fill="both", expand=True, padx=10, pady=10)

        tk.Label(
            wrap, text=tr(lang, "refresh_dlg_header"),
            bg=BG_PANEL, fg=ACCENT, font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

        tk.Label(
            wrap, text=tr(lang, "refresh_dlg_desc", name=task.filename),
            bg=BG_PANEL, fg=TEXT_MUTED, font=("Segoe UI", 9),
            wraplength=520, justify="right" if lang == "ar" else "left"
        ).pack(anchor="w", pady=(6, 10))

        initial_val = task.url
        try:
            clip = self.clipboard_get().strip()
            if clip.startswith(("http://", "https://")) and clip != task.url:
                initial_val = clip
        except Exception:
            pass

        url_var = tk.StringVar(value=initial_val)
        ent = tk.Entry(
            wrap, textvariable=url_var, width=68, bg=BG_INPUT, fg=TEXT_MAIN,
            insertbackground=ACCENT, relief="flat", highlightbackground=BORDER,
            highlightthickness=1, font=("Consolas", 9)
        )
        ent.pack(fill="x", ipady=6, pady=(0, 12))
        ent.focus_set()
        ent.selection_range(0, tk.END)

        def apply_new_url() -> None:
            new_u = url_var.get().strip()
            if not new_u.startswith(("http://", "https://")):
                messagebox.showwarning(
                    tr(lang, "invalid_url_title"),
                    tr(lang, "invalid_url_msg"),
                    parent=dlg,
                )
                return
            dlg.destroy()
            task.update_url(new_u, auto_resume=True)
            card = self.cards.get(task.task_id)
            if card:
                card.sync_url_label()

        ent.bind("<Return>", lambda _e: apply_new_url())

        row = tk.Frame(wrap, bg=BG_PANEL)
        row.pack(fill="x")
        tk.Button(
            row, text=tr(lang, "refresh_dlg_cancel"), command=dlg.destroy,
            bg=BG_CARD, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 9),
            padx=14, pady=5, cursor="hand2"
        ).pack(side="left")
        tk.Button(
            row, text=tr(lang, "refresh_dlg_apply"), command=apply_new_url,
            bg=GREEN, fg="#0B1120", relief="flat", font=("Segoe UI", 9, "bold"),
            padx=14, pady=5, cursor="hand2"
        ).pack(side="right")

    def _clipboard_watch_loop(self) -> None:
        if self.clipboard_watch_enabled:
            try:
                clip = self.clipboard_get().strip()
                if clip and clip != self._last_clipboard_text:
                    self._last_clipboard_text = clip
                    if InputManager.looks_like_download_url(clip):
                        self.url_var.set(clip)
                        if messagebox.askyesno(
                            tr(self.lang, "clip_dialog_title", app=APP_NAME),
                            tr(self.lang, "clip_dialog_msg", url=clip[:110]),
                        ):
                            self._add_download()
            except Exception:
                pass
        self.after(900, self._clipboard_watch_loop)

    def _toggle_clipboard_watch(self) -> None:
        self.clipboard_watch_enabled = not self.clipboard_watch_enabled
        self._refresh_clipboard_btn()

    def _apply_windows_frameless_polish(self) -> None:
        if sys.platform != "win32":
            return
        try:
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            pref = ctypes.c_int(2)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref))
            self.withdraw()
            self.after(10, self.deiconify)
        except Exception:
            pass

    def _build_ui(self) -> None:
        outer = tk.Frame(self, bg=BG_ROOT, highlightbackground=BORDER, highlightthickness=1)
        outer.pack(fill="both", expand=True)

        # === 1. Custom Frameless Title Bar ===
        titlebar = tk.Frame(outer, bg=BG_PANEL, height=46)
        titlebar.pack(fill="x")
        titlebar.pack_propagate(False)
        titlebar.bind("<ButtonPress-1>", self._start_drag)
        titlebar.bind("<B1-Motion>", self._on_drag)
        titlebar.bind("<Double-Button-1>", lambda _e: self._toggle_maximize())

        lbl_brand = tk.Label(
            titlebar,
            text=f"  ⚡ {APP_NAME}  •  {APP_AUTHOR}",
            bg=BG_PANEL, fg=TEXT_MAIN, font=("Segoe UI", 10, "bold")
        )
        lbl_brand.pack(side="left", padx=8)
        lbl_brand.bind("<ButtonPress-1>", self._start_drag)
        lbl_brand.bind("<B1-Motion>", self._on_drag)

        self.lbl_oss_badge = tk.Label(
            titlebar,
            text=tr(self.lang, "badge_oss"),
            bg="#064E3B", fg=GREEN, font=("Segoe UI", 8, "bold"), padx=8, pady=2
        )
        self.lbl_oss_badge.pack(side="left", padx=4)

        bridge_txt = (
            tr(self.lang, "bridge_connected", port=BRIDGE_PORT)
            if self.bridge_ok
            else tr(self.lang, "bridge_unavailable")
        )
        self.lbl_bridge_badge = tk.Label(
            titlebar,
            text=bridge_txt,
            bg="#1E3A5F" if self.bridge_ok else "#450A0A",
            fg=ACCENT if self.bridge_ok else RED,
            font=("Segoe UI", 8, "bold"), padx=8, pady=2
        )
        self.lbl_bridge_badge.pack(side="left", padx=4)

        for txt, cmd, hover_bg in [
            ("✕", self._on_close, RED),
            ("▢", self._toggle_maximize, BORDER),
            ("—", self._minimize_window, BORDER),
        ]:
            tk.Button(
                titlebar, text=txt, command=cmd, bg=BG_PANEL, fg=TEXT_MAIN,
                activebackground=hover_bg, activeforeground=TEXT_MAIN,
                relief="flat", width=4, font=("Segoe UI", 10), cursor="hand2"
            ).pack(side="right", fill="y")

        self.btn_about = tk.Button(
            titlebar, text=tr(self.lang, "btn_about"), command=self._show_about, bg=BG_PANEL, fg=ACCENT,
            activebackground=BORDER, activeforeground=TEXT_MAIN,
            relief="flat", padx=10, font=("Segoe UI", 8, "bold"), cursor="hand2"
        )
        self.btn_about.pack(side="right", fill="y")

        self.btn_lang = tk.Button(
            titlebar, text=tr(self.lang, "lang_toggle_btn"), command=self._toggle_language,
            bg="#1E3A5F", fg=ACCENT, activebackground=ACCENT, activeforeground="#0B1120",
            relief="flat", padx=10, pady=2, font=("Segoe UI", 8, "bold"), cursor="hand2"
        )
        self.btn_lang.pack(side="right", padx=(0, 6), pady=8)

        self.btn_ext = tk.Button(
            titlebar, text=tr(self.lang, "btn_extension"), command=self._open_extension_dialog,
            bg="#3B0764", fg="#E9D5FF", activebackground=PURPLE, activeforeground="#FFFFFF",
            relief="flat", padx=10, pady=2, font=("Segoe UI", 8, "bold"), cursor="hand2"
        )
        self.btn_ext.pack(side="right", padx=(0, 6), pady=8)

        # === 2. Input Manager Bar ===
        inp_panel = tk.Frame(outer, bg=BG_PANEL, padx=16, pady=12)
        inp_panel.pack(fill="x", padx=14, pady=(12, 8))

        row1 = tk.Frame(inp_panel, bg=BG_PANEL)
        row1.pack(fill="x")

        self.lbl_url = tk.Label(
            row1, text=tr(self.lang, "lbl_file_url"), bg=BG_PANEL, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")
        )
        self.lbl_url.pack(side="left")
        self.url_var = tk.StringVar()
        ent_url = tk.Entry(
            row1, textvariable=self.url_var, bg=BG_INPUT, fg=TEXT_MAIN,
            insertbackground=ACCENT, relief="flat", font=("Segoe UI", 10),
            highlightbackground=BORDER, highlightthickness=1
        )
        ent_url.pack(side="left", fill="x", expand=True, padx=10, ipady=5)
        ent_url.bind("<Return>", lambda _e: self._add_download())

        self.btn_add = tk.Button(
            row1, text=tr(self.lang, "btn_add_download"), command=self._add_download,
            bg=ACCENT, fg="#0B1120", activebackground=ACCENT_HOVER, activeforeground="#0B1120",
            relief="flat", font=("Segoe UI", 9, "bold"), padx=14, pady=5, cursor="hand2"
        )
        self.btn_add.pack(side="right")

        row2 = tk.Frame(inp_panel, bg=BG_PANEL)
        row2.pack(fill="x", pady=(10, 0))

        self.dir_var = tk.StringVar(value=self.save_dir)
        self.lbl_dir = tk.Label(
            row2, text=tr(self.lang, "lbl_save_dir"), bg=BG_PANEL, fg=TEXT_MUTED, font=("Segoe UI", 8)
        )
        self.lbl_dir.pack(side="left")
        tk.Entry(
            row2, textvariable=self.dir_var, width=26, bg=BG_INPUT, fg=TEXT_MUTED,
            relief="flat", highlightbackground=BORDER, highlightthickness=1, font=("Segoe UI", 8)
        ).pack(side="left", padx=(6, 4), ipady=2)
        self.btn_browse = tk.Button(
            row2, text=tr(self.lang, "btn_browse"), command=self._choose_dir, bg=BG_CARD, fg=TEXT_MAIN,
            relief="flat", font=("Segoe UI", 8), padx=8, pady=2, cursor="hand2"
        )
        self.btn_browse.pack(side="left", padx=(0, 10))

        self.lbl_conns = tk.Label(
            row2, text=tr(self.lang, "lbl_connections"), bg=BG_PANEL, fg=TEXT_MUTED, font=("Segoe UI", 8)
        )
        self.lbl_conns.pack(side="left")
        self.conns_var = tk.StringVar(value="10")
        tk.Spinbox(
            row2, from_=1, to=16, textvariable=self.conns_var, width=3,
            bg=BG_INPUT, fg=TEXT_MAIN, buttonbackground=BG_CARD, relief="flat",
            highlightbackground=BORDER, highlightthickness=1, font=("Segoe UI", 8)
        ).pack(side="left", padx=(4, 10))

        self.lbl_init_limit = tk.Label(
            row2, text=tr(self.lang, "lbl_speed_limit"), bg=BG_PANEL, fg=TEXT_MUTED, font=("Segoe UI", 8)
        )
        self.lbl_init_limit.pack(side="left")
        self.init_limit_var = tk.StringVar(value="0")
        tk.Entry(
            row2, textvariable=self.init_limit_var, width=6, bg=BG_INPUT, fg=ACCENT,
            insertbackground=ACCENT, relief="flat", highlightbackground=BORDER,
            highlightthickness=1, font=("Segoe UI", 8, "bold"), justify="center"
        ).pack(side="left", padx=(4, 10), ipady=2)

        self.lbl_queue = tk.Label(
            row2, text=tr(self.lang, "lbl_queue"), bg=BG_PANEL, fg=TEXT_MUTED, font=("Segoe UI", 8)
        )
        self.lbl_queue.pack(side="left")
        self.queue_conc_var = tk.StringVar(value="2")
        tk.Spinbox(
            row2, from_=1, to=6, textvariable=self.queue_conc_var, width=3,
            command=self._update_queue_conc, bg=BG_INPUT, fg=TEXT_MAIN,
            buttonbackground=BG_CARD, relief="flat", highlightbackground=BORDER,
            highlightthickness=1, font=("Segoe UI", 8)
        ).pack(side="left", padx=(4, 10))

        self.btn_clip = tk.Button(
            row2, text=tr(self.lang, "clip_on"), command=self._toggle_clipboard_watch,
            bg="#064E3B", fg=GREEN, relief="flat", font=("Segoe UI", 8, "bold"),
            padx=8, pady=2, cursor="hand2"
        )
        self.btn_clip.pack(side="right")

        # === 3. Scrollable Tasks List ===
        list_container = tk.Frame(outer, bg=BG_ROOT)
        list_container.pack(fill="both", expand=True, padx=14, pady=4)

        self.canvas = tk.Canvas(list_container, bg=BG_ROOT, highlightthickness=0)
        scrollbar = tk.Scrollbar(list_container, orient="vertical", command=self.canvas.yview)
        self.cards_frame = tk.Frame(self.canvas, bg=BG_ROOT)
        self.cards_frame.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self._canvas_win = self.canvas.create_window((0, 0), window=self.cards_frame, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self._canvas_win, width=e.width))
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.lbl_empty = tk.Label(
            self.cards_frame,
            text=tr(
                self.lang,
                "empty_banner",
                app=APP_NAME,
                ver=APP_VERSION,
                author=APP_AUTHOR,
                port=BRIDGE_PORT,
            ),
            bg=BG_ROOT, fg=TEXT_MUTED, font=("Segoe UI", 10), pady=70
        )
        self.lbl_empty.pack(fill="x")

        # === 4. Status Footer ===
        footer = tk.Frame(outer, bg=BG_PANEL, height=32, padx=14)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)

        self.lbl_footer = tk.Label(
            footer, text=tr(self.lang, "footer_ready"),
            bg=BG_PANEL, fg=TEXT_MUTED, font=("Segoe UI", 8), anchor="w"
        )
        self.lbl_footer.pack(side="left", fill="y")

        self.lbl_copyright = tk.Label(
            footer,
            text=tr(self.lang, "footer_copyright", author=APP_AUTHOR),
            bg=BG_PANEL, fg=ACCENT, font=("Segoe UI", 8, "bold"), anchor="e"
        )
        self.lbl_copyright.pack(side="right", fill="y")

    def _open_extension_dialog(self) -> None:
        lang = self.lang
        ext_path = ensure_extension_extracted()
        self.extension_dir = ext_path

        dlg = tk.Toplevel(self)
        dlg.title(tr(lang, "ext_dialog_title", app=APP_NAME))
        dlg.configure(bg=BG_ROOT)
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()

        wrap = tk.Frame(dlg, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1, padx=20, pady=16)
        wrap.pack(fill="both", expand=True, padx=10, pady=10)

        tk.Label(
            wrap, text=tr(lang, "ext_dialog_header"),
            bg=BG_PANEL, fg=ACCENT, font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")

        tk.Label(
            wrap, text=tr(lang, "ext_dialog_sub"),
            bg=BG_PANEL, fg=TEXT_MUTED, font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(6, 6))

        path_row = tk.Frame(wrap, bg=BG_PANEL)
        path_row.pack(fill="x", pady=(0, 10))

        path_var = tk.StringVar(value=ext_path)
        ent = tk.Entry(
            path_row, textvariable=path_var, width=52, bg=BG_INPUT, fg=TEXT_MAIN,
            relief="flat", highlightbackground=BORDER, highlightthickness=1,
            font=("Consolas", 8), state="readonly", readonlybackground=BG_INPUT
        )
        ent.pack(side="left", fill="x", expand=True, ipady=4)

        btn_copy_ref: list[tk.Button] = []

        def copy_ext_path() -> None:
            self.clipboard_clear()
            self.clipboard_append(ext_path)
            self.update_idletasks()
            if btn_copy_ref:
                btn_copy_ref[0].config(text=tr(lang, "ext_btn_copied"), bg="#064E3B", fg=GREEN)

        btn_copy = tk.Button(
            path_row, text=tr(lang, "ext_btn_copy"), command=copy_ext_path,
            bg="#1E3A5F", fg=ACCENT, relief="flat", font=("Segoe UI", 8, "bold"),
            padx=8, pady=3, cursor="hand2"
        )
        btn_copy.pack(side="left", padx=(6, 4))
        btn_copy_ref.append(btn_copy)

        tk.Button(
            path_row, text=tr(lang, "ext_btn_open_folder"),
            command=lambda: os.startfile(ext_path) if sys.platform == "win32" and os.path.isdir(ext_path) else None,
            bg=BG_CARD, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 8, "bold"),
            padx=8, pady=3, cursor="hand2"
        ).pack(side="left")

        tk.Label(
            wrap, text=tr(lang, "ext_browsers_hdr"),
            bg=BG_PANEL, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", pady=(4, 6))

        browsers = detect_installed_browsers()
        b_frame = tk.Frame(wrap, bg=BG_PANEL)
        b_frame.pack(fill="x", pady=(0, 10))
        if browsers:
            for b in browsers:
                def _launch(exe=b["exe"], url=b["url"]) -> None:
                    copy_ext_path()
                    try:
                        subprocess.Popen([exe, url])
                    except Exception:
                        pass

                tk.Button(
                    b_frame,
                    text=tr(lang, "ext_open_browser_btn", name=b["name"]),
                    command=_launch,
                    bg=ACCENT, fg="#0B1120", activebackground=ACCENT_HOVER, activeforeground="#0B1120",
                    relief="flat", font=("Segoe UI", 9, "bold"), padx=12, pady=6, cursor="hand2"
                ).pack(fill="x", pady=3)
        else:
            tk.Label(
                b_frame, text=tr(lang, "ext_no_browsers"),
                bg=BG_PANEL, fg=AMBER, font=("Segoe UI", 8)
            ).pack(anchor="w")

        steps_box = tk.Frame(wrap, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=10)
        steps_box.pack(fill="x", pady=(2, 10))
        tk.Label(
            steps_box, text=tr(lang, "ext_steps"),
            bg=BG_CARD, fg=TEXT_MAIN, font=("Segoe UI", 9),
            justify="right" if lang == "ar" else "left", anchor="w"
        ).pack(fill="x")

        if sys.platform == "win32":
            auto_var = tk.BooleanVar(value=is_windows_autostart_enabled())
            tk.Checkbutton(
                wrap,
                text=tr(lang, "ext_autostart_lbl"),
                variable=auto_var,
                command=lambda: set_windows_autostart(auto_var.get()),
                bg=BG_PANEL, fg=TEXT_MAIN, selectcolor=BG_INPUT,
                activebackground=BG_PANEL, activeforeground=TEXT_MAIN,
                font=("Segoe UI", 8, "bold"), cursor="hand2"
            ).pack(anchor="w", pady=(0, 10))

        tk.Button(
            wrap, text=tr(lang, "ext_btn_close"), command=dlg.destroy,
            bg=BG_CARD, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 9, "bold"),
            padx=18, pady=5, cursor="hand2"
        ).pack(anchor="e")

    def _show_about(self) -> None:
        messagebox.showinfo(
            tr(self.lang, "about_title", app=APP_NAME),
            tr(
                self.lang,
                "about_body",
                app=APP_NAME,
                ver=APP_VERSION,
                author=APP_AUTHOR,
                port=BRIDGE_PORT,
            ),
        )

    def _start_drag(self, event) -> None:
        self._drag_x = event.x_root - self.winfo_x()
        self._drag_y = event.y_root - self.winfo_y()

    def _on_drag(self, event) -> None:
        if not self._is_maximized:
            self.geometry(f"+{event.x_root - self._drag_x}+{event.y_root - self._drag_y}")

    def _toggle_maximize(self) -> None:
        if self._is_maximized:
            self.geometry(self._normal_geom)
            self._is_maximized = False
        else:
            self._normal_geom = self.geometry()
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            self.geometry(f"{sw}x{sh - 40}+0+0")
            self._is_maximized = True

    def _minimize_window(self) -> None:
        self.overrideredirect(False)
        self.iconify()
        self.bind("<Map>", self._restore_frameless_on_deiconify)

    def _restore_frameless_on_deiconify(self, _event) -> None:
        if self.state() == "normal":
            self.unbind("<Map>")
            self.overrideredirect(True)
            self.after(20, self._apply_windows_frameless_polish)

    def _on_close(self) -> None:
        self.bridge.stop()
        for t in list(self.scheduler.tasks):
            t.pause()
        self.destroy()

    def _choose_dir(self) -> None:
        d = filedialog.askdirectory(initialdir=self.dir_var.get() or self.save_dir)
        if d:
            self.save_dir = d
            self.dir_var.set(d)

    def _update_queue_conc(self) -> None:
        try:
            self.scheduler.set_max_concurrent(int(self.queue_conc_var.get()))
        except ValueError:
            pass

    def _add_download(self) -> None:
        url = self.url_var.get().strip()
        if not url.startswith(("http://", "https://")):
            messagebox.showwarning(
                tr(self.lang, "invalid_url_title"),
                tr(self.lang, "invalid_url_msg"),
            )
            return
        try:
            max_conns = max(1, min(16, int(self.conns_var.get())))
        except ValueError:
            max_conns = 8
        try:
            limit_kbps = max(0.0, float(self.init_limit_var.get() or 0.0))
        except ValueError:
            limit_kbps = 0.0

        save_dir = self.dir_var.get().strip() or self.save_dir
        task = self.scheduler.add_task(url, save_dir, max_conns, limit_kbps, start_immediately=True)
        self._mount_task_card(task)
        self.url_var.set("")

    def _remove_task(self, task_id: int) -> None:
        self.scheduler.remove_task(task_id)
        card = self.cards.pop(task_id, None)
        if card:
            card.destroy()
        if not self.cards:
            self.lbl_empty.pack(fill="x")

    def _update_footer_summary(self) -> None:
        total_speed = 0.0
        active_tasks = 0
        for task in list(self.scheduler.tasks):
            snap = task.snapshot()
            if snap["status"] in ("Downloading", "Probing", "Merging"):
                active_tasks += 1
                total_speed += snap["speed_bps"]
        self.lbl_footer.config(
            text=tr(
                self.lang,
                "footer_stats",
                total=len(self.scheduler.tasks),
                active=active_tasks,
                max_conc=self.scheduler.max_concurrent,
                speed=format_bytes(total_speed, self.lang),
            )
        )

    def _ui_refresh_loop(self) -> None:
        total_speed = 0.0
        active_tasks = 0
        for task in list(self.scheduler.tasks):
            snap = task.snapshot()
            card = self.cards.get(task.task_id)
            if card:
                card.refresh(snap)
            if snap["status"] in ("Downloading", "Probing", "Merging"):
                active_tasks += 1
                total_speed += snap["speed_bps"]

        self.lbl_footer.config(
            text=tr(
                self.lang,
                "footer_stats",
                total=len(self.scheduler.tasks),
                active=active_tasks,
                max_conc=self.scheduler.max_concurrent,
                speed=format_bytes(total_speed, self.lang),
            )
        )
        self.after(300, self._ui_refresh_loop)


def parse_cli_args() -> tuple[dict | None, str | None]:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} by {APP_AUTHOR}")
    parser.add_argument("--url", help="Direct download URL", default="")
    parser.add_argument("--cookie", help="Optional Cookie header", default="")
    parser.add_argument("--referer", help="Optional Referer header", default="")
    parser.add_argument("--filename", help="Optional suggested filename", default="")
    parser.add_argument("--lang", choices=["ar", "en"], help="Initial UI language (ar or en)", default=None)
    args, _ = parser.parse_known_args()
    payload = None
    if args.url:
        payload = {
            "url": args.url,
            "cookie": args.cookie,
            "referer": args.referer,
            "filename": args.filename,
        }
    return payload, args.lang


if __name__ == "__main__":
    cli_payload, cli_lang = parse_cli_args()
    if cli_payload and try_forward_to_running_instance(cli_payload):
        sys.exit(0)
    app = FramelessDownloaderApp(initial_payload=cli_payload, initial_lang=cli_lang)
    app.mainloop()
