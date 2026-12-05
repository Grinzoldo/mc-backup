# -*- coding: utf-8 -*-
"""
Minecraft Server Backup Tool (Windows, tkinter) - LOCAL SERVER VERSION
- Copies the world folder(s) directly from the server folder on this PC
- RCON (built-in, no extra package needed) for server commands
- English / Deutsch switchable live
No extra packages required (pure Python standard library).
"""

import datetime
import json
import os
import queue
import shutil
import socket
import struct
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

# When packaged as .exe (PyInstaller), keep the config next to the .exe
_BASE = sys.executable if getattr(sys, "frozen", False) else __file__
# Settings live in %APPDATA%\MinecraftBackup so they survive no matter where the .exe is started from
_APPDATA = os.environ.get("APPDATA")
CONFIG_DIR = Path(_APPDATA) / "MinecraftBackup" if _APPDATA else Path(_BASE).parent
CONFIG_FILE = CONFIG_DIR / "backup_config.json"
OLD_CONFIG_FILE = Path(_BASE).with_name("backup_config.json")  # older versions
BACKUP_INTERVAL = 2 * 60 * 60  # 2 hours in seconds

# --------------------------------------------------------------------------
# Translations
# --------------------------------------------------------------------------
TR = {
    "en": {
        "title": "Minecraft Server Backup",
        "language": "Language:",
        "server_frame": "Server (on this PC)",
        "rcon_frame": "RCON (server commands)",
        "target_frame": "Backup location",
        "control_frame": "Backup",
        "log_frame": "Status log",
        "server_dir": "Server folder:",
        "worlds": "World folder(s):",
        "rcon_host": "RCON host:",
        "rcon_port": "RCON port:",
        "rcon_password": "RCON password:",
        "target": "Target folder:",
        "browse": "Browse...",
        "save_settings": "Save settings",
        "autostart_timer": "Start the 2 h timer automatically when the program opens",
        "start_now": "Start Backup Now",
        "timer_start": "Start auto timer (2 h)",
        "timer_stop": "Stop auto timer",
        "next_backup": "Next backup in: {t}",
        "timer_off": "Auto timer is stopped",
        "backup_running": "Backup is running...",
        # chat messages (sent to the game)
        "chat_10": "Warning: Server backup starting in 10 minutes!",
        "chat_5": "Warning: Server backup starting in 5 minutes!",
        "chat_progress": "Backup in progress...",
        "chat_done": "Backup complete!",
        # log
        "log_start_manual": "Manual backup started.",
        "log_start_auto": "Automatic backup started.",
        "log_rcon_connect": "Connecting to RCON {host}:{port} ...",
        "log_rcon_ok": "RCON connected.",
        "log_rcon_cmd": "RCON command sent: {cmd}",
        "log_copy": "Copying '{src}' to '{dst}' ...",
        "log_progress": "  ... {n} files copied",
        "log_file_error": "  ERROR copying {path}: {err}",
        "log_copy_done": "Copy finished: {n} files, {err} errors.",
        "log_save_on_ok": "Auto-save re-enabled (save-on).",
        "log_save_on_fail": "WARNING: could not send save-on! Run /save-on manually in the server console!",
        "log_done": "Backup completed successfully.",
        "log_failed": "Backup FAILED: {err}",
        "log_rcon_hint": "Hint: the server must be running and RCON must be enabled in server.properties.",
        "log_warning_sent": "Chat warning sent: {msg}",
        "log_warning_fail": "Could not send chat warning: {err}",
        "log_timer_started": "Auto timer started. Next backup in 2 hours.",
        "log_timer_stopped": "Auto timer stopped.",
        "log_cfg_saved": "Settings saved.",
        "log_busy": "A backup is already running.",
        "log_missing": "Please fill in all fields first (missing: {fields}).",
        "log_world_missing": "World folder '{w}' not found in the server folder (skipped).",
        "log_no_world": "No world folder found - please check the server folder and world names.",
        "log_bad_target": "The target folder must not be inside the server folder.",
        "rcon_auth_fail": "RCON authentication failed (wrong password?)",
        "quit_ask": "Backup is running. Quit anyway?",
    },
    "de": {
        "title": "Minecraft Server Backup",
        "language": "Sprache:",
        "server_frame": "Server (auf diesem PC)",
        "rcon_frame": "RCON (Server-Befehle)",
        "target_frame": "Speicherort",
        "control_frame": "Backup",
        "log_frame": "Status-Log",
        "server_dir": "Server-Ordner:",
        "worlds": "Welt-Ordner:",
        "rcon_host": "RCON-Host:",
        "rcon_port": "RCON-Port:",
        "rcon_password": "RCON-Passwort:",
        "target": "Zielordner:",
        "browse": "Durchsuchen...",
        "save_settings": "Einstellungen speichern",
        "autostart_timer": "2-Std.-Timer beim Öffnen des Programms automatisch starten",
        "start_now": "Backup jetzt starten",
        "timer_start": "Auto-Timer starten (2 Std.)",
        "timer_stop": "Auto-Timer stoppen",
        "next_backup": "Nächstes Backup in: {t}",
        "timer_off": "Auto-Timer ist gestoppt",
        "backup_running": "Backup läuft...",
        # chat messages (sent to the game)
        "chat_10": "Achtung: Server-Backup startet in 10 Minuten!",
        "chat_5": "Achtung: Server-Backup startet in 5 Minuten!",
        "chat_progress": "Backup läuft...",
        "chat_done": "Backup abgeschlossen!",
        # log
        "log_start_manual": "Manuelles Backup gestartet.",
        "log_start_auto": "Automatisches Backup gestartet.",
        "log_rcon_connect": "Verbinde mit RCON {host}:{port} ...",
        "log_rcon_ok": "RCON verbunden.",
        "log_rcon_cmd": "RCON-Befehl gesendet: {cmd}",
        "log_copy": "Kopiere '{src}' nach '{dst}' ...",
        "log_progress": "  ... {n} Dateien kopiert",
        "log_file_error": "  FEHLER beim Kopieren von {path}: {err}",
        "log_copy_done": "Kopieren beendet: {n} Dateien, {err} Fehler.",
        "log_save_on_ok": "Automatisches Speichern wieder aktiv (save-on).",
        "log_save_on_fail": "WARNUNG: save-on konnte nicht gesendet werden! Bitte /save-on manuell in der Server-Konsole ausführen!",
        "log_done": "Backup erfolgreich abgeschlossen.",
        "log_failed": "Backup FEHLGESCHLAGEN: {err}",
        "log_rcon_hint": "Hinweis: Der Server muss laufen und RCON muss in der server.properties aktiviert sein.",
        "log_warning_sent": "Chat-Warnung gesendet: {msg}",
        "log_warning_fail": "Chat-Warnung konnte nicht gesendet werden: {err}",
        "log_timer_started": "Auto-Timer gestartet. Nächstes Backup in 2 Stunden.",
        "log_timer_stopped": "Auto-Timer gestoppt.",
        "log_cfg_saved": "Einstellungen gespeichert.",
        "log_busy": "Es läuft bereits ein Backup.",
        "log_missing": "Bitte zuerst alle Felder ausfüllen (fehlt: {fields}).",
        "log_world_missing": "Welt-Ordner '{w}' wurde im Server-Ordner nicht gefunden (übersprungen).",
        "log_no_world": "Kein Welt-Ordner gefunden - bitte Server-Ordner und Weltnamen prüfen.",
        "log_bad_target": "Der Zielordner darf nicht innerhalb des Server-Ordners liegen.",
        "rcon_auth_fail": "RCON-Anmeldung fehlgeschlagen (falsches Passwort?)",
        "quit_ask": "Backup läuft. Trotzdem beenden?",
    },
}

