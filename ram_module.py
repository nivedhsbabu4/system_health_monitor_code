# ram_module.py
# Job: get RAM and swap memory stats in MB
# By: NIVEDH

import psutil

def get_ram_stats():
    MB = 1024 * 1024

    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()

    data = {
        "total": round(mem.total / MB, 1),
        "used": round(mem.used / MB, 1),
        "free": round(mem.available / MB, 1),
        "percent": mem.percent,
        "swap_total": round(swap.total / MB, 1),
        "swap_used": round(swap.used / MB, 1),
        "swap_free": round(swap.free / MB, 1),
        "swap_percent": swap.percent
    }

    return data
