"""Compatibility tests for the initial TECHNOVA v1.1.0 diagnostics."""
import unittest

from technova.chipset import ChipsetDiagnostics
from technova.firmware import FirmwareDiagnostics
from technova.network import NetworkDiagnostics
from technova.profiles import DeviceProfile


class FakeResult:
    def __init__(self, out="", ok=True):
        self.out = out
        self.ok = ok


class FakeAdb:
    serial = "TEST123"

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
            "settings get global airplane_mode_on": "0",
            "settings get global mobile_data": "1",
        }
        if command.startswith("getprop "):
            return FakeResult(responses.get(command, ""))
        if "content query" in command:
            return FakeResult("Row: 0 _id=1, name=Example APN, apn=internet")
        if "dumpsys telephony.registry" in command:
            return FakeResult("mSignalStrength=good\nmDataConnectionState=CONNECTED")
        return FakeResult(responses.get(command, ""))


class InitialExpansionTests(unittest.TestCase):
    def test_new_diagnostics_modules(self):
        adb = FakeAdb()
        self.assertEqual(NetworkDiagnostics(adb).detect()["sim_state"], "READY")
        self.assertIn("Example APN", NetworkDiagnostics(adb).detect()["apn_profiles"])
        self.assertIn("Qualcomm", ChipsetDiagnostics(adb).detect()["chipset_family"])
        self.assertEqual(FirmwareDiagnostics(adb).detect()["ro.boot.verifiedbootstate"], "green")
        self.assertEqual(DeviceProfile(adb).detect()["family"], "Motorola")

    def test_new_jobs_are_registered_and_safe_commands_parse(self):
        from technova.engine import JOBS
        from technova.cli import build_parser
        expected = {"network", "network-unlock-check", "chipset", "firmware", "profile", "diagnostics"}
        self.assertTrue(expected.issubset(JOBS))
        for command in expected:
            self.assertEqual(build_parser().parse_args([command]).cmd, command)


if __name__ == "__main__":
    unittest.main(verbosity=2)