LANG_NAMES = {"English": "en", "Deutsch": "de"}

# --------------------------------------------------------------------------
# Dark theme
# --------------------------------------------------------------------------
BG = "#0d0d0d"        # window background (near black)
FIELD = "#1c1c1c"     # input fields / log
BTN = "#2a2a2a"       # buttons
BTN_HOVER = "#3a3a3a"
FG = "#ffffff"        # text
BORDER = "#444444"


def apply_dark_theme(root):
    root.configure(bg=BG)
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=BG, foreground=FG, fieldbackground=FIELD, bordercolor=BORDER,
                lightcolor=BG, darkcolor=BG, troughcolor=BG, insertcolor=FG)
    s.configure("TFrame", background=BG)
    s.configure("TLabel", background=BG, foreground=FG)
    s.configure("TLabelframe", background=BG, bordercolor=BORDER)
    s.configure("TLabelframe.Label", background=BG, foreground=FG)
    s.configure("TEntry", fieldbackground=FIELD, foreground=FG, insertcolor=FG)
    s.configure("TButton", background=BTN, foreground=FG, bordercolor=BORDER, padding=5)
    s.map("TButton", background=[("disabled", "#1a1a1a"), ("active", BTN_HOVER)],
          foreground=[("disabled", "#777777")])
    s.configure("TCheckbutton", background=BG, foreground=FG)
    s.map("TCheckbutton", background=[("active", BG)],
          indicatorcolor=[("selected", "#4caf50"), ("!selected", FIELD)])
    s.configure("TCombobox", fieldbackground=FIELD, background=BTN, foreground=FG,
                arrowcolor=FG, bordercolor=BORDER)
    s.map("TCombobox", fieldbackground=[("readonly", FIELD)], foreground=[("readonly", FG)],
          background=[("readonly", BTN)], selectbackground=[("readonly", FIELD)],
          selectforeground=[("readonly", FG)])
    # dropdown list of the combobox
    root.option_add("*TCombobox*Listbox.background", FIELD)
    root.option_add("*TCombobox*Listbox.foreground", FG)
    root.option_add("*TCombobox*Listbox.selectBackground", BTN_HOVER)
    root.option_add("*TCombobox*Listbox.selectForeground", FG)


