"""Guided YouTube sign-in dialog using the user's real browser session (no embedded WebView)."""

from __future__ import annotations

import subprocess
import threading
from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, GLib, Gtk

from ..config import BROWSER_COOKIE_CHOICES, Settings, save_settings
from ..engine import detect_installed_browser, resolve_cookies_browser, resolve_js_runtime

YOUTUBE_LOGIN_URL = "https://www.youtube.com/"
_TEST_VIDEO_URL = "https://www.youtube.com/watch?v=jNQXAC9IVRw"


class YouTubeLoginDialog(Adw.Dialog):
    """Guides the user to sign in via their system browser and use its cookies in yt-dlp."""

    def __init__(
        self,
        settings: Settings,
        on_saved: Callable[[], None] | None = None,
        on_toast: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__()
        self.settings = settings
        self._on_saved = on_saved
        self._on_toast = on_toast

        self.set_title("Sign in to YouTube")
        self.set_content_width(480)

        toolbar_view = Adw.ToolbarView()
        toolbar_view.add_top_bar(Adw.HeaderBar())

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        body.set_margin_start(20)
        body.set_margin_end(20)
        body.set_margin_top(12)
        body.set_margin_bottom(20)

        # Explanation
        intro = Gtk.Label(
            label=(
                "Google blocks embedded login windows for security. Sign in inside your regular "
                "browser — Dropframe never sees or stores your password."
            ),
            xalign=0,
            wrap=True,
        )
        intro.add_css_class("df-meta")
        body.append(intro)

        # Step-by-step group
        group = Adw.PreferencesGroup()

        step1 = Adw.ActionRow(
            title="1. Sign in to YouTube",
            subtitle="Opens youtube.com in your default browser (log in if you aren't already).",
        )
        open_btn = Gtk.Button(label="Open YouTube", valign=Gtk.Align.CENTER)
        open_btn.connect("clicked", self._on_open_youtube)
        step1.add_suffix(open_btn)
        group.add(step1)

        self._b_keys = [k for k, _ in BROWSER_COOKIE_CHOICES]
        initial_browser = settings.cookies_browser or detect_installed_browser()
        self._browser_row = Adw.ComboRow(
            title="2. Use Browser Session",
            subtitle="Pick the browser where you're signed in to YouTube.",
        )
        self._browser_row.set_model(Gtk.StringList.new([lbl for _, lbl in BROWSER_COOKIE_CHOICES]))
        self._browser_row.set_selected(
            self._b_keys.index(initial_browser) if initial_browser in self._b_keys else 0
        )
        group.add(self._browser_row)

        self._file_row = Adw.ActionRow(
            title="Or use cookies.txt",
            subtitle=settings.cookies_file or "Optional exported Netscape cookies file",
        )
        file_box = Gtk.Box(spacing=6, valign=Gtk.Align.CENTER)
        pick_btn = Gtk.Button(label="Choose…")
        pick_btn.connect("clicked", self._on_pick_cookies)
        clear_btn = Gtk.Button(icon_name="edit-clear-symbolic", tooltip_text="Clear cookies file")
        clear_btn.add_css_class("flat")
        clear_btn.connect("clicked", self._on_clear_cookies)
        file_box.append(pick_btn)
        file_box.append(clear_btn)
        self._file_row.add_suffix(file_box)
        group.add(self._file_row)

        body.append(group)

        # Rate-limit note
        note = Gtk.Label(
            label=(
                "Tip: Signing in clears signed-out verification prompts, but YouTube still rate-limits "
                "heavy bursts. Lower Parallel Downloads to 1 for large playlists."
            ),
            xalign=0,
            wrap=True,
        )
        note.add_css_class("caption")
        note.add_css_class("dim-label")
        body.append(note)

        # Test status row
        status_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._spinner = Gtk.Spinner()
        self._spinner.set_visible(False)
        self._status_lbl = Gtk.Label(label="", xalign=0, wrap=True, hexpand=True)
        self._status_lbl.add_css_class("caption")
        status_box.append(self._spinner)
        status_box.append(self._status_lbl)
        body.append(status_box)

        # Bottom buttons
        btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, halign=Gtk.Align.END)
        self._test_btn = Gtk.Button(label="Test Sign-In")
        self._test_btn.connect("clicked", self._on_test_clicked)
        save_btn = Gtk.Button(label="Save & Use")
        save_btn.add_css_class("suggested-action")
        save_btn.connect("clicked", self._on_save_clicked)
        btns.append(self._test_btn)
        btns.append(save_btn)
        body.append(btns)

        toolbar_view.set_content(body)
        self.set_child(toolbar_view)

    def _on_open_youtube(self, _btn: Gtk.Button) -> None:
        try:
            Gio.AppInfo.launch_default_for_uri(YOUTUBE_LOGIN_URL, None)
            self._status_lbl.set_label("Opened YouTube in your browser. Come back and click Test Sign-In or Save & Use.")
        except Exception as exc:
            self._status_lbl.set_label(f"Could not open browser: {exc}")

    def _on_pick_cookies(self, _btn: Gtk.Button) -> None:
        dlg = Gtk.FileDialog(title="Select cookies.txt")
        def on_done(d: Gtk.FileDialog, res: Gio.AsyncResult):
            try:
                f = d.open_finish(res)
                if f and f.get_path():
                    self.settings.cookies_file = f.get_path()
                    self._file_row.set_subtitle(self.settings.cookies_file)
            except Exception:
                pass
        dlg.open(self.get_root(), None, on_done)

    def _on_clear_cookies(self, _btn: Gtk.Button) -> None:
        self.settings.cookies_file = ""
        self._file_row.set_subtitle("Optional exported Netscape cookies file")

    def _selected_browser(self) -> str:
        idx = self._browser_row.get_selected()
        return self._b_keys[idx] if 0 <= idx < len(self._b_keys) else ""

    def _apply_settings(self) -> None:
        self.settings.cookies_browser = self._selected_browser()
        save_settings(self.settings)
        if self._on_saved:
            self._on_saved()

    def _on_save_clicked(self, _btn: Gtk.Button) -> None:
        self._apply_settings()
        if self._on_toast:
            b = self.settings.cookies_browser
            if self.settings.cookies_file:
                self._on_toast("Saved YouTube cookies.txt configuration")
            elif b:
                self._on_toast(f"Using {b.title()} browser session for YouTube")
            else:
                self._on_toast("Browser cookie sign-in disabled")
        self.close()

    def _on_test_clicked(self, _btn: Gtk.Button) -> None:
        self._apply_settings()
        self._test_btn.set_sensitive(False)
        self._spinner.set_visible(True)
        self._spinner.start()
        self._status_lbl.remove_css_class("error")
        self._status_lbl.remove_css_class("success")
        self._status_lbl.set_label("Testing YouTube connection with your selected session…")

        cmd = [
            self.settings.resolved_ytdlp(),
            "--no-color",
            "--no-warnings",
            "--skip-download",
            "--print", "id",
        ]
        js_rt = resolve_js_runtime()
        if js_rt:
            cmd.extend(["--js-runtimes", js_rt])
        if self.settings.cookies_file and Path(self.settings.cookies_file).expanduser().is_file():
            cmd.extend(["--cookies", str(Path(self.settings.cookies_file).expanduser())])
        elif self.settings.cookies_browser:
            cmd.extend(["--cookies-from-browser", resolve_cookies_browser(self.settings.cookies_browser)])
        cmd.extend(["--", _TEST_VIDEO_URL])

        def worker():
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                if proc.returncode == 0 and proc.stdout.strip():
                    GLib.idle_add(done, True, "Connected! Your YouTube session works with Dropframe.")
                else:
                    stderr = proc.stderr or ""
                    if "secretstorage" in stderr.lower():
                        err = "Missing Python module 'secretstorage' (needed to read GNOME Keyring cookies). Run: python3 -m pip install --user secretstorage — or use cookies.txt."
                    else:
                        lines = [ln.strip() for ln in stderr.splitlines() if ln.strip()]
                        err = lines[-1][:180] if lines else f"yt-dlp exited with code {proc.returncode}"
                    GLib.idle_add(done, False, err)
            except Exception as exc:
                msg = str(exc)[:180]
                GLib.idle_add(done, False, msg)

        def done(ok: bool, msg: str):
            self._spinner.stop()
            self._spinner.set_visible(False)
            self._test_btn.set_sensitive(True)
            self._status_lbl.add_css_class("success" if ok else "error")
            self._status_lbl.set_label(msg)
            return False

        threading.Thread(target=worker, daemon=True).start()
