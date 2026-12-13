"""Read-only device health inventory: battery, storage, memory and uptime."""
from __future__ import annotations

import re
from .transport import Adb, Step


class DeviceHealth:
    def __init__(self, adb: Adb) -> None:
        self.adb = adb

    def detect(self) -> dict:
        self.adb.ensure_device()
        battery = self.adb.shell("dumpsys battery", timeout=15)
        storage = self.adb.shell("df -k /data", timeout=15)
        memory = self.adb.shell("cat /proc/meminfo", timeout=10)
        uptime = self.adb.shell("cat /proc/uptime", timeout=10)

        battery_values: dict[str, str] = {}
        if battery.ok:
            for line in battery.out.splitlines():
                match = re.match(r"\s*(level|scale|status|health|temperature|voltage|plugged):\s*(.+)", line, re.I)
                if match:
                    battery_values[match.group(1).lower()] = match.group(2).strip()
        storage_summary = "not reported"
        if storage.ok:
            rows = [line.split() for line in storage.out.splitlines() if line.strip()]
            if len(rows) >= 2 and len(rows[-1]) >= 6:
                row = rows[-1]
                storage_summary = {
                    "filesystem": row[0], "size_kb": row[1], "used_kb": row[2],
                    "available_kb": row[3], "use_percent": row[4], "mount": row[5],
                }
        memory_values: dict[str, str] = {}
        if memory.ok:
            for line in memory.out.splitlines():
                if line.startswith(("MemTotal:", "MemAvailable:", "SwapTotal:", "SwapFree:")):
                    key, value = line.split(":", 1)
                    memory_values[key] = value.strip()
        uptime_seconds = None
        if uptime.ok:
            try:
                uptime_seconds = int(float(uptime.out.split()[0]))
            except (ValueError, IndexError):
                pass
        return {
            "battery": battery_values,
            "data_storage": storage_summary,
            "memory": memory_values,
            "uptime_seconds": uptime_seconds,
            "notes": "Read-only summary. Values not exposed by the device are omitted.",
        }

    def run(self) -> list[Step]:
        report = self.detect()
        steps = [Step("battery", True, str(report["battery"] or "not reported"))]
        steps.append(Step("data storage", True, str(report["data_storage"])))
        steps.append(Step("memory", True, str(report["memory"] or "not reported")))
        steps.append(Step("uptime seconds", True, str(report["uptime_seconds"] or "not reported")))
        return steps