def dark_titlebar(root):
    """Dark window title bar (Windows 10/11); silently ignored if unsupported."""
    try:
        import ctypes
        root.update()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (new / old id)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), ctypes.sizeof(value))
    except Exception:
        pass


# --------------------------------------------------------------------------
# Minimal RCON client (Source RCON protocol, as used by Minecraft)
# --------------------------------------------------------------------------
class RconError(Exception):
    pass


class RconClient:
    def __init__(self, host, port, password, timeout=60):
        self.host, self.port, self.password, self.timeout = host, int(port), password, timeout
        self.sock = None
        self.req_id = 0

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *exc):
        self.close()

    def connect(self):
        self.sock = socket.create_connection((self.host, self.port), self.timeout)
        self.sock.settimeout(self.timeout)
        self._send(3, self.password)  # 3 = login
        rid, _, _ = self._recv()
        if rid == -1:
            self.close()
            raise RconError("AUTH")

    def close(self):
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    def command(self, cmd):
        self._send(2, cmd)  # 2 = command
        _, _, body = self._recv()
        return body

    def _send(self, ptype, payload):
        self.req_id += 1
        data = struct.pack("<ii", self.req_id, ptype) + payload.encode("utf-8") + b"\x00\x00"
        self.sock.sendall(struct.pack("<i", len(data)) + data)

    def _recv_exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise RconError("Connection closed by server")
            buf += chunk
        return buf

    def _recv(self):
        length = struct.unpack("<i", self._recv_exact(4))[0]
        data = self._recv_exact(length)
        rid, ptype = struct.unpack("<ii", data[:8])
        return rid, ptype, data[8:-2].decode("utf-8", "replace")


