import sys
import os

# Append project directory to sys.path to run tests
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import cpu_module
import ram_module
import disk_module
import extras

def test_cpu_module():
    print("Testing CPU Module...")
    stats = cpu_module.get_cpu_stats()
    print("CPU Stats output:", stats)
    
    assert "total" in stats, "CPU stats must contain 'total'"
    assert "per_core" in stats, "CPU stats must contain 'per_core'"
    assert "freq" in stats, "CPU stats must contain 'freq'"
    assert "cores" in stats, "CPU stats must contain 'cores'"
    assert "temp" in stats, "CPU stats must contain 'temp'"
    
    assert isinstance(stats["total"], (int, float)), "'total' must be a number"
    assert isinstance(stats["per_core"], list), "'per_core' must be a list"
    assert isinstance(stats["cores"], int), "'cores' must be an integer"
    print("CPU Module tests passed successfully!")
    print("-" * 50)

def test_ram_module():
    print("Testing RAM Module...")
    stats = ram_module.get_ram_stats()
    print("RAM Stats output:", stats)
    
    for key in ["total", "used", "free", "percent", "swap_total", "swap_used", "swap_free", "swap_percent"]:
        assert key in stats, f"RAM stats must contain '{key}'"
        assert isinstance(stats[key], (int, float)), f"'{key}' must be a number"
        
    print("RAM Module tests passed successfully!")
    print("-" * 50)

def test_disk_module():
    print("Testing Disk Module...")
    # Warm up for I/O speeds calculation
    disk_module.get_disk_stats()
    import time
    time.sleep(0.5)
    
    stats = disk_module.get_disk_stats()
    print("Disk Stats output:", stats)
    
    assert "partitions" in stats, "Disk stats must contain 'partitions'"
    assert "read_speed" in stats, "Disk stats must contain 'read_speed'"
    assert "write_speed" in stats, "Disk stats must contain 'write_speed'"
    
    assert isinstance(stats["partitions"], list), "'partitions' must be a list"
    for part in stats["partitions"]:
        for key in ["mount", "used", "total", "percent"]:
            assert key in part, f"Partition entry must contain '{key}'"
            
    assert isinstance(stats["read_speed"], (int, float)), "'read_speed' must be a number"
    assert isinstance(stats["write_speed"], (int, float)), "'write_speed' must be a number"
    
    print("Disk Module tests passed successfully!")
    print("-" * 50)

def test_extras_module():
    print("Testing Extras Module...")
    procs = extras.get_top_processes()
    print("Top CPU Processes (top 2):", procs["cpu"][:2])
    print("Top RAM Processes (top 2):", procs["ram"][:2])
    
    assert "cpu" in procs, "Processes stats must contain 'cpu' list"
    assert "ram" in procs, "Processes stats must contain 'ram' list"
    assert len(procs["cpu"]) <= 5, "CPU top processes list length must be <= 5"
    assert len(procs["ram"]) <= 5, "RAM top processes list length must be <= 5"
    
    # Test alert logic
    alerts = extras.check_alerts(95.0, 50.0, [{"mount": "/", "percent": 92.0}], threshold=90.0)
    print("Threshold Alerts checked with dummy inputs: ", alerts)
    assert len(alerts) == 2, "Should trigger two alerts"
    
    print("Extras Module tests passed successfully!")
    print("-" * 50)

if __name__ == "__main__":
    try:
        test_cpu_module()
        test_ram_module()
        test_disk_module()
        test_extras_module()
        print("ALL BACKEND MODULE TESTS PASSED!")
    except AssertionError as e:
        print(f"TEST FAILED: {e}")
        sys.exit(1)
