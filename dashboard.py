# dashboard.py
# Job: the actual window the user sees - shows live cpu/ram/disk stats
# - NIVEDH

import tkinter as tk
from tkinter import ttk
import time

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from monitor_engine import MonitorEngine

# just some colors I picked for the dark theme, used everywhere below
BG = "#0f172a"
CARD_BG = "#1e293b"
BORDER = "#334155"
TEXT = "#f1f5f9"
MUTED = "#94a3b8"
GREEN = "#10b981"
YELLOW = "#f59e0b"
RED = "#ef4444"
BLUE = "#3b82f6"
PURPLE = "#a855f7"
CYAN = "#06b6d4"


class ProgressBar(tk.Canvas):
    """small canvas bar that changes color based on percent (green/yellow/red)"""

    def __init__(self, parent, width=150, height=12):
        super().__init__(parent, width=width, height=height, bg=CARD_BG, highlightthickness=0)
        self.width = width
        self.height = height
        self.create_rectangle(0, 0, width, height, fill=BORDER, width=0)
        self.bar = self.create_rectangle(0, 0, 0, height, fill=GREEN, width=0)

    def set_value(self, percent):
        percent = max(0.0, min(100.0, percent))

        if percent < 60:
            color = GREEN
        elif percent < 85:
            color = YELLOW
        else:
            color = RED

        fill_width = int((percent / 100.0) * self.width)
        self.coords(self.bar, 0, 0, fill_width, self.height)
        self.itemconfig(self.bar, fill=color)


class SystemHealthMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("System Health Monitor Applet")
        self.root.geometry("1280x820")
        self.root.configure(bg=BG)

        self.engine = MonitorEngine(history_len=60, poll_interval=1.0)
        self.engine.start()

        self.logging_active = False
        self.top_process_mode = "cpu"
        self.alert_history = []
        self.core_bars = []
        self.core_labels = []
        self.partition_widgets = []

        self.setup_styles()
        self.build_layout()
        self.build_charts()

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.update_ui()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=CARD_BG, foreground=TEXT,
                         fieldbackground=CARD_BG, rowheight=24, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background=BORDER, foreground="#f8fafc",
                         font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[('selected', BLUE)])

    def build_layout(self):
        # ---- header ----
        header = tk.Frame(self.root, bg=BG, pady=10, padx=15)
        header.pack(fill=tk.X, side=tk.TOP)

        tk.Label(header, text="SYSTEM HEALTH MONITOR", font=("Segoe UI", 18, "bold"),
                  fg="#f8fafc", bg=BG).pack(side=tk.LEFT)
        tk.Label(header, text=" | Real-time system performance & alerts", font=("Segoe UI", 10),
                  fg=MUTED, bg=BG).pack(side=tk.LEFT, pady=6)

        self.log_status_label = tk.Label(header, text="Logging: Inactive", font=("Segoe UI", 9, "bold"),
                                          fg=MUTED, bg=CARD_BG, padx=10, pady=3)
        self.log_status_label.pack(side=tk.RIGHT, padx=(0, 10))

        # ---- body: left panel (cards) + right panel (charts/tables) ----
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

        left = tk.Frame(body, bg=BG, width=420)
        left.pack(fill=tk.BOTH, side=tk.LEFT, padx=(0, 10))
        left.pack_propagate(False)

        right = tk.Frame(body, bg=BG)
        right.pack(fill=tk.BOTH, side=tk.LEFT, expand=True)

        self.build_cpu_card(left)
        self.build_ram_card(left)
        self.build_disk_card(left)

        self.chart_card = self.make_card(right, "LIVE HISTORY VISUALIZATION", height=380)
        self.chart_card.pack(fill=tk.X, side=tk.TOP, pady=(0, 10))

        bottom = tk.Frame(right, bg=BG)
        bottom.pack(fill=tk.BOTH, expand=True)

        self.build_process_card(bottom)
        self.build_alerts_card(bottom)

    def make_card(self, parent, title, height=240):
        card = tk.Frame(parent, bg=CARD_BG, highlightthickness=1, highlightbackground=BORDER)
        card.configure(height=height)
        card.pack(fill=tk.X, pady=(0, 10))
        tk.Label(card, text=title, font=("Segoe UI", 9, "bold"), fg=MUTED, bg=CARD_BG).place(x=15, y=8)
        return card

    def build_cpu_card(self, parent):
        card = self.make_card(parent, "CPU MONITORING")
        self.cpu_pct_label = tk.Label(card, text="0.0%", font=("Segoe UI", 24, "bold"), fg=BLUE, bg=CARD_BG)
        self.cpu_pct_label.place(x=15, y=35)

        self.cpu_bar = ProgressBar(card, width=220, height=14)
        self.cpu_bar.place(x=15, y=75)

        self.cpu_details_label = tk.Label(card, text="Cores: -- | Freq: -- MHz\nTemp: --",
                                           font=("Segoe UI", 9), fg=MUTED, bg=CARD_BG, justify=tk.LEFT)
        self.cpu_details_label.place(x=15, y=100)

        self.cores_frame = tk.Frame(card, bg=CARD_BG)
        self.cores_frame.place(x=15, y=140, width=370, height=80)

    def build_ram_card(self, parent):
        card = self.make_card(parent, "MEMORY MONITORING")
        self.ram_pct_label = tk.Label(card, text="0.0%", font=("Segoe UI", 24, "bold"), fg=PURPLE, bg=CARD_BG)
        self.ram_pct_label.place(x=15, y=35)

        self.ram_bar = ProgressBar(card, width=220, height=14)
        self.ram_bar.place(x=15, y=75)

        self.ram_details_label = tk.Label(card, text="Used: -- MB / -- MB\nFree: -- MB",
                                           font=("Segoe UI", 9), fg=MUTED, bg=CARD_BG, justify=tk.LEFT)
        self.ram_details_label.place(x=15, y=100)

        self.swap_label = tk.Label(card, text="Swap Memory:\n-- MB / -- MB (--%)",
                                    font=("Segoe UI", 9), fg=MUTED, bg=CARD_BG, justify=tk.LEFT)
        self.swap_label.place(x=15, y=145)

    def build_disk_card(self, parent):
        card = self.make_card(parent, "DISK & STORAGE")
        self.disk_io_label = tk.Label(card, text="Read: 0.0 MB/s | Write: 0.0 MB/s",
                                       font=("Segoe UI", 10, "bold"), fg=CYAN, bg=CARD_BG)
        self.disk_io_label.place(x=15, y=35)

        self.partitions_frame = tk.Frame(card, bg=CARD_BG)
        self.partitions_frame.place(x=15, y=65, width=370, height=155)

    def build_process_card(self, parent):
        card = tk.Frame(parent, bg=CARD_BG, highlightthickness=1, highlightbackground=BORDER, width=420)
        card.pack(fill=tk.BOTH, side=tk.LEFT, expand=True, padx=(0, 10))
        tk.Label(card, text="TOP PROCESSES", font=("Segoe UI", 9, "bold"), fg=MUTED, bg=CARD_BG).place(x=15, y=8)

        toggle = tk.Frame(card, bg=CARD_BG)
        toggle.place(x=15, y=32, width=380, height=30)

        self.btn_cpu_proc = tk.Button(toggle, text="By CPU Usage", font=("Segoe UI", 8, "bold"),
                                       bg=BLUE, fg="white", relief=tk.FLAT, bd=0,
                                       command=lambda: self.set_proc_mode("cpu"))
        self.btn_cpu_proc.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.btn_ram_proc = tk.Button(toggle, text="By Memory Usage", font=("Segoe UI", 8),
                                       bg=BORDER, fg=MUTED, relief=tk.FLAT, bd=0,
                                       command=lambda: self.set_proc_mode("ram"))
        self.btn_ram_proc.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.proc_tree = ttk.Treeview(card, columns=("PID", "Name", "CPU", "RAM"), show="headings")
        for col, w in [("PID", 50), ("Name", 140), ("CPU", 65), ("RAM", 65)]:
            self.proc_tree.heading(col, text=col if col not in ("CPU", "RAM") else col + " %")
            self.proc_tree.column(col, width=w, anchor=tk.CENTER)
        self.proc_tree.place(x=15, y=70, width=380, height=140)

    def build_alerts_card(self, parent):
        card = tk.Frame(parent, bg=CARD_BG, highlightthickness=1, highlightbackground=BORDER)
        card.pack(fill=tk.BOTH, side=tk.LEFT, expand=True)
        tk.Label(card, text="ALERTS & LOGS", font=("Segoe UI", 9, "bold"), fg=MUTED, bg=CARD_BG).place(x=15, y=8)

        self.alerts_list = tk.Listbox(card, bg=CARD_BG, fg=RED, font=("Consolas", 8),
                                       highlightthickness=1, highlightbackground=BORDER)
        self.alerts_list.place(x=15, y=35, width=360, height=110)

        self.btn_toggle_log = tk.Button(card, text="START CSV LOGGING", font=("Segoe UI", 9, "bold"),
                                         bg=GREEN, fg="white", relief=tk.FLAT, bd=0,
                                         command=self.toggle_logging)
        self.btn_toggle_log.place(x=15, y=160, width=160, height=35)

        tk.Button(card, text="Clear Warnings", font=("Segoe UI", 9), bg=BORDER, fg="#e2e8f0",
                  relief=tk.FLAT, bd=0, command=self.clear_alerts).place(x=185, y=160, width=120, height=35)

    def build_charts(self):
        self.fig = Figure(figsize=(8, 3.2), dpi=100)
        self.fig.patch.set_facecolor(CARD_BG)

        self.ax_usage = self.fig.add_subplot(211)
        self.ax_usage.set_facecolor(CARD_BG)
        self.ax_usage.set_title("Resource Utilization History (%)", color=MUTED, fontsize=9, pad=3)
        self.ax_usage.set_ylim(0, 105)
        self.ax_usage.set_xticks([])
        self.ax_usage.tick_params(colors="#64748b", labelsize=8)
        self.ax_usage.grid(True, color=BORDER, linestyle=":", linewidth=0.5)

        self.line_cpu, = self.ax_usage.plot([], [], color=BLUE, label="CPU %", linewidth=1.5)
        self.line_ram, = self.ax_usage.plot([], [], color=PURPLE, label="RAM %", linewidth=1.5)
        self.line_disk, = self.ax_usage.plot([], [], color=GREEN, label="Disk %", linewidth=1.5)
        self.ax_usage.legend(loc="upper left", frameon=False, fontsize=7, labelcolor=MUTED)

        self.ax_io = self.fig.add_subplot(212)
        self.ax_io.set_facecolor(CARD_BG)
        self.ax_io.set_title("Disk I/O Speeds (MB/s)", color=MUTED, fontsize=9, pad=3)
        self.ax_io.tick_params(colors="#64748b", labelsize=8)
        self.ax_io.grid(True, color=BORDER, linestyle=":", linewidth=0.5)

        self.line_read, = self.ax_io.plot([], [], color=CYAN, label="Read MB/s", linewidth=1.2)
        self.line_write, = self.ax_io.plot([], [], color=YELLOW, label="Write MB/s", linewidth=1.2)
        self.ax_io.legend(loc="upper left", frameon=False, fontsize=7, labelcolor=MUTED)

        self.fig.tight_layout(pad=1.0)

        self.chart_canvas = FigureCanvasTkAgg(self.fig, master=self.chart_card)
        self.chart_canvas.get_tk_widget().place(x=15, y=32, width=770, height=330)

    def set_proc_mode(self, mode):
        self.top_process_mode = mode
        if mode == "cpu":
            self.btn_cpu_proc.configure(bg=BLUE, fg="white")
            self.btn_ram_proc.configure(bg=BORDER, fg=MUTED)
        else:
            self.btn_cpu_proc.configure(bg=BORDER, fg=MUTED)
            self.btn_ram_proc.configure(bg=PURPLE, fg="white")

    def toggle_logging(self):
        self.logging_active = not self.logging_active
        self.engine.set_logging(self.logging_active, "system_stats_log.csv")

        if self.logging_active:
            self.btn_toggle_log.configure(text="STOP LOGGING", bg=RED)
            self.log_status_label.configure(text="Logging: Active (system_stats_log.csv)", fg=GREEN)
        else:
            self.btn_toggle_log.configure(text="START CSV LOGGING", bg=GREEN)
            self.log_status_label.configure(text="Logging: Inactive", fg=MUTED)

    def clear_alerts(self):
        self.alert_history.clear()
        self.alerts_list.delete(0, tk.END)

    def update_ui(self):
        if not self.engine.is_running:
            return

        data = self.engine.get_latest_data()
        current = data["current"]
        history = data["history"]

        cpu = current["cpu"]
        ram = current["ram"]
        disk = current["disk"]
        alerts = current["alerts"]
        top_procs = current["top_processes"]

        self.update_cpu_card(cpu)
        self.update_ram_card(ram)
        self.update_disk_card(disk)
        self.update_charts(history)
        self.update_process_table(top_procs)
        self.update_alerts(alerts)

        self.root.after(1000, self.update_ui)

    def update_cpu_card(self, cpu):
        self.cpu_pct_label.configure(text=f"{cpu['total']:.1f}%")
        self.cpu_bar.set_value(cpu["total"])

        temp_str = f"{cpu['temp']:.1f}°C" if cpu.get("temp") else "N/A"
        self.cpu_details_label.configure(text=f"Cores: {cpu['cores']} | Freq: {cpu['freq']:.0f} MHz\nTemp: {temp_str}")

        per_core = cpu.get("per_core", [])
        if len(self.core_bars) != len(per_core):
            for w in self.cores_frame.winfo_children():
                w.destroy()
            self.core_bars = []
            self.core_labels = []

            cols = max(1, min(4, len(per_core)))
            for i in range(len(per_core)):
                row, col = i // cols, i % cols
                lbl = tk.Label(self.cores_frame, text=f"C{i}: 0%", font=("Segoe UI", 7), fg=MUTED, bg=CARD_BG)
                lbl.grid(row=row * 2, column=col, sticky=tk.W, padx=2)
                bar = ProgressBar(self.cores_frame, width=80, height=6)
                bar.grid(row=row * 2 + 1, column=col, sticky=tk.W, padx=2, pady=(0, 4))
                self.core_labels.append(lbl)
                self.core_bars.append(bar)

        for i, val in enumerate(per_core):
            self.core_bars[i].set_value(val)
            self.core_labels[i].configure(text=f"C{i}: {val:.0f}%")

    def update_ram_card(self, ram):
        self.ram_pct_label.configure(text=f"{ram['percent']:.1f}%")
        self.ram_bar.set_value(ram["percent"])
        self.ram_details_label.configure(text=f"Used: {ram['used']:.0f} MB / {ram['total']:.0f} MB\nFree: {ram['free']:.0f} MB")
        self.swap_label.configure(text=f"Swap Memory:\n{ram['swap_used']:.0f} MB / {ram['swap_total']:.0f} MB ({ram['swap_percent']:.1f}%)")

    def update_disk_card(self, disk):
        self.disk_io_label.configure(text=f"Read: {disk['read_speed']:.2f} MB/s | Write: {disk['write_speed']:.2f} MB/s")

        partitions = disk.get("partitions", [])
        if len(self.partition_widgets) != len(partitions):
            for w in self.partitions_frame.winfo_children():
                w.destroy()
            self.partition_widgets = []

            for i, part in enumerate(partitions):
                y = i * 50
                if y + 45 > 155:
                    break  # ran out of space in the card
                lbl = tk.Label(self.partitions_frame, text=part["mount"], font=("Segoe UI", 8),
                                fg="#e2e8f0", bg=CARD_BG, justify=tk.LEFT)
                lbl.place(x=0, y=y)
                bar = ProgressBar(self.partitions_frame, width=320, height=8)
                bar.place(x=0, y=y + 18)
                self.partition_widgets.append((lbl, bar))

        for i, part in enumerate(partitions):
            if i < len(self.partition_widgets):
                lbl, bar = self.partition_widgets[i]
                lbl.configure(text=f"{part['mount']} ({part['used']:.0f} GB / {part['total']:.0f} GB) - {part['percent']:.1f}%")
                bar.set_value(part["percent"])

    def update_charts(self, history):
        x = list(range(len(history["cpu"])))
        self.line_cpu.set_data(x, history["cpu"])
        self.line_ram.set_data(x, history["ram"])
        self.line_disk.set_data(x, history["disk"])
        self.ax_usage.set_xlim(0, len(x) - 1)

        self.line_read.set_data(x, history["read_speed"])
        self.line_write.set_data(x, history["write_speed"])
        self.ax_io.set_xlim(0, len(x) - 1)

        max_speed = max(max(history["read_speed"]), max(history["write_speed"]))
        self.ax_io.set_ylim(0, max(5.0, max_speed * 1.2))

        self.chart_canvas.draw()

    def update_process_table(self, top_procs):
        for item in self.proc_tree.get_children():
            self.proc_tree.delete(item)
        for p in top_procs.get(self.top_process_mode, []):
            self.proc_tree.insert("", tk.END, values=(p["pid"], p["name"], p["cpu_percent"], p["memory_percent"]))

    def update_alerts(self, alerts):
        for alert in alerts:
            if not self.alert_history or self.alert_history[-1]["message"] != alert:
                entry = {"time": time.strftime("%H:%M:%S"), "message": alert}
                self.alert_history.append(entry)
                self.alerts_list.insert(0, f"[{entry['time']}] {entry['message']}")

        if self.alerts_list.size() > 100:
            self.alerts_list.delete(100, tk.END)

    def on_closing(self):
        self.engine.stop()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = SystemHealthMonitorApp(root)
    root.mainloop()
