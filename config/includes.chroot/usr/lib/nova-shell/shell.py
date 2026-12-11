#!/usr/bin/python3
"""Nova Shell's lightweight panel and searchable application launcher."""

from __future__ import annotations

import configparser
import os
import re
import shlex
import shutil
import subprocess
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

BG = "#161b26"
PANEL = "#202838"
ACCENT = "#8ab4f8"
TEXT = "#eef2f8"
MUTED = "#aab6c8"


def desktop_files() -> list[Path]:
    roots = [
        Path.home() / ".local/share/applications",
        Path("/usr/share/applications"),
    ]
    return sorted(
        (path for root in roots if root.is_dir() for path in root.glob("*.desktop")),
        key=lambda path: path.name.lower(),
    )


def read_applications() -> list[tuple[str, Path]]:
    apps: list[tuple[str, Path]] = []
    seen: set[str] = set()
    for path in desktop_files():
        parser = configparser.ConfigParser(interpolation=None, strict=False)
        try:
            parser.read(path, encoding="utf-8")
            entry = parser["Desktop Entry"]
            app_id = path.name
            if app_id in seen:
                continue
            seen.add(app_id)
            if entry.getboolean("Hidden", fallback=False):
                continue
            if entry.getboolean("NoDisplay", fallback=False):
                continue
            name = entry.get("Name", "").strip()
            if not name or not entry.get("Exec", "").strip():
                continue
        except (OSError, KeyError, configparser.Error, ValueError):
            continue
        apps.append((name, path))
    return sorted(apps, key=lambda item: item[0].casefold())


def launch_desktop_file(path: Path) -> None:
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.read(path, encoding="utf-8")
    entry = parser["Desktop Entry"]
    command = entry.get("Exec", "").strip()
    if not command:
        raise ValueError(f"No launch command in {path.name}")

    args = shlex.split(command)
    cleaned: list[str] = []
    for arg in args:
        if arg in {"%f", "%F", "%u", "%U", "%i", "%c", "%k"}:
            continue
        cleaned.append(re.sub(r"%(?:[fFuUdDnNickvm]|%)", "", arg))
    if not cleaned:
        raise ValueError(f"Empty launch command in {path.name}")

    if entry.getboolean("Terminal", fallback=False):
        terminal = shutil.which("xfce4-terminal") or shutil.which("x-terminal-emulator")
        if not terminal:
            raise RuntimeError("No terminal emulator is installed")
        cleaned = [terminal, "--", *cleaned]
    subprocess.Popen(cleaned, start_new_session=True)


