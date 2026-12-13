"""Read-only firmware/build integrity inventory; does not flash firmware."""
from __future__ import annotations

from .transport import Adb, Step


class FirmwareDiagnostics:
    def __init__(self, adb: Adb) -> None:
        self.adb = adb

    def detect(self) -> dict:
        self.adb.ensure_device()
        info = self.adb.info(refresh=True)
        props = info.get("props", {})
        keys = (
            "ro.build.fingerprint", "ro.build.version.incremental",
            "ro.build.version.release", "ro.build.version.sdk",
            "ro.build.version.security_patch", "ro.build.type",
            "ro.build.tags", "ro.boot.verifiedbootstate",
            "ro.boot.flash.locked", "ro.boot.vbmeta.device_state",
            "ro.boot.slot_suffix", "ro.bootloader",
            "ro.vendor.build.fingerprint", "ro.odm.build.fingerprint",
        )
        fields = {key: props.get(key, "") for key in keys}
        fields["build_fingerprint_matches_vendor"] = bool(
            fields["ro.build.fingerprint"] and fields["ro.vendor.build.fingerprint"]
            and fields["ro.build.fingerprint"] == fields["ro.vendor.build.fingerprint"]
        )
        fields["verification_note"] = (
            "Fingerprint comparison is informational only; vendor and system fingerprints "
            "may legitimately differ. Use the OEM package/signature verification process."
        )
        return fields

    def run(self) -> list[Step]:
        report = self.detect()
        return [Step(f"firmware.{key}", True, str(value or "not reported")[:240])
                for key, value in report.items()]
