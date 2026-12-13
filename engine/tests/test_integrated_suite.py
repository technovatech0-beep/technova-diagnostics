"""Standard-library regression tests for the integrated TECHNOVA diagnostics."""
import unittest

from technova.apps import AppInventory
from technova.chipset import ChipsetDiagnostics
from technova.connectivity import ConnectivityDiagnostics
from technova.firmware import FirmwareDiagnostics
from technova.health import DeviceHealth
from technova.network import NetworkDiagnostics
from technova.profiles import DeviceProfile
from technova.cli import build_parser
from technova.engine import JOBS


class FakeResult:
    def __init__(self, out="", ok=True, err=""):
        self.out, self.ok, self.err = out, ok, err


class FakeAdb:
    serial = "FAKE-SERIAL"

    def ensure_device(self):
        return self.serial

    def info(self, refresh=False):
        return {
            "serial": self.serial, "brand": "motorola", "manufacturer": "Motorola",
            "model": "Test Device", "device": "test", "android": "14", "sdk": 34,
            "build": "TEST_BUILD",
            "props": {
                "ro.board.platform": "sm7250", "ro.soc.manufacturer": "Qualcomm",
                "ro.build.fingerprint": "test/fingerprint",
                "ro.vendor.build.fingerprint": "test/vendor",
                "ro.build.version.security_patch": "2026-01-01",
                "ro.boot.verifiedbootstate": "green",
            },
        }

    def shell(self, command, timeout=None, check=False, retries=0):
        responses = {
            "getprop gsm.sim.state": "READY",
            "getprop gsm.sim.operator.alpha": "Example Carrier",
            "getprop gsm.operator.alpha": "Example Carrier",
            "getprop gsm.version.baseband": "BASEBAND_TEST",
            "getprop net.dns1": "192.0.2.53",
            "getprop net.dns2": "",
            "settings get global airplane_mode_on": "0",
            "settings get global mobile_data": "1",
            "settings get global preferred_network_mode": "9",
            "dumpsys telephony.registry": "mSignalStrength=good\nmDataConnectionState=CONNECTED",
            "dumpsys wifi": "Wi-Fi is enabled\nmWifiInfo SSID: TestWifi",
            "ip route": "default via 192.0.2.1 dev wlan0",
            "dumpsys battery": "level: 87\nstatus: 2\ntemperature: 295",
            "df -k /data": "Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/block/test 100000 40000 60000 40% /data",
            "cat /proc/meminfo": "MemTotal: 4000000 kB\nMemAvailable: 2000000 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB",
            "cat /proc/uptime": "12345.67 100.00",
            "pm list packages -3": "package:com.example.one\npackage:com.example.two",
        }
        if command.startswith("getprop "):
            return FakeResult(responses.get(command, ""))
        if "content query" in command:
            return FakeResult("Row: 0 _id=1, name=Example APN, apn=internet")
        return FakeResult(responses.get(command, ""))


class IntegratedDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.adb = FakeAdb()

    def test_all_read_only_modules(self):
        self.assertEqual(NetworkDiagnostics(self.adb).detect()["sim_state"], "READY")
        self.assertIn("Qualcomm", ChipsetDiagnostics(self.adb).detect()["chipset_family"])
        self.assertEqual(FirmwareDiagnostics(self.adb).detect()["ro.boot.verifiedbootstate"], "green")
        self.assertEqual(DeviceProfile(self.adb).detect()["family"], "Motorola")
        self.assertEqual(DeviceHealth(self.adb).detect()["battery"]["level"], "87")
        self.assertEqual(ConnectivityDiagnostics(self.adb).detect()["dns"]["net.dns1"], "192.0.2.53")
        apps = AppInventory(self.adb).detect()
        self.assertEqual(apps["count"], 2)
        self.assertEqual(apps["packages"], ["com.example.one", "com.example.two"])

    def test_all_safe_diagnostics_jobs_registered(self):
        expected = {"network", "network-unlock-check", "chipset", "firmware", "profile",
                    "connectivity", "health", "apps", "diagnostics"}
        self.assertTrue(expected.issubset(JOBS))

    def test_all_safe_commands_parse(self):
        commands = ["devices", "info", "network", "network-unlock-check", "chipset",
                    "firmware", "profile", "connectivity", "health", "apps", "diagnostics"]
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(build_parser().parse_args([command]).cmd, command)

    def test_apps_module_does_not_read_private_app_data(self):
        report = AppInventory(self.adb).detect()
        self.assertIn("Package names only", report["note"])
        self.assertNotIn("app data", " ".join(report["packages"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
