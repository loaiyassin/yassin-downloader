#!/usr/bin/env python3
"""
Yassin Downloader Setup — Standalone Bilingual Windows Installer (No Store Needed)
Author  : LOAI MOHAMED ALAMIN YASSIN
License : MIT License (100% Free & Open Source)
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox

try:
    import winreg
except ImportError:
    winreg = None  # type: ignore

APP_NAME = "Yassin Downloader"
APP_VERSION = "2.3.0"
APP_AUTHOR = "LOAI MOHAMED ALAMIN YASSIN"
EXE_INSTALL_NAME = "Yassin Downloader.exe"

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

SETUP_I18N: dict[str, dict[str, str]] = {
    "ar": {
        "title": f"مثبّت {APP_NAME} v{APP_VERSION}",
        "lang_btn": "🌐 English",
        "headline": f"⚡ تثبيت {APP_NAME} v{APP_VERSION}",
        "sub": f"تطوير: {APP_AUTHOR}  •  مفتوح المصدر ومجاني تماماً (MIT)",
        "path_lbl": "مسار التثبيت:",
        "opt_desktop": "إنشاء اختصار على سطح المكتب (Desktop Shortcut)",
        "opt_startmenu": "إضافة اختصار في قائمة ابدأ (Start Menu)",
        "opt_autostart": "تشغيل تلقائي مع بدء Windows (لالتقاط التحميلات دائماً)",
        "opt_browser": "فتح صفحة إضافات المتصفح ونسخ مسار الإضافة تلقائياً بعد التثبيت",
        "browser_pick": "المتصفح المستهدف للربط السريع:",
        "btn_install": "⬇ تثبيت الآن",
        "btn_installing": "جارٍ التثبيت...",
        "btn_cancel": "إغلاق",
        "status_ready": "جاهز للتثبيت — لا يتطلب صلاحيات مسؤول ولا نشر على المتجر.",
        "status_copy_exe": "جارٍ نسخ ملف البرنامج...",
        "status_copy_ext": "جارٍ تثبيت ملفات إضافة المتصفح...",
        "status_shortcuts": "جارٍ إنشاء الاختصارات وتسجيل البرنامج في Windows...",
        "status_done": "✓ اكتمل التثبيت بنجاح! مسار الإضافة منسوخ الآن في الحافظة.",
        "done_guide": (
            "اكتمل تثبيت Yassin Downloader وإعداد ملفات الإضافة!\n\n"
            "لربط المتصفح (مرة واحدة فقط):\n"
            "1. فعّل «وضع المطور / Developer mode» في صفحة الإضافات التي ستفتح.\n"
            "2. اضغط «تحميل إضافة غير مضغوطة / Load unpacked».\n"
            "3. اضغط Ctrl+V في شريط المسار (تم نسخه تلقائياً) ثم «Select Folder»."
        ),
        "btn_launch_app": "🚀 تشغيل Yassin Downloader",
        "btn_open_ext": "🌐 فتح إضافات المتصفح + نسخ المسار",
        "btn_open_folder": "📂 فتح مجلد الإضافة",
        "err_title": "خطأ أثناء التثبيت",
        "err_locked": "ملف Yassin Downloader.exe قيد التشغيل حالياً. يرجى إغلاقه ثم المحاولة مرة أخرى.",
        "no_browser": "لم يتم العثور على Chrome/Edge (يمكنك فتح chrome://extensions يدوياً)",
    },
    "en": {
        "title": f"{APP_NAME} v{APP_VERSION} Setup",
        "lang_btn": "🌐 العربية",
        "headline": f"⚡ Install {APP_NAME} v{APP_VERSION}",
        "sub": f"Developed by: {APP_AUTHOR}  •  100% Free & Open Source (MIT)",
        "path_lbl": "Install Location:",
        "opt_desktop": "Create Desktop Shortcut",
        "opt_startmenu": "Create Start Menu Shortcut",
        "opt_autostart": "Start automatically with Windows (always ready for downloads)",
        "opt_browser": "Open Browser Extensions page & auto-copy extension path after install",
        "browser_pick": "Target Browser for Quick Connect:",
        "btn_install": "⬇ Install Now",
        "btn_installing": "Installing...",
        "btn_cancel": "Close",
        "status_ready": "Ready to install — no admin rights or browser store required.",
        "status_copy_exe": "Copying Yassin Downloader executable...",
        "status_copy_ext": "Installing browser extension files...",
        "status_shortcuts": "Creating shortcuts & registering with Windows...",
        "status_done": "✓ Installation complete! Extension folder path copied to clipboard.",
        "done_guide": (
            "Yassin Downloader & the browser extension files are installed!\n\n"
            "One-Time Browser Connect:\n"
            "1. Turn ON «Developer mode» on the Extensions page that opens.\n"
            "2. Click «Load unpacked».\n"
            "3. Press Ctrl+V in the folder bar (already copied!) and click «Select Folder»."
        ),
        "btn_launch_app": "🚀 Launch Yassin Downloader",
        "btn_open_ext": "🌐 Open Browser Extensions + Copy Path",
        "btn_open_folder": "📂 Open Extension Folder",
        "err_title": "Installation Error",
        "err_locked": "Yassin Downloader.exe is currently running. Please close it and try again.",
        "no_browser": "No Chrome/Edge detected (you can open chrome://extensions manually)",
    },
}


def get_bundle_root() -> str:
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return meipass
    return os.path.dirname(os.path.abspath(__file__))


def get_default_install_dir() -> str:
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        return os.path.join(local_app, "YassinDownloader")
    return os.path.join(os.path.expanduser("~"), "YassinDownloader")


def detect_browsers() -> list[dict[str, str]]:
    if sys.platform != "win32":
        return []
    pf = os.environ.get("PROGRAMFILES", r"C:\Program Files")
    pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
    local = os.environ.get("LOCALAPPDATA", "")
    specs = [
        ("Google Chrome", "chrome://extensions", [
            os.path.join(pf, "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(pf86, "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(local, "Google", "Chrome", "Application", "chrome.exe"),
        ]),
        ("Microsoft Edge", "edge://extensions", [
            os.path.join(pf86, "Microsoft", "Edge", "Application", "msedge.exe"),
            os.path.join(pf, "Microsoft", "Edge", "Application", "msedge.exe"),
        ]),
        ("Brave", "brave://extensions", [
            os.path.join(pf, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
            os.path.join(local, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
        ]),
        ("Opera", "opera://extensions", [
            os.path.join(local, "Programs", "Opera", "opera.exe"),
            os.path.join(local, "Programs", "Opera GX", "opera.exe"),
        ]),
    ]
    out: list[dict[str, str]] = []
    for name, url, paths in specs:
        exe = next((p for p in paths if p and os.path.isfile(p)), None)
        if exe:
            out.append({"name": name, "url": url, "exe": exe})
    return out


def create_windows_shortcut(lnk_path: str, target_exe: str, work_dir: str, desc: str) -> None:
    if sys.platform != "win32":
        return
    os.makedirs(os.path.dirname(lnk_path), exist_ok=True)
    ps = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$s = $ws.CreateShortcut('{lnk_path.replace(chr(39), chr(39)*2)}'); "
        f"$s.TargetPath = '{target_exe.replace(chr(39), chr(39)*2)}'; "
        f"$s.WorkingDirectory = '{work_dir.replace(chr(39), chr(39)*2)}'; "
        f"$s.Description = '{desc.replace(chr(39), chr(39)*2)}'; "
        "$s.Save()"
    )
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
        check=False,
        creationflags=creationflags,
    )


def find_payload_sources() -> tuple[str, str]:
    root = get_bundle_root()
    exe_candidates = [
        os.path.join(root, "payload", EXE_INSTALL_NAME),
        os.path.join(root, "dist", f"Yassin Downloader v{APP_VERSION}.exe"),
        os.path.join(root, "dist", EXE_INSTALL_NAME),
    ]
    ext_candidates = [
        os.path.join(root, "browser_extension"),
    ]
    exe_src = next((p for p in exe_candidates if os.path.isfile(p)), "")
    ext_src = next((p for p in ext_candidates if os.path.isfile(os.path.join(p, "manifest.json"))), "")
    return exe_src, ext_src


def perform_install(
    install_dir: str,
    create_desktop: bool,
    create_startmenu: bool,
    enable_autostart: bool,
    status_cb=None,
) -> tuple[str, str]:
    exe_src, ext_src = find_payload_sources()
    if not exe_src:
        raise FileNotFoundError("Embedded Yassin Downloader.exe payload not found.")
    if not ext_src:
        raise FileNotFoundError("Embedded browser_extension payload not found.")

    os.makedirs(install_dir, exist_ok=True)
    target_exe = os.path.join(install_dir, EXE_INSTALL_NAME)
    target_ext = os.path.join(install_dir, "browser_extension")

    if status_cb:
        status_cb("status_copy_exe")
    shutil.copy2(exe_src, target_exe)

    if status_cb:
        status_cb("status_copy_ext")
    os.makedirs(target_ext, exist_ok=True)
    for fname in os.listdir(ext_src):
        s_item = os.path.join(ext_src, fname)
        d_item = os.path.join(target_ext, fname)
        if os.path.isfile(s_item):
            shutil.copy2(s_item, d_item)

    if status_cb:
        status_cb("status_shortcuts")

    # Write clean uninstaller script
    uninst_bat = os.path.join(install_dir, "uninstall.bat")
    desktop_lnk = os.path.join(os.path.expanduser("~"), "Desktop", f"{APP_NAME}.lnk")
    start_dir = os.path.join(
        os.environ.get("APPDATA", os.path.expanduser("~")),
        "Microsoft", "Windows", "Start Menu", "Programs", APP_NAME,
    )
    start_lnk = os.path.join(start_dir, f"{APP_NAME}.lnk")

    with open(uninst_bat, "w", encoding="utf-8") as f:
        f.write("@echo off\r\n")
        f.write('taskkill /F /IM "Yassin Downloader.exe" >nul 2>&1\r\n')
        f.write('reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" /v "YassinDownloader" /f >nul 2>&1\r\n')
        f.write('reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\YassinDownloader" /f >nul 2>&1\r\n')
        f.write(f'del /F /Q "{desktop_lnk}" >nul 2>&1\r\n')
        f.write(f'rmdir /S /Q "{start_dir}" >nul 2>&1\r\n')
        f.write(f'start "" /min cmd /c "timeout /t 2 /nobreak >nul & rmdir /S /Q ""{install_dir}"""\r\n')

    if create_desktop:
        create_windows_shortcut(desktop_lnk, target_exe, install_dir, f"{APP_NAME} by {APP_AUTHOR}")
    if create_startmenu:
        create_windows_shortcut(start_lnk, target_exe, install_dir, f"{APP_NAME} by {APP_AUTHOR}")

    if sys.platform == "win32" and winreg is not None:
        # Autostart entry
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE,
            ) as rk:
                if enable_autostart:
                    winreg.SetValueEx(rk, "YassinDownloader", 0, winreg.REG_SZ, f'"{target_exe}"')
                else:
                    try:
                        winreg.DeleteValue(rk, "YassinDownloader")
                    except FileNotFoundError:
                        pass
        except OSError:
            pass

        # Apps & Features (Uninstall) entry
        try:
            with winreg.CreateKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Uninstall\YassinDownloader",
            ) as uk:
                winreg.SetValueEx(uk, "DisplayName", 0, winreg.REG_SZ, APP_NAME)
                winreg.SetValueEx(uk, "DisplayVersion", 0, winreg.REG_SZ, APP_VERSION)
                winreg.SetValueEx(uk, "Publisher", 0, winreg.REG_SZ, APP_AUTHOR)
                winreg.SetValueEx(uk, "InstallLocation", 0, winreg.REG_SZ, install_dir)
                winreg.SetValueEx(uk, "DisplayIcon", 0, winreg.REG_SZ, target_exe)
                winreg.SetValueEx(uk, "UninstallString", 0, winreg.REG_SZ, f'cmd /c "{uninst_bat}"')
                winreg.SetValueEx(uk, "NoModify", 0, winreg.REG_DWORD, 1)
                winreg.SetValueEx(uk, "NoRepair", 0, winreg.REG_DWORD, 1)
        except OSError:
            pass

    return target_exe, target_ext


class YassinSetupApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.lang = "ar"
        self.browsers = detect_browsers()
        self.installed_exe = ""
        self.installed_ext = ""
        self.is_done = False

        self.configure(bg=BG_ROOT)
        self.geometry("620x520")
        self.resizable(False, False)

        self.dir_var = tk.StringVar(value=get_default_install_dir())
        self.desktop_var = tk.BooleanVar(value=True)
        self.startmenu_var = tk.BooleanVar(value=True)
        self.autostart_var = tk.BooleanVar(value=True)
        self.open_browser_var = tk.BooleanVar(value=True)
        self.selected_browser_var = tk.StringVar(
            value=self.browsers[0]["name"] if self.browsers else ""
        )

        self._build_ui()
        self._apply_lang()

    def _t(self, key: str) -> str:
        return SETUP_I18N[self.lang][key]

    def _toggle_lang(self) -> None:
        self.lang = "en" if self.lang == "ar" else "ar"
        self._apply_lang()

    def _build_ui(self) -> None:
        outer = tk.Frame(self, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1, padx=22, pady=18)
        outer.pack(fill="both", expand=True, padx=12, pady=12)

        hdr = tk.Frame(outer, bg=BG_PANEL)
        hdr.pack(fill="x")
        self.lbl_headline = tk.Label(hdr, bg=BG_PANEL, fg=ACCENT, font=("Segoe UI", 13, "bold"))
        self.lbl_headline.pack(side="left")

        self.btn_lang = tk.Button(
            hdr, command=self._toggle_lang, bg="#1E3A5F", fg=ACCENT,
            activebackground=ACCENT, activeforeground="#0B1120",
            relief="flat", padx=10, pady=2, font=("Segoe UI", 8, "bold"), cursor="hand2"
        )
        self.btn_lang.pack(side="right")

        self.lbl_sub = tk.Label(outer, bg=BG_PANEL, fg=TEXT_MUTED, font=("Segoe UI", 8))
        self.lbl_sub.pack(anchor="w", pady=(2, 12))

        self.lbl_path = tk.Label(outer, bg=BG_PANEL, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold"))
        self.lbl_path.pack(anchor="w")
        tk.Entry(
            outer, textvariable=self.dir_var, bg=BG_INPUT, fg=TEXT_MAIN,
            relief="flat", highlightbackground=BORDER, highlightthickness=1, font=("Consolas", 9)
        ).pack(fill="x", ipady=5, pady=(4, 12))

        opts = tk.Frame(outer, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=10)
        opts.pack(fill="x", pady=(0, 12))

        self.chk_desktop = tk.Checkbutton(
            opts, variable=self.desktop_var, bg=BG_CARD, fg=TEXT_MAIN,
            selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN,
            font=("Segoe UI", 9), anchor="w"
        )
        self.chk_desktop.pack(fill="x", pady=2)

        self.chk_start = tk.Checkbutton(
            opts, variable=self.startmenu_var, bg=BG_CARD, fg=TEXT_MAIN,
            selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN,
            font=("Segoe UI", 9), anchor="w"
        )
        self.chk_start.pack(fill="x", pady=2)

        self.chk_auto = tk.Checkbutton(
            opts, variable=self.autostart_var, bg=BG_CARD, fg=TEXT_MAIN,
            selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=TEXT_MAIN,
            font=("Segoe UI", 9), anchor="w"
        )
        self.chk_auto.pack(fill="x", pady=2)

        self.chk_browser = tk.Checkbutton(
            opts, variable=self.open_browser_var, bg=BG_CARD, fg=GREEN,
            selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=GREEN,
            font=("Segoe UI", 9, "bold"), anchor="w"
        )
        self.chk_browser.pack(fill="x", pady=2)

        b_row = tk.Frame(opts, bg=BG_CARD)
        b_row.pack(fill="x", pady=(6, 0))
        self.lbl_bpick = tk.Label(b_row, bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8))
        self.lbl_bpick.pack(side="left")

        if self.browsers:
            names = [b["name"] for b in self.browsers]
            menu = tk.OptionMenu(b_row, self.selected_browser_var, *names)
            menu.config(
                bg=BG_INPUT, fg=ACCENT, activebackground=BORDER, activeforeground=TEXT_MAIN,
                relief="flat", highlightthickness=1, highlightbackground=BORDER, font=("Segoe UI", 8, "bold")
            )
            menu.pack(side="left", padx=8)
        else:
            self.lbl_nobrowser = tk.Label(b_row, bg=BG_CARD, fg=AMBER, font=("Segoe UI", 8))
            self.lbl_nobrowser.pack(side="left", padx=6)

        self.lbl_status = tk.Label(
            outer, bg=BG_PANEL, fg=TEXT_MUTED, font=("Segoe UI", 9), anchor="w", justify="left", wraplength=540
        )
        self.lbl_status.pack(fill="x", pady=(4, 10))

        self.done_frame = tk.Frame(outer, bg=BG_CARD, highlightbackground=GREEN, highlightthickness=1, padx=12, pady=10)
        self.lbl_done_guide = tk.Label(
            self.done_frame, bg=BG_CARD, fg=TEXT_MAIN, font=("Segoe UI", 9), justify="right", anchor="w", wraplength=520
        )
        self.lbl_done_guide.pack(fill="x")

        done_btns = tk.Frame(self.done_frame, bg=BG_CARD)
        done_btns.pack(fill="x", pady=(8, 0))
        self.btn_launch = tk.Button(
            done_btns, command=self._launch_installed_app, bg=GREEN, fg="#0B1120",
            relief="flat", font=("Segoe UI", 8, "bold"), padx=10, pady=5, cursor="hand2"
        )
        self.btn_launch.pack(side="left", padx=(0, 6))
        self.btn_open_ext = tk.Button(
            done_btns, command=self._open_selected_browser, bg=ACCENT, fg="#0B1120",
            relief="flat", font=("Segoe UI", 8, "bold"), padx=10, pady=5, cursor="hand2"
        )
        self.btn_open_ext.pack(side="left", padx=(0, 6))
        self.btn_open_folder = tk.Button(
            done_btns, command=self._open_ext_folder, bg=BG_INPUT, fg=TEXT_MAIN,
            relief="flat", font=("Segoe UI", 8, "bold"), padx=10, pady=5, cursor="hand2"
        )
        self.btn_open_folder.pack(side="left")

        bot = tk.Frame(outer, bg=BG_PANEL)
        bot.pack(fill="x", side="bottom", pady=(10, 0))

        self.btn_install = tk.Button(
            bot, command=self._start_install, bg=ACCENT, fg="#0B1120",
            activebackground=ACCENT_HOVER, activeforeground="#0B1120",
            relief="flat", font=("Segoe UI", 10, "bold"), padx=20, pady=7, cursor="hand2"
        )
        self.btn_install.pack(side="right")

        self.btn_cancel = tk.Button(
            bot, command=self.destroy, bg=BG_CARD, fg=TEXT_MAIN,
            relief="flat", font=("Segoe UI", 9), padx=16, pady=7, cursor="hand2"
        )
        self.btn_cancel.pack(side="left")

    def _apply_lang(self) -> None:
        self.title(self._t("title"))
        self.btn_lang.config(text=self._t("lang_btn"))
        self.lbl_headline.config(text=self._t("headline"))
        self.lbl_sub.config(text=self._t("sub"))
        self.lbl_path.config(text=self._t("path_lbl"))
        self.chk_desktop.config(text=self._t("opt_desktop"))
        self.chk_start.config(text=self._t("opt_startmenu"))
        self.chk_auto.config(text=self._t("opt_autostart"))
        self.chk_browser.config(text=self._t("opt_browser"))
        self.lbl_bpick.config(text=self._t("browser_pick"))
        if hasattr(self, "lbl_nobrowser"):
            self.lbl_nobrowser.config(text=self._t("no_browser"))
        self.btn_install.config(text=self._t("btn_install"))
        self.btn_cancel.config(text=self._t("btn_cancel"))
        self.lbl_done_guide.config(
            text=self._t("done_guide"),
            justify="right" if self.lang == "ar" else "left",
        )
        self.btn_launch.config(text=self._t("btn_launch_app"))
        self.btn_open_ext.config(text=self._t("btn_open_ext"))
        self.btn_open_folder.config(text=self._t("btn_open_folder"))
        if not self.is_done:
            self.lbl_status.config(text=self._t("status_ready"))
        else:
            self.lbl_status.config(text=self._t("status_done"), fg=GREEN)

    def _start_install(self) -> None:
        self.btn_install.config(state="disabled", text=self._t("btn_installing"))
        install_dir = self.dir_var.get().strip() or get_default_install_dir()

        def worker() -> None:
            try:
                exe_path, ext_path = perform_install(
                    install_dir=install_dir,
                    create_desktop=self.desktop_var.get(),
                    create_startmenu=self.startmenu_var.get(),
                    enable_autostart=self.autostart_var.get(),
                    status_cb=lambda k: self.after(0, lambda key=k: self.lbl_status.config(text=self._t(key), fg=ACCENT)),
                )
                self.after(0, lambda: self._on_install_done(exe_path, ext_path))
            except PermissionError:
                self.after(0, lambda: self._on_install_error(self._t("err_locked")))
            except Exception as exc:
                self.after(0, lambda e=str(exc): self._on_install_error(e))

        threading.Thread(target=worker, daemon=True).start()

    def _on_install_error(self, msg: str) -> None:
        self.btn_install.config(state="normal", text=self._t("btn_install"))
        self.lbl_status.config(text=msg, fg=RED)
        messagebox.showerror(self._t("err_title"), msg)

    def _on_install_done(self, exe_path: str, ext_path: str) -> None:
        self.installed_exe = exe_path
        self.installed_ext = ext_path
        self.is_done = True
        self.clipboard_clear()
        self.clipboard_append(ext_path)
        self.update_idletasks()

        self.lbl_status.config(text=self._t("status_done"), fg=GREEN)
        self.done_frame.pack(fill="x", pady=(0, 8))
        self.btn_install.pack_forget()

        if self.open_browser_var.get():
            self._open_selected_browser()
        self._launch_installed_app()

    def _open_selected_browser(self) -> None:
        if self.installed_ext:
            self.clipboard_clear()
            self.clipboard_append(self.installed_ext)
            self.update_idletasks()
        target = next((b for b in self.browsers if b["name"] == self.selected_browser_var.get()), None)
        if target:
            try:
                subprocess.Popen([target["exe"], target["url"]])
            except Exception:
                pass

    def _open_ext_folder(self) -> None:
        if self.installed_ext and os.path.isdir(self.installed_ext) and sys.platform == "win32":
            os.startfile(self.installed_ext)

    def _launch_installed_app(self) -> None:
        if self.installed_exe and os.path.isfile(self.installed_exe):
            try:
                subprocess.Popen([self.installed_exe])
            except Exception:
                pass


if __name__ == "__main__":
    app = YassinSetupApp()
    app.mainloop()
