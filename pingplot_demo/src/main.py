"""
Main GUI application
"""

import tkinter as tk
from tkinter import ttk, simpledialog, messagebox, filedialog
import math
import csv
import time

from .config import (
    COLORS,
    DEFAULT_PROBE_INTERVAL,
    DEFAULT_PING_TIMEOUT,
    GOOD_RTT_MS,
    REGULAR_RTT_MS,
    GOOD_LOSS_PCT,
    REGULAR_LOSS_PCT,
)
from .worker import HostWorker
from .dialogs import SettingsDialog

# Matplotlib (optional)
try:
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
    MATPLOTLIB_AVAILABLE = True
except Exception:
    MATPLOTLIB_AVAILABLE = False


class PingPlotterGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("PingPlotter Hybrid • Alienware Edition")
        self.root.configure(bg=COLORS["bg_primary"])
        self.root.geometry("1480x920")
        self.root.minsize(1200, 780)

        self.setup_styles()

        self.workers: dict[str, HostWorker] = {}
        self.selected_host = None
        self.selected_hop = None
        self.global_intervals = {
            "probe_interval": DEFAULT_PROBE_INTERVAL,
            "ping_timeout": DEFAULT_PING_TIMEOUT,
        }

        self.build_ui()
        self.root.after(800, self.gui_loop)

    # ------------------------------------------------------------------ UI
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("Dark.TFrame", background=COLORS["bg_primary"])
        style.configure("Card.TFrame", background=COLORS["bg_card"])
        style.configure(
            "Header.TLabel",
            background=COLORS["bg_secondary"],
            foreground=COLORS["accent_primary"],
            font=("Segoe UI", 11, "bold"),
        )
        style.configure(
            "Status.TLabel",
            background=COLORS["bg_secondary"],
            foreground=COLORS["accent_primary"],
        )
        style.configure(
            "Treeview",
            background=COLORS["bg_tertiary"],
            foreground=COLORS["text_primary"],
            fieldbackground=COLORS["bg_tertiary"],
            rowheight=24,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background=COLORS["bg_secondary"],
            foreground=COLORS["accent_primary"],
            font=("Segoe UI", 9, "bold"),
        )
        style.map(
            "Treeview",
            background=[("selected", COLORS["accent_primary"])],
            foreground=[("selected", COLORS["bg_primary"])],
        )

    def build_ui(self):
        main = ttk.Frame(self.root, style="Dark.TFrame")
        main.pack(fill="both", expand=True, padx=4, pady=4)

        # Header
        header = ttk.Frame(main, style="Card.TFrame")
        header.pack(fill="x", pady=(0, 4))
        ttk.Label(
            header,
            text="  PINGPLOTTER HYBRID MONITOR",
            style="Header.TLabel",
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left", padx=12, pady=10)
        ttk.Label(header, text="HYBRID MODE (Direct Ping)", style="Status.TLabel").pack(
            side="right", padx=14
        )

        # Split panels
        paned = ttk.PanedWindow(main, orient="horizontal")
        paned.pack(fill="both", expand=True)

        left = ttk.Frame(paned, style="Card.TFrame", width=300)
        right = ttk.Frame(paned, style="Card.TFrame")
        paned.add(left, weight=1)
        paned.add(right, weight=4)

        self._build_left_panel(left)
        self._build_right_panel(right)

    def _build_left_panel(self, parent):
        ttk.Label(parent, text="TARGETS", style="Header.TLabel").pack(
            anchor="w", padx=12, pady=(12, 6)
        )

        list_frame = ttk.Frame(parent, style="Card.TFrame")
        list_frame.pack(fill="both", expand=True, padx=10, pady=4)

        self.host_list = tk.Listbox(
            list_frame,
            bg=COLORS["bg_tertiary"],
            fg=COLORS["text_primary"],
            selectbackground=COLORS["accent_primary"],
            selectforeground=COLORS["bg_primary"],
            borderwidth=0,
            highlightthickness=0,
            font=("Segoe UI", 10),
        )
        sb = ttk.Scrollbar(list_frame, orient="vertical", command=self.host_list.yview)
        self.host_list.configure(yscrollcommand=sb.set)
        self.host_list.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.host_list.bind("<<ListboxSelect>>", self.on_host_select)

        btn_frame = ttk.Frame(parent, style="Card.TFrame")
        btn_frame.pack(fill="x", padx=10, pady=10)
        ttk.Button(btn_frame, text="Add Host", command=self.add_host).pack(
            side="left", padx=2
        )
        ttk.Button(btn_frame, text="Remove", command=self.remove_host).pack(
            side="left", padx=2
        )
        ttk.Button(btn_frame, text="Settings", command=self.show_settings).pack(
            side="right", padx=2
        )

    def _build_right_panel(self, parent):
        # Controls
        ctrl = ttk.Frame(parent, style="Card.TFrame")
        ctrl.pack(fill="x", padx=10, pady=8)

        self.pause_btn = ttk.Button(
            ctrl, text="Pause", command=self.toggle_pause, state="disabled"
        )
        self.pause_btn.pack(side="left", padx=3)

        self.refresh_btn = ttk.Button(
            ctrl, text="Force Rediscover", command=self.refresh_route, state="disabled"
        )
        self.refresh_btn.pack(side="left", padx=3)

        ttk.Button(ctrl, text="Intervals", command=self.configure_intervals).pack(
            side="left", padx=3
        )
        ttk.Button(ctrl, text="Export CSV", command=self.export_csv).pack(
            side="left", padx=3
        )
        ttk.Button(ctrl, text="Save Graph", command=self.save_graph).pack(
            side="left", padx=3
        )

        self.host_info = ttk.Label(
            ctrl, text="No target selected", style="Header.TLabel"
        )
        self.host_info.pack(side="right", padx=8)

        # Treeview
        tree_frame = ttk.Frame(parent, style="Card.TFrame")
        tree_frame.pack(fill="both", expand=True, padx=10, pady=4)

        cols = ("hop", "ip", "loss", "curr", "min", "avg", "max", "jitter", "sent", "status")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=12)

        widths = [45, 150, 65, 70, 65, 65, 65, 65, 55, 100]
        headers = [
            "Hop", "IP Address", "Loss %", "Current", "Min", "Avg",
            "Max", "Jitter", "Sent", "Status",
        ]
        for c, w, h in zip(cols, widths, headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center")

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_hop_select)

        self.tree.tag_configure("good", background="#0d3d2e")
        self.tree.tag_configure("regular", background="#3d3a0d")
        self.tree.tag_configure("bad", background="#3d0d0d")
        self.tree.tag_configure(
            "no_response",
            background=COLORS["bg_tertiary"],
            foreground=COLORS["text_muted"],
        )

        # Graph
        if MATPLOTLIB_AVAILABLE:
            graph_frame = ttk.Frame(parent, style="Card.TFrame")
            graph_frame.pack(fill="x", padx=10, pady=6)

            self.fig, self.ax = plt.subplots(
                figsize=(11, 3.2), facecolor=COLORS["bg_card"]
            )
            self.canvas = FigureCanvasTkAgg(self.fig, master=graph_frame)
            self.canvas.get_tk_widget().pack(fill="x", expand=True)

            toolbar_frame = ttk.Frame(graph_frame)
            toolbar_frame.pack(fill="x")
            self.toolbar = NavigationToolbar2Tk(self.canvas, toolbar_frame)
            self.toolbar.update()

            self.fig.patch.set_facecolor(COLORS["bg_card"])
            self.ax.set_facecolor(COLORS["bg_tertiary"])
            self.ax.tick_params(colors=COLORS["text_secondary"])
            self.ax.grid(True, color=COLORS["grid"], alpha=0.35)
            for spine in self.ax.spines.values():
                spine.set_color(COLORS["accent_primary"])
        else:
            ttk.Label(parent, text="Matplotlib not available").pack()

        # Status bar
        status = ttk.Frame(parent, style="Card.TFrame")
        status.pack(fill="x", padx=10, pady=(4, 8))
        self.status_var = tk.StringVar(
            value="Ready – Hybrid mode (Direct Ping to hops)"
        )
        ttk.Label(
            status, textvariable=self.status_var, style="Status.TLabel"
        ).pack(anchor="w", padx=10, pady=6)

    # ------------------------------------------------------------------ Actions
    def add_host(self):
        host = simpledialog.askstring("Add Target", "IP or hostname:")
        if not host:
            return
        host = host.strip()
        if host in self.workers:
            messagebox.showinfo("Info", "Target already exists")
            return

        worker = HostWorker(
            host,
            self.worker_update,
            self.worker_state_changed,
            self.global_intervals["probe_interval"],
            self.global_intervals["ping_timeout"],
        )
        self.workers[host] = worker
        self.host_list.insert("end", host)
        worker.start()
        self.status_var.set(f"Started monitoring {host}")
        self.host_list.selection_clear(0, "end")
        self.host_list.selection_set("end")
        self.host_list.event_generate("<<ListboxSelect>>")

    def remove_host(self):
        sel = self.host_list.curselection()
        if not sel:
            return
        host = self.host_list.get(sel[0])
        w = self.workers.pop(host, None)
        if w:
            w.stop()
        self.host_list.delete(sel[0])
        if self.selected_host == host:
            self.selected_host = None
            self.selected_hop = None
            self.clear_view()
        self.status_var.set(f"Removed {host}")

    def show_settings(self):
        dlg = SettingsDialog(self.root, "Global Settings", self.global_intervals)
        if hasattr(dlg, "probe_interval"):
            self.global_intervals["probe_interval"] = dlg.probe_interval
            self.global_intervals["ping_timeout"] = dlg.ping_timeout
            self.status_var.set("Settings updated")

    def configure_intervals(self):
        if not self.selected_host:
            messagebox.showinfo("Info", "Select a target first")
            return
        w = self.workers.get(self.selected_host)
        if not w:
            return
        current = {
            "probe_interval": w.probe_interval,
            "ping_timeout": w.ping_timeout,
        }
        dlg = SettingsDialog(self.root, f"Intervals – {self.selected_host}", current)
        if hasattr(dlg, "probe_interval"):
            w.update_intervals(dlg.probe_interval, dlg.ping_timeout)
            self.status_var.set(f"Intervals updated for {self.selected_host}")

    def on_host_select(self, event):
        sel = self.host_list.curselection()
        if not sel:
            return
        host = self.host_list.get(sel[0])
        self.selected_host = host
        self.pause_btn.config(state="normal")
        self.refresh_btn.config(state="normal")
        self.clear_view()
        w = self.workers.get(host)
        if w:
            self.pause_btn.config(text="Resume" if w.is_paused() else "Pause")
            self.host_info.config(
                text=f"Monitoring: {host}  |  Interval: {w.probe_interval}s"
            )
            self.update_tree(host)

    def toggle_pause(self):
        if not self.selected_host:
            return
        w = self.workers.get(self.selected_host)
        if not w:
            return
        if w.is_paused():
            w.resume()
            self.pause_btn.config(text="Pause")
            self.status_var.set(f"Resumed {self.selected_host}")
        else:
            w.pause()
            self.pause_btn.config(text="Resume")
            self.status_var.set(f"Paused {self.selected_host}")

    def refresh_route(self):
        if not self.selected_host:
            return
        host = self.selected_host
        w = self.workers.get(host)
        if not w:
            return
        intervals = {
            "probe_interval": w.probe_interval,
            "ping_timeout": w.ping_timeout,
        }
        w.stop()
        time.sleep(0.5)
        new_w = HostWorker(
            host,
            self.worker_update,
            self.worker_state_changed,
            intervals["probe_interval"],
            intervals["ping_timeout"],
        )
        self.workers[host] = new_w
        new_w.start()
        self.status_var.set(f"Force rediscovering {host}")

    def clear_view(self):
        self.tree.delete(*self.tree.get_children())
        if MATPLOTLIB_AVAILABLE:
            self.ax.clear()
            self.canvas.draw_idle()

    def on_hop_select(self, event):
        if not self.selected_host:
            return
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0], "values")
        ip = vals[1]
        if ip and not ip.startswith("Hop_"):
            self.selected_hop = ip
            self.draw_plot(self.selected_host, ip)

    # ------------------------------------------------------------------ Updates
    def worker_update(self, host, msg=None):
        if msg:
            self.root.after(5, lambda: self.status_var.set(msg))
        self.root.after(5, lambda: self.update_tree(host))

    def worker_state_changed(self, host, running):
        self.root.after(5, lambda: self.status_var.set(f"{host} → running={running}"))

    def update_tree(self, host):
        if host != self.selected_host:
            return
        w = self.workers.get(host)
        if not w or not w.hops:
            return

        existing = {
            self.tree.item(i)["values"][1]: i for i in self.tree.get_children()
        }

        for hop in w.hops:
            loss = hop.loss_percent()
            cur = hop.current()
            mn = hop.stats_min()
            mx = hop.stats_max()
            avg = hop.stats_avg()
            jit = hop.stats_jitter()

            if "No_Response" in hop.ip:
                status = "NO RESPONSE"
                tag = "no_response"
            elif hop.is_destination:
                status = "DESTINATION"
                tag = self._get_tag(loss, cur)
            else:
                status = "HOP"
                tag = self._get_tag(loss, cur)

            def fmt(v, current=False):
                if v is None or (isinstance(v, float) and math.isnan(v)):
                    return "●" if current else "—"
                return f"{v:.1f}"

            row = (
                str(hop.hop_number),
                hop.ip,
                f"{loss:.1f}%",
                fmt(cur, True),
                fmt(mn),
                fmt(avg),
                fmt(mx),
                fmt(jit),
                str(hop.sent),
                status,
            )

            if hop.ip in existing:
                self.tree.item(existing[hop.ip], values=row, tags=(tag,))
            else:
                self.tree.insert("", "end", values=row, tags=(tag,))

        if self.selected_hop:
            self.draw_plot(host, self.selected_hop)

    def _get_tag(self, loss, rtt):
        if loss >= REGULAR_LOSS_PCT or (rtt is not None and rtt > REGULAR_RTT_MS):
            return "bad"
        if loss >= GOOD_LOSS_PCT or (rtt is not None and rtt > GOOD_RTT_MS):
            return "regular"
        return "good"

    def draw_plot(self, host, ip):
        if not MATPLOTLIB_AVAILABLE:
            return
        w = self.workers.get(host)
        if not w:
            return
        hop = next((h for h in w.hops if h.ip == ip), None)
        if not hop:
            return

        data = hop.recent_for_plot()
        xs = list(hop.timestamps)

        if not data or not xs or len(data) != len(xs):
            self.ax.clear()
            self.canvas.draw_idle()
            return

        self.ax.clear()
        valid = [v for v in data if not math.isnan(v)]
        max_y = max(120, max(valid) * 1.3 + 15) if valid else 150

        self.ax.axhspan(0, GOOD_RTT_MS, facecolor=COLORS["good"], alpha=0.12)
        self.ax.axhspan(GOOD_RTT_MS, REGULAR_RTT_MS, facecolor=COLORS["warning"], alpha=0.12)
        self.ax.axhspan(REGULAR_RTT_MS, max_y, facecolor=COLORS["error"], alpha=0.12)

        self.ax.plot(
            xs,
            data,
            color=COLORS["accent_primary"],
            lw=1.8,
            marker="o",
            markersize=3.5,
            markerfacecolor=COLORS["accent_primary"],
            markeredgecolor=COLORS["bg_primary"],
            zorder=3,
        )

        loss_x = [xs[i] for i, v in enumerate(data) if math.isnan(v)]
        if loss_x:
            self.ax.vlines(
                loss_x, 0, max_y, colors=COLORS["error"], lw=1.6, alpha=0.7, zorder=2
            )

        status = "DESTINATION" if hop.is_destination else f"HOP {hop.hop_number}"
        self.ax.set_title(
            f"{host}  →  {ip}   [{status}]",
            color=COLORS["accent_primary"],
            fontsize=11,
            fontweight="bold",
            pad=8,
        )
        self.ax.set_ylabel("Latency (ms)", color=COLORS["text_secondary"])
        self.ax.set_xlabel("Time", color=COLORS["text_secondary"])
        self.ax.set_ylim(0, max_y)
        self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
        self.ax.tick_params(colors=COLORS["text_secondary"])
        self.ax.grid(True, color=COLORS["grid"], alpha=0.35, linestyle="--")

        for spine in self.ax.spines.values():
            spine.set_color(COLORS["accent_primary"])
            spine.set_linewidth(1.4)

        self.fig.tight_layout()
        self.fig.autofmt_xdate()
        self.canvas.draw_idle()

    # ------------------------------------------------------------------ Export
    def export_csv(self):
        if not self.selected_host:
            messagebox.showinfo("Info", "Select a target first")
            return
        w = self.workers.get(self.selected_host)
        if not w or not w.hops:
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile=f"{self.selected_host}_hybrid.csv",
        )
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(
                    [
                        "Hop", "IP", "Loss%", "Current", "Min", "Avg",
                        "Max", "Jitter", "Sent", "Status",
                    ]
                )
                for hop in w.hops:
                    writer.writerow(
                        [
                            hop.hop_number,
                            hop.ip,
                            f"{hop.loss_percent():.2f}",
                            hop.current() or "",
                            hop.stats_min() or "",
                            hop.stats_avg() or "",
                            hop.stats_max() or "",
                            hop.stats_jitter() or "",
                            hop.sent,
                            "DESTINATION" if hop.is_destination else "HOP",
                        ]
                    )
            self.status_var.set(f"Exported → {path}")
        except Exception as e:
            messagebox.showerror("Export error", str(e))

    def save_graph(self):
        if not MATPLOTLIB_AVAILABLE or not self.selected_hop:
            messagebox.showinfo("Info", "Select a hop first")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png")],
            initialfile=f"{self.selected_host}_{self.selected_hop}.png",
        )
        if path:
            self.fig.savefig(
                path, dpi=150, facecolor=COLORS["bg_card"], edgecolor="none"
            )
            self.status_var.set(f"Graph saved → {path}")

    def gui_loop(self):
        if self.selected_host:
            self.update_tree(self.selected_host)
        self.root.after(900, self.gui_loop)

    def on_close(self):
        for w in list(self.workers.values()):
            try:
                w.stop()
            except Exception:
                pass
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    app = PingPlotterGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)

    root.update_idletasks()
    x = (root.winfo_screenwidth() // 2) - (root.winfo_width() // 2)
    y = (root.winfo_screenheight() // 2) - (root.winfo_height() // 2)
    root.geometry(f"+{x}+{y}")

    root.mainloop()
