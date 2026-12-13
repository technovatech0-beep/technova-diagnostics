"""Read-only chipset, modem and transport identification."""
from __future__ import annotations

import re

from .transport import Adb, Step


class ChipsetDiagnostics:
    def __init__(self, adb: Adb) -> None:
        self.adb = adb

    def detect(self) -> dict:
        self.adb.ensure_device()
        info = self.adb.info()
        props = info.get("props", {})
        keys = (
            "ro.hardware", "ro.board.platform", "ro.soc.manufacturer",
            "ro.soc.model", "ro.boot.hardware", "ro.bootloader",
            "gsm.version.baseband", "ro.vendor.build.fingerprint",
        )
        values = {key: props.get(key, "") for key in keys}
        blob = " ".join(str(v) for v in values.values()).lower()
        if any(token in blob for token in ("qcom", "qualcomm", "msm")) or re.search(r"\bsm\d{3,4}\b", blob):
            family = "Qualcomm (probable)"
        elif any(token in blob for token in ("mediatek", "mtk")) or re.search(r"\bmt\d{3,5}\b", blob):
            family = "MediaTek (probable)"
        elif "exynos" in blob:
            family = "Samsung Exynos (probable)"
        elif "unisoc" in blob or "spreadtrum" in blob:
            family = "UNISOC (probable)"
        else:
            family = "Unknown / vendor-specific"
        return {
            "brand": info.get("brand", ""),
            "manufacturer": info.get("manufacturer", ""),
            "model": info.get("model", ""),
            "device": info.get("device", ""),
            "android": info.get("android", ""),
            "sdk": info.get("sdk", 0),
            "chipset_family": family,
            "properties": values,
        }

    def run(self) -> list[Step]:
        report = self.detect()
        steps = [Step("chipset family", True, report["chipset_family"])]
        for key in ("brand", "manufacturer", "model", "device", "android", "sdk"):
            steps.append(Step(f"device.{key}", True, str(report[key] or "not reported")))
        for key, value in report["properties"].items():
            steps.append(Step(f"property.{key}", True, str(value or "not reported")[:220]))
        return steps