class NovaShell:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Nova Shell")
        self.root.configure(bg=PANEL)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.geometry(f"{self.root.winfo_screenwidth()}x42+0+0")
        self.launcher: tk.Toplevel | None = None
        self.apps = read_applications()

        self._button("Nova", self.toggle_launcher, side=tk.LEFT, accent=True)
        self._button("Settings", self.open_settings, side=tk.LEFT)
        self.status = tk.Label(
            self.root, text="", bg=PANEL, fg=MUTED, font=("Sans", 10), padx=14
        )
        self.status.pack(side=tk.RIGHT)
        self._button("Power", self.show_power_menu, side=tk.RIGHT)
        self._button("Files", lambda: self.launch_named("thunar"), side=tk.RIGHT)
        self._button("Terminal", lambda: self.launch_named("xfce4-terminal"), side=tk.RIGHT)

        self.root.bind("<Escape>", lambda _event: self.close_launcher())
        self.update_status()

    def _button(
        self,
        label: str,
        callback,
        *,
        side: str,
        accent: bool = False,
    ) -> None:
        tk.Button(
            self.root,
            text=label,
            command=callback,
            bg=ACCENT if accent else PANEL,
            fg=BG if accent else TEXT,
            activebackground=ACCENT,
            activeforeground=BG,
            relief=tk.FLAT,
            borderwidth=0,
            padx=14,
            font=("Sans", 10, "bold" if accent else "normal"),
            takefocus=False,
        ).pack(side=side, fill=tk.Y)

    def update_status(self) -> None:
        now = datetime.now().strftime("%a %d %b  %H:%M")
        memory = ""
        try:
            values = {}
            for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
                key, value = line.split(":", 1)
                values[key] = int(value.strip().split()[0])
            total = values["MemTotal"]
            available = values["MemAvailable"]
            memory = f"  RAM {(total - available) / 1024:.0f}/{total / 1024:.0f} MB"
        except (OSError, KeyError, ValueError, IndexError):
            pass
        self.status.configure(text=f"{now}{memory}")
        self.root.after(15000, self.update_status)

    def toggle_launcher(self) -> None:
        if self.launcher and self.launcher.winfo_exists():
            self.close_launcher()
            return
        self.open_launcher()

    def open_launcher(self) -> None:
        self.launcher = tk.Toplevel(self.root)
        self.launcher.title("Nova applications")
        self.launcher.configure(bg=BG)
        self.launcher.attributes("-topmost", True)
        width = min(620, self.root.winfo_screenwidth() - 32)
        height = min(570, self.root.winfo_screenheight() - 80)
        x = 16
        y = 52
        self.launcher.geometry(f"{width}x{height}+{x}+{y}")
        self.launcher.protocol("WM_DELETE_WINDOW", self.close_launcher)

        tk.Label(
            self.launcher,
            text="Applications",
            bg=BG,
            fg=TEXT,
            font=("Sans", 19, "bold"),
            anchor="w",
            padx=18,
            pady=16,
        ).pack(fill=tk.X)
        query = tk.StringVar()
        search = tk.Entry(
            self.launcher,
            textvariable=query,
            bg=PANEL,
            fg=TEXT,
            insertbackground=TEXT,
            relief=tk.FLAT,
            font=("Sans", 12),
        )
        search.pack(fill=tk.X, padx=18, pady=(0, 12), ipady=9)

        list_frame = tk.Frame(self.launcher, bg=BG)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 14))
        canvas = tk.Canvas(list_frame, bg=BG, highlightthickness=0)
        scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL, command=canvas.yview)
        content = tk.Frame(canvas, bg=BG)
        window = canvas.create_window((0, 0), window=content, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        content.bind(
            "<Configure>",
            lambda _event: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(window, width=event.width),
        )

        def render(*_args) -> None:
            for child in content.winfo_children():
                child.destroy()
            term = query.get().casefold().strip()
            matches = [(name, path) for name, path in self.apps if term in name.casefold()]
            for index, (name, path) in enumerate(matches):
                button = tk.Button(
                    content,
                    text=name,
                    anchor="w",
                    command=lambda app=path: self.launch_app(app),
                    bg=PANEL,
                    fg=TEXT,
                    activebackground=ACCENT,
                    activeforeground=BG,
                    relief=tk.FLAT,
                    padx=14,
                    pady=10,
                    font=("Sans", 11),
                )
                button.grid(
                    row=index // 2,
                    column=index % 2,
                    sticky="ew",
                    padx=5,
                    pady=4,
                )
            content.grid_columnconfigure(0, weight=1, uniform="apps")
            content.grid_columnconfigure(1, weight=1, uniform="apps")
            if not matches:
                tk.Label(
                    content,
                    text="No matching applications",
                    bg=BG,
                    fg=MUTED,
                    pady=18,
                ).grid(row=0, column=0, columnspan=2)

        query.trace_add("write", render)
        render()
        search.focus_set()

    def close_launcher(self) -> None:
        if self.launcher and self.launcher.winfo_exists():
            self.launcher.destroy()
        self.launcher = None

    def launch_app(self, path: Path) -> None:
        try:
            launch_desktop_file(path)
        except (OSError, ValueError, RuntimeError, configparser.Error) as error:
            messagebox.showerror("Could not start application", str(error), parent=self.root)
            return
        self.close_launcher()

    def launch_named(self, executable: str) -> None:
        path = shutil.which(executable)
        if not path:
            messagebox.showerror(
                "Application unavailable",
                f"{executable} is not installed.",
                parent=self.root,
            )
            return
        try:
            subprocess.Popen([path], start_new_session=True)
        except OSError as error:
            messagebox.showerror("Could not start application", str(error), parent=self.root)

    def open_settings(self) -> None:
        self.launch_named("lxappearance")

    def show_power_menu(self) -> None:
        menu = tk.Menu(
            self.root,
            tearoff=False,
            bg=PANEL,
            fg=TEXT,
            activebackground=ACCENT,
            activeforeground=BG,
        )
        menu.add_command(label="Log out", command=self.logout)
        menu.add_separator()
        menu.add_command(label="Suspend", command=lambda: self.run_power_action("suspend"))
        menu.add_command(label="Restart", command=lambda: self.run_power_action("reboot"))
        menu.add_command(label="Shut down", command=lambda: self.run_power_action("poweroff"))
        menu.tk_popup(self.root.winfo_pointerx(), 42)

    def run_power_action(self, action: str) -> None:
        if action in {"reboot", "poweroff"} and not messagebox.askyesno(
            "Confirm", f"{action.capitalize()} this computer?", parent=self.root
        ):
            return
        try:
            subprocess.Popen(["systemctl", action], start_new_session=True)
        except OSError as error:
            messagebox.showerror("Power action failed", str(error), parent=self.root)

    def logout(self) -> None:
        try:
            subprocess.Popen(["openbox", "--exit"], start_new_session=True)
        except OSError as error:
            messagebox.showerror("Could not log out", str(error), parent=self.root)

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    NovaShell().run()
