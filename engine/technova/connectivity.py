"""Read-only Wi-Fi, IP routing and DNS diagnostics."""
from __future__ import annotations
from .transport import Adb, Step


class ConnectivityDiagnostics:
    def __init__(self, adb: Adb) -> None:
        self.adb = adb

    def detect(self) -> dict:
        self.adb.ensure_device()
        wifi = self.adb.shell("dumpsys wifi", timeout=15)
        route = self.adb.shell("ip route", timeout=10)
        dns = {key: self.adb.shell(f"getprop {key}", timeout=8).out.strip()
               for key in ("net.dns1", "net.dns2")}
        wifi_lines = []
        if wifi.ok:
            markers = ("Wi-Fi is", "mWifiInfo", "SSID:", "Supplicant state:",
                       "WifiStateMachine", "WifiClientModeImpl")
            for line in wifi.out.splitlines():
                clean = line.strip()
                if clean and any(marker.lower() in clean.lower() for marker in markers):
                    wifi_lines.append(clean[:220])
                    if len(wifi_lines) >= 10:
                        break
        return {
            "wifi_summary": wifi_lines or ["not exposed by this Android build"],
            "ip_routes": route.out.strip().splitlines()[:12] if route.ok and route.out.strip() else [],
            "dns": {k: v for k, v in dns.items() if v},
            "notes": "Read-only network information; no Wi-Fi, APN or radio settings are changed.",
        }

    def run(self) -> list[Step]:
        report = self.detect()
        return [
            Step("Wi-Fi summary", True, " | ".join(report["wifi_summary"])),
            Step("IP routes", True, " | ".join(report["ip_routes"]) or "not reported"),
            Step("DNS", True, str(report["dns"] or "not reported")),
            Step("network safety", True, report["notes"]),
        ]
