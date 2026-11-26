# monitor_engine.py
# Job: run the loop that keeps polling cpu/ram/disk and keep a history
# of readings so the dashboard has something to graph
# - Nivedh

import threading
import time
from collections import deque

import cpu_module
import ram_module
import disk_module
import extras


class MonitorEngine:
    def __init__(self, history_len=60, poll_interval=1.0):
        self.history_len = history_len
        self.poll_interval = poll_interval
        self.lock = threading.Lock()

        # rolling history for the graphs, start filled with zeros so the
        # chart doesn't look weird/empty when the app first opens
        self.cpu_history = deque([0.0] * history_len, maxlen=history_len)
        self.ram_history = deque([0.0] * history_len, maxlen=history_len)
        self.disk_history = deque([0.0] * history_len, maxlen=history_len)
        self.read_speed_history = deque([0.0] * history_len, maxlen=history_len)
        self.write_speed_history = deque([0.0] * history_len, maxlen=history_len)

        self.current_data = {
            "cpu": {"total": 0.0, "per_core": [], "freq": 0, "cores": 0, "temp": None},
            "ram": {"total": 0.0, "used": 0.0, "free": 0.0, "percent": 0.0,
                    "swap_total": 0.0, "swap_used": 0.0, "swap_percent": 0.0},
            "disk": {"partitions": [], "read_speed": 0.0, "write_speed": 0.0},
            "alerts": [],
            "top_processes": {"cpu": [], "ram": []}
        }

        self.is_running = False
        self.is_logging_enabled = False
        self.log_filepath = "system_stats_log.csv"
        self.thread = None

    def start(self):
        if self.is_running:
            return
        self.is_running = True
        self.thread = threading.Thread(target=self.run_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=2.0)

    def set_logging(self, enabled, filepath="system_stats_log.csv"):
        with self.lock:
            self.is_logging_enabled = enabled
            self.log_filepath = filepath

    def run_loop(self):
        # call these once first so disk I/O speed has something to compare against
        disk_module.get_disk_stats()
        cpu_module.get_cpu_stats()
        time.sleep(0.5)

        while self.is_running:
            start_time = time.time()

            cpu = cpu_module.get_cpu_stats()
            ram = ram_module.get_ram_stats()
            disk = disk_module.get_disk_stats()
            top_procs = extras.get_top_processes()

            partitions = disk["partitions"]
            if partitions:
                avg_disk_percent = sum(p["percent"] for p in partitions) / len(partitions)
            else:
                avg_disk_percent = 0.0

            alerts = extras.check_alerts(cpu["total"], ram["percent"], partitions)

            with self.lock:
                self.current_data["cpu"] = cpu
                self.current_data["ram"] = ram
                self.current_data["disk"] = disk
                self.current_data["alerts"] = alerts
                self.current_data["top_processes"] = top_procs

                self.cpu_history.append(cpu["total"])
                self.ram_history.append(ram["percent"])
                self.disk_history.append(avg_disk_percent)
                self.read_speed_history.append(disk["read_speed"])
                self.write_speed_history.append(disk["write_speed"])

                if self.is_logging_enabled:
                    extras.log_stats(cpu, ram, disk, self.log_filepath)

            # try to keep a steady 1 reading per poll_interval, even though
            # the stuff above takes a little time to run
            elapsed = time.time() - start_time
            time.sleep(max(0.1, self.poll_interval - elapsed))

    def get_latest_data(self):
        with self.lock:
            return {
                "current": {
                    "cpu": dict(self.current_data["cpu"]),
                    "ram": dict(self.current_data["ram"]),
                    "disk": dict(self.current_data["disk"]),
                    "alerts": list(self.current_data["alerts"]),
                    "top_processes": dict(self.current_data["top_processes"])
                },
                "history": {
                    "cpu": list(self.cpu_history),
                    "ram": list(self.ram_history),
                    "disk": list(self.disk_history),
                    "read_speed": list(self.read_speed_history),
                    "write_speed": list(self.write_speed_history)
                }
            }
