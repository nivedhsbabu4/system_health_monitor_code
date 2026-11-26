# cpu_module.py
# Job: get CPU stats (usage, per-core usage, speed, cores, temperature)
# Written by: NIVEDH

import psutil

def get_cpu_stats():
    # psutil.cpu_percent needs to be called once to "warm up", after that
    # it gives the real usage since the last time we called it
    total_percent = psutil.cpu_percent()
    per_core_percent = psutil.cpu_percent(percpu=True)

    freq = psutil.cpu_freq()
    if freq:
        freq = freq.current
    else:
        freq = 0

    cores = psutil.cpu_count()

    # temperature is tricky, not every computer supports it (mine doesn't lol)
    temp = None
    try:
        temps = psutil.sensors_temperatures()
        if temps:
            for name in temps:
                if temps[name]:
                    temp = temps[name][0].current
                    break
    except AttributeError:
        # sensors_temperatures doesn't even exist on Windows
        pass

    stats = {
        "total": total_percent,
        "per_core": per_core_percent,
        "freq": freq,
        "cores": cores,
        "temp": temp
    }
    return stats
