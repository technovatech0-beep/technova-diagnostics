"""Read-only cellular diagnostics and authorized carrier-unlock guidance.

This module never changes IMEI, modem NV/EFS data, SIM lock state, or carrier policy.
"""
from __future__ import annotations

from .transport import Adb, Step


_NETWORK_PROPS = {
    "sim_state": "gsm.sim.state",
    "sim_operator": "gsm.sim.operator.alpha",
    "sim_operator_numeric": "gsm.sim.operator.numeric",
    "network_operator": "gsm.operator.alpha",
    "network_operator_numeric": "gsm.operator.numeric",
    "network_type": "gsm.network.type",
    "data_network_type": "gsm.operator.network.type",
    "voice_network_type": "gsm.voice.network.type",
    "radio_state": "gsm.radio.state",
    "data_roaming": "roaming",
    "baseband": "gsm.version.baseband",
}


def _prop(adb: Adb, key: str) -> str:
    result = adb.shell(f"getprop {key}", timeout=10)
    return result.out.strip() if result.ok else ""


class NetworkDiagnostics:
    """Collect a privacy-conscious, read-only network/SIM report."""

    def __init__(self, adb: Adb) -> None:
        self.adb = adb

    def detect(self) -> dict:
        self.adb.ensure_device()
        values = {name: _prop(self.adb, key) for name, key in _NETWORK_PROPS.items()}
        values["airplane_mode"] = self.adb.shell(
            "settings get global airplane_mode_on", timeout=10
        ).out.strip()
        values["mobile_data"] = self.adb.shell(
            "settings get global mobile_data", timeout=10
        ).out.strip()
        values["preferred_network_mode"] = self.adb.shell(
            "settings get global preferred_network_mode", timeout=10
        ).out.strip()
        # Query only non-secret APN columns; credentials and proxy passwords are excluded.
        apn = self.adb.shell(
            "content query --uri content://telephony/carriers "
            "--projection _id:name:numeric:mcc:mnc:apn:type:protocol:carrier_enabled",
            timeout=15,
        )
        values["apn_profiles"] = apn.out.strip()[:1200] if apn.ok else "not accessible on this Android build"
        # Keep only high-level radio state lines; never return the full telephony dump.
        radio = self.adb.shell("dumpsys telephony.registry", timeout=15)
        selected = []
        if radio.ok:
            for line in radio.out.splitlines():
                low = line.lower()
                if any(token in low for token in (
                    "mserviceState", "mSignalStrength", "mDataConnectionState",
                    "mDataNetworkType", "mVoiceNetworkType",
                )):
                    selected.append(line.strip()[:240])
        values["radio_summary"] = " | ".join(selected[:8]) or "not exposed by this Android build"
        values["sim_lock_status"] = "unknown"
        values["sim_lock_note"] = (
            "Android does not expose a reliable universal carrier/SIM-lock status "
            "through ADB. Confirm with the carrier or OEM."
        )
        return values

    def run(self) -> list[Step]:
        report = self.detect()
        steps: list[Step] = []
        for key, value in report.items():
            steps.append(Step(f"network.{key}", True, str(value or "not reported")[:220]))
        steps.append(Step(
            "authorized carrier unlock",
            True,
            "Use the original carrier/OEM unlock process after eligibility is confirmed; "
            "TECHNOVA does not bypass carrier restrictions or alter device identifiers."
        ))
        return steps
