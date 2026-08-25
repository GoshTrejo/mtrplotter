"""
Dialogs
"""

from __future__ import annotations

from tkinter import simpledialog, ttk, messagebox
from typing import Any, Dict

from .config import COLORS, DEFAULT_PROBE_INTERVAL, DEFAULT_PING_TIMEOUT


class SettingsDialog(simpledialog.Dialog):
    def __init__(self, parent: Any, title: str, current: Dict[str, float]) -> None:
        self.probe_interval: float = current.get("probe_interval", DEFAULT_PROBE_INTERVAL)
        self.ping_timeout: float = current.get("ping_timeout", DEFAULT_PING_TIMEOUT)
        super().__init__(parent, title=title)

    def body(self, frame: Any) -> Any:
        frame.configure(bg=COLORS["bg_secondary"])

        ttk.Label(
            frame,
            text="Probe interval (sec):",
            foreground=COLORS["text_primary"],
            background=COLORS["bg_secondary"],
        ).grid(row=0, column=0, sticky="w", pady=6)

        self.e1 = ttk.Entry(frame, width=10)
        self.e1.insert(0, str(self.probe_interval))
        self.e1.grid(row=0, column=1, padx=8)

        ttk.Label(
            frame,
            text="Ping timeout (sec):",
            foreground=COLORS["text_primary"],
            background=COLORS["bg_secondary"],
        ).grid(row=1, column=0, sticky="w", pady=6)

        self.e2 = ttk.Entry(frame, width=10)
        self.e2.insert(0, str(self.ping_timeout))
        self.e2.grid(row=1, column=1, padx=8)

        return self.e1

    def apply(self) -> None:
        try:
            self.probe_interval = float(self.e1.get())
            self.ping_timeout = float(self.e2.get())
        except ValueError:
            messagebox.showerror("Error", "Invalid numeric values")
