"""Small, optional system metrics provider for the dashboard."""

import os

try:
    import psutil
except ImportError:
    psutil = None


def snapshot():
    """Return CPU, memory, disk and battery display values."""
    if psutil is None:
        return {"cpu": "N/A", "ram": "N/A", "disk": "N/A", "battery": "N/A"}
    try:
        cpu = f"{psutil.cpu_percent(interval=None):.0f}%"
        memory = f"{psutil.virtual_memory().percent:.0f}%"
        disk = f"{psutil.disk_usage(os.environ.get('SystemDrive', 'C:') + os.sep).percent:.0f}%"
        battery_data = psutil.sensors_battery()
        battery = f"{battery_data.percent:.0f}%" if battery_data else "AC power"
        if battery_data and battery_data.power_plugged:
            battery += " · charging"
        return {"cpu": cpu, "ram": memory, "disk": disk, "battery": battery}
    except (OSError, AttributeError, RuntimeError):
        return {"cpu": "N/A", "ram": "N/A", "disk": "N/A", "battery": "N/A"}
