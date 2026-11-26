# extras.py
# Job: alerts, top processes, and logging to csv
# - Abdul Rahman

import os
import csv
from datetime import datetime
import psutil

# keep process objects around between calls so cpu_percent() can compare
# against the last reading instead of always returning 0
proc_cache = {}


def get_processes_info():
    global proc_cache
    seen_pids = set()
    result = []

    for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
        try:
            pid = proc.info['pid']
            name = proc.info['name']
            mem = proc.info['memory_percent']
            if mem is None:
                mem = 0
            seen_pids.add(pid)

            if pid not in proc_cache:
                proc_cache[pid] = proc
                proc.cpu_percent()  # first call is just to start tracking

            cpu = proc_cache[pid].cpu_percent()

            result.append({
                "pid": pid,
                "name": name if name else "Unknown",
                "cpu_percent": round(cpu, 1),
                "memory_percent": round(mem, 1)
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            # process might close while we're looking at it, just skip
            continue

    # drop processes that closed since last time so the cache doesn't grow forever
    for pid in list(proc_cache.keys()):
        if pid not in seen_pids:
            del proc_cache[pid]

    return result


def get_top_processes():
    procs = get_processes_info()
    top_cpu = sorted(procs, key=lambda p: p["cpu_percent"], reverse=True)[:5]
    top_ram = sorted(procs, key=lambda p: p["memory_percent"], reverse=True)[:5]
    return {"cpu": top_cpu, "ram": top_ram}


def check_alerts(cpu_percent, ram_percent, disk_partitions, threshold=90.0):
    alerts = []

    if cpu_percent > threshold:
        alerts.append(f"WARNING: CPU usage is at {cpu_percent}% (threshold {threshold}%)")

    if ram_percent > threshold:
        alerts.append(f"WARNING: RAM usage is at {ram_percent}% (threshold {threshold}%)")

    for part in disk_partitions:
        if part["percent"] > threshold:
            alerts.append(f"WARNING: Disk '{part['mount']}' usage is at {part['percent']}% (threshold {threshold}%)")

    return alerts


def log_stats(cpu_stats, ram_stats, disk_stats, log_filepath="system_stats_log.csv"):
    file_already_exists = os.path.exists(log_filepath)

    disk_bits = []
    for p in disk_stats["partitions"]:
        disk_bits.append(f"{p['mount']}={p['percent']}%")
    disk_summary = "; ".join(disk_bits)

    with open(log_filepath, "a", newline="") as f:
        writer = csv.writer(f)
        if not file_already_exists:
            writer.writerow(["Timestamp", "CPU_Total_Percent", "RAM_Percent",
                              "Disk_Partitions_Percent", "Disk_Read_Speed_MBs", "Disk_Write_Speed_MBs"])

        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            cpu_stats["total"],
            ram_stats["percent"],
            disk_summary,
            disk_stats["read_speed"],
            disk_stats["write_speed"]
        ])