# --------------------------------------------------------------------------
# Main application
# --------------------------------------------------------------------------
class BackupApp:
    FIELDS = ["server_dir", "worlds", "rcon_host", "rcon_port", "rcon_pass", "target"]

    def __init__(self, root):
        self.root = root
        apply_dark_theme(root)
        self.cfg = self.load_config()
        self.lang = self.cfg.get("language", "en")
        if self.lang not in TR:
            self.lang = "en"

        self.log_q = queue.Queue()
        self.i18n = []  # (widget, key) pairs for live language switching
        self.backup_running = False
        self.timer_running = False
        self.next_backup = time.time() + BACKUP_INTERVAL
        self.warned10 = False
        self.warned5 = False

        self.vars = {}
        self._save_job = None
        self.auto_var = tk.BooleanVar(value=bool(self.cfg.get("autostart_timer", False)))
        self.build_ui()
        self.apply_language()
        self.auto_var.trace_add("write", self.schedule_save)
        if self.auto_var.get():
            self.root.after(500, self.toggle_timer)  # start the 2 h timer on launch

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(100, self.poll_log)
        self.root.after(1000, self.tick)

    # ---------------- config ----------------
    def load_config(self):
        for path in (CONFIG_FILE, OLD_CONFIG_FILE):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, ValueError):
                continue
        return {}

    def schedule_save(self, *_args):
        """Save shortly after the last change, so nothing is lost on shutdown."""
        if self._save_job is not None:
            self.root.after_cancel(self._save_job)
        self._save_job = self.root.after(800, lambda: self.save_config(quiet=True))

    def save_config(self, quiet=False):
        self._save_job = None
        data = {k: self.vars[k].get() for k in self.FIELDS}
        data["language"] = self.lang
        data["autostart_timer"] = bool(self.auto_var.get())
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            if not quiet:
                self.log(self.t("log_cfg_saved"))
        except OSError as e:
            self.log(f"Config error: {e}")

    # ---------------- translation helpers ----------------
    def t(self, key, **kw):
        text = TR[self.lang].get(key, key)
        return text.format(**kw) if kw else text

    def reg(self, widget, key):
        self.i18n.append((widget, key))
        return widget

    def apply_language(self):
        self.root.title(self.t("title"))
        for widget, key in self.i18n:
            widget.config(text=self.t(key))
        self.update_timer_button()

    def on_language_change(self, _event=None):
        self.lang = LANG_NAMES[self.lang_combo.get()]
        self.apply_language()
        self.save_config(quiet=True)

    # ---------------- UI ----------------
    def build_ui(self):
        pad = {"padx": 6, "pady": 3}
        main = ttk.Frame(self.root, padding=8)
        main.pack(fill="both", expand=True)

        # language switcher
        top = ttk.Frame(main)
        top.pack(fill="x")
        self.reg(ttk.Label(top), "language").pack(side="left")
        self.lang_combo = ttk.Combobox(top, values=list(LANG_NAMES), state="readonly", width=10)
        self.lang_combo.set("Deutsch" if self.lang == "de" else "English")
        self.lang_combo.pack(side="left", padx=6)
        self.lang_combo.bind("<<ComboboxSelected>>", self.on_language_change)

        def make_var(key, default=""):
            self.vars[key] = tk.StringVar(value=str(self.cfg.get(key, default)))
            self.vars[key].trace_add("write", self.schedule_save)  # auto-save on every change
            return self.vars[key]

        def add_row(parent, row, label_key, var_key, default="", secret=False, width=30):
            self.reg(ttk.Label(parent), label_key).grid(row=row, column=0, sticky="w", **pad)
            ttk.Entry(parent, textvariable=make_var(var_key, default), width=width,
                      show="*" if secret else "").grid(row=row, column=1, sticky="we", **pad)

        # Server (local folders)
        srv = self.reg(ttk.LabelFrame(main, padding=6), "server_frame")
        srv.pack(fill="x", pady=4)
        srv.columnconfigure(1, weight=1)
        self.reg(ttk.Label(srv), "server_dir").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(srv, textvariable=make_var("server_dir")).grid(row=0, column=1, sticky="we", **pad)
        self.reg(ttk.Button(srv, command=self.browse_server), "browse").grid(row=0, column=2, **pad)
        self.reg(ttk.Label(srv), "worlds").grid(row=1, column=0, sticky="w", **pad)
        ttk.Entry(srv, textvariable=make_var("worlds", "world, world_nether, world_the_end")
                  ).grid(row=1, column=1, columnspan=2, sticky="we", **pad)

        # RCON
        rcon = self.reg(ttk.LabelFrame(main, padding=6), "rcon_frame")
        rcon.pack(fill="x", pady=4)
        rcon.columnconfigure(1, weight=1)
        add_row(rcon, 0, "rcon_host", "rcon_host", "127.0.0.1")
        add_row(rcon, 1, "rcon_port", "rcon_port", "25575")
        add_row(rcon, 2, "rcon_password", "rcon_pass", secret=True)

        # target folder
        tgt = self.reg(ttk.LabelFrame(main, padding=6), "target_frame")
        tgt.pack(fill="x", pady=4)
        tgt.columnconfigure(1, weight=1)
        self.reg(ttk.Label(tgt), "target").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(tgt, textvariable=make_var("target")).grid(row=0, column=1, sticky="we", **pad)
        self.reg(ttk.Button(tgt, command=self.browse_target), "browse").grid(row=0, column=2, **pad)

        # control
        ctl = self.reg(ttk.LabelFrame(main, padding=6), "control_frame")
        ctl.pack(fill="x", pady=4)
        self.countdown_label = ttk.Label(ctl, font=("Segoe UI", 14, "bold"))
        self.countdown_label.pack(pady=4)
        btns = ttk.Frame(ctl)
        btns.pack()
        self.start_btn = self.reg(ttk.Button(btns, command=lambda: self.start_backup(auto=False)), "start_now")
        self.start_btn.pack(side="left", padx=4)
        self.timer_btn = ttk.Button(btns, command=self.toggle_timer)
        self.timer_btn.pack(side="left", padx=4)
        self.reg(ttk.Button(btns, command=lambda: self.save_config()), "save_settings").pack(side="left", padx=4)
        self.reg(ttk.Checkbutton(ctl, variable=self.auto_var), "autostart_timer").pack(pady=(6, 0))

        # log
        logf = self.reg(ttk.LabelFrame(main, padding=6), "log_frame")
        logf.pack(fill="both", expand=True, pady=4)
        self.log_box = scrolledtext.ScrolledText(logf, height=14, width=80, state="disabled", wrap="word",
                                                 bg=FIELD, fg=FG, insertbackground=FG, relief="flat",
                                                 highlightthickness=1, highlightbackground=BORDER)
        self.log_box.pack(fill="both", expand=True)

    def browse_server(self):
        folder = filedialog.askdirectory()
        if folder:
            self.vars["server_dir"].set(os.path.normpath(folder))

    def browse_target(self):
        folder = filedialog.askdirectory()
        if folder:
            self.vars["target"].set(os.path.normpath(folder))

    # ---------------- logging ----------------
    def log(self, msg):
        """Thread-safe: may be called from any thread."""
        stamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_q.put(f"[{stamp}] {msg}")

    def poll_log(self):
        try:
            while True:
                line = self.log_q.get_nowait()
                self.log_box.config(state="normal")
                self.log_box.insert("end", line + "\n")
                self.log_box.see("end")
                self.log_box.config(state="disabled")
        except queue.Empty:
            pass
        self.root.after(100, self.poll_log)

    # ---------------- timer ----------------
    def update_timer_button(self):
        self.timer_btn.config(text=self.t("timer_stop" if self.timer_running else "timer_start"))

    def reset_timer(self):
        self.next_backup = time.time() + BACKUP_INTERVAL
        self.warned10 = False
        self.warned5 = False

    def toggle_timer(self):
        if self.timer_running:
            self.timer_running = False
            self.log(self.t("log_timer_stopped"))
        else:
            self.timer_running = True
            self.reset_timer()
            self.log(self.t("log_timer_started"))
        self.update_timer_button()

    def tick(self):
        if self.backup_running:
            self.countdown_label.config(text=self.t("backup_running"))
            self.start_btn.state(["disabled"])
        else:
            self.start_btn.state(["!disabled"])
            if self.timer_running:
                remaining = max(0, int(self.next_backup - time.time()))
                h, rem = divmod(remaining, 3600)
                m, s = divmod(rem, 60)
                self.countdown_label.config(text=self.t("next_backup", t=f"{h:02d}:{m:02d}:{s:02d}"))

                if remaining <= 600 and not self.warned10:
                    self.warned10 = True
                    if remaining > 300:
                        self.send_warning("chat_10")
                if remaining <= 300 and not self.warned5:
                    self.warned5 = True
                    if remaining > 0:
                        self.send_warning("chat_5")
                if remaining <= 0:
                    self.start_backup(auto=True)
            else:
                self.countdown_label.config(text=self.t("timer_off"))
        self.root.after(1000, self.tick)

    # ---------------- RCON helpers ----------------
    def get_cfg(self):
        return {k: self.vars[k].get().strip() for k in self.FIELDS}

    def rcon_open(self, cfg):
        self.log(self.t("log_rcon_connect", host=cfg["rcon_host"], port=cfg["rcon_port"]))
        try:
            client = RconClient(cfg["rcon_host"], int(cfg["rcon_port"]), cfg["rcon_pass"])
            client.connect()
        except RconError as e:
            if str(e) == "AUTH":
                raise RuntimeError(self.t("rcon_auth_fail"))
            raise
        self.log(self.t("log_rcon_ok"))
        return client

    def rcon_cmd(self, client, cmd):
        client.command(cmd)
        self.log(self.t("log_rcon_cmd", cmd="/" + cmd))

    def send_warning(self, msg_key):
        cfg = self.get_cfg()
        msg = self.t(msg_key)

        def worker():
            try:
                with RconClient(cfg["rcon_host"], int(cfg["rcon_port"]), cfg["rcon_pass"]) as c:
                    c.command("say " + msg)
                self.log(self.t("log_warning_sent", msg=msg))
            except Exception as e:
                self.log(self.t("log_warning_fail", err=str(e)))

        threading.Thread(target=worker, daemon=True).start()

    # ---------------- backup ----------------
    def start_backup(self, auto=False):
        if self.backup_running:
            self.log(self.t("log_busy"))
            return
        cfg = self.get_cfg()
        missing = [k for k in self.FIELDS if not cfg[k]]
        if missing:
            self.log(self.t("log_missing", fields=", ".join(missing)))
            if auto:
                self.reset_timer()
            return
        self.save_config(quiet=True)
        self.backup_running = True
        self.log(self.t("log_start_auto" if auto else "log_start_manual"))
        threading.Thread(target=self.backup_worker, args=(cfg,), daemon=True).start()

    def backup_worker(self, cfg):
        save_off_sent = False
        success = False
        try:
            # Safety: the target must not be inside the server folder
            srv = os.path.normcase(os.path.abspath(cfg["server_dir"]))
            tgt = os.path.normcase(os.path.abspath(cfg["target"]))
            if tgt == srv or tgt.startswith(srv + os.sep):
                raise RuntimeError(self.t("log_bad_target"))

            # 1) RCON: announce + save
            client = self.rcon_open(cfg)
            try:
                self.rcon_cmd(client, "say " + self.t("chat_progress"))
                self.rcon_cmd(client, "save-all")
                time.sleep(3)  # give the server a moment to finish flushing
                self.rcon_cmd(client, "save-off")
                save_off_sent = True
            finally:
                client.close()

            # 2) copy the world folder(s)
            stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            dest_root = os.path.join(cfg["target"], f"Backup_{stamp}")
            os.makedirs(dest_root, exist_ok=True)

            counter = {"files": 0, "errors": 0}
            found = 0
            for name in [w.strip() for w in cfg["worlds"].split(",") if w.strip()]:
                src = os.path.join(cfg["server_dir"], name)
                if not os.path.isdir(src):
                    self.log(self.t("log_world_missing", w=name))
                    continue
                found += 1
                dst = os.path.join(dest_root, name)
                self.log(self.t("log_copy", src=src, dst=dst))
                self.copy_tree(src, dst, counter)

            if found == 0:
                raise RuntimeError(self.t("log_no_world"))

            self.log(self.t("log_copy_done", n=counter["files"], err=counter["errors"]))
            success = counter["errors"] == 0
            if not success:
                raise RuntimeError(self.t("log_copy_done", n=counter["files"], err=counter["errors"]))

        except Exception as e:
            self.log(self.t("log_failed", err=str(e)))
            if not save_off_sent:
                self.log(self.t("log_rcon_hint"))
        finally:
            # 3) ALWAYS try to re-enable saving, even after errors
            if save_off_sent:
                self.finish_rcon(cfg, success)
            if success:
                self.log(self.t("log_done"))
            self.reset_timer()
            self.backup_running = False

    def finish_rcon(self, cfg, success):
        for _ in range(3):
            try:
                client = self.rcon_open(cfg)
                try:
                    self.rcon_cmd(client, "save-on")
                    self.log(self.t("log_save_on_ok"))
                    if success:
                        self.rcon_cmd(client, "say " + self.t("chat_done"))
                finally:
                    client.close()
                return
            except Exception as e:
                self.log(f"RCON: {e}")
                time.sleep(3)
        self.log(self.t("log_save_on_fail"))

    def copy_tree(self, src, dst, counter):
        for root, _dirs, files in os.walk(src):
            rel = os.path.relpath(root, src)
            target_dir = dst if rel == "." else os.path.join(dst, rel)
            os.makedirs(target_dir, exist_ok=True)
            for fname in files:
                if fname == "session.lock":  # locked by the running server, not needed
                    continue
                s = os.path.join(root, fname)
                d = os.path.join(target_dir, fname)
                try:
                    shutil.copyfile(s, d)
                    counter["files"] += 1
                    if counter["files"] % 100 == 0:
                        self.log(self.t("log_progress", n=counter["files"]))
                except Exception as e:
                    counter["errors"] += 1
                    self.log(self.t("log_file_error", path=s, err=str(e)))

    # ---------------- shutdown ----------------
    def on_close(self):
        if self.backup_running:
            if not messagebox.askyesno(self.t("title"), self.t("quit_ask")):
                return
        self.save_config(quiet=True)
        self.root.destroy()


def main():
    root = tk.Tk()
    BackupApp(root)
    root.minsize(640, 620)
    dark_titlebar(root)
    root.mainloop()


if __name__ == "__main__":
    main()
