# disk_module.py
# Job: get disk space per partition + read/write speed
# Author: Muhammad Anzil

import time
import psutil

# these keep track of the last reading so we can work out speed
# (bytes moved / time passed). has to be global so it stays around
# between function calls
last_read_bytes = 0
last_write_bytes = 0
last_time = None


def get_disk_stats():
    global last_read_bytes, last_write_bytes, last_time

    GB = 1024 * 1024 * 1024
    MB = 1024 * 1024

    # ---- partition usage ----
    partitions = []
    for p in psutil.disk_partitions():
        if 'cdrom' in p.opts:
            continue
        try:
            usage = psutil.disk_usage(p.mountpoint)
        except Exception:
            # sometimes a drive shows up but can't actually be read
            # (empty card reader etc), just skip it
            continue

        partitions.append({
            "mount": p.mountpoint,
            "used": round(usage.used / GB, 1),
            "total": round(usage.total / GB, 1),
            "percent": usage.percent
        })

    # ---- read / write speed ----
    io = psutil.disk_io_counters()
    now = time.time()

    read_speed = 0.0
    write_speed = 0.0

    if last_time is not None:
        elapsed = now - last_time
        if elapsed > 0:
            read_speed = (io.read_bytes - last_read_bytes) / elapsed / MB
            write_speed = (io.write_bytes - last_write_bytes) / elapsed / MB
            read_speed = round(max(read_speed, 0), 2)
            write_speed = round(max(write_speed, 0), 2)

    last_read_bytes = io.read_bytes
    last_write_bytes = io.write_bytes
    last_time = now

    return {
        "partitions": partitions,
        "read_speed": read_speed,
        "write_speed": write_speed
    }
