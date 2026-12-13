"""Brand-family identification and safe OEM servicing direction."""
from __future__ import annotations

from .transport import Adb, Step

BRAND_FAMILIES = {
    "samsung": ("Samsung", "Use Samsung-supported diagnostics, Smart Switch, and authorized service firmware."),
    "xiaomi": ("Xiaomi / Redmi / POCO", "Use Xiaomi-supported recovery and authorized service procedures."),
    "redmi": ("Xiaomi / Redmi / POCO", "Use Xiaomi-supported recovery and authorized service procedures."),
    "poco": ("Xiaomi / Redmi / POCO", "Use Xiaomi-supported recovery and authorized service procedures."),
    "tecno": ("TECNO", "Use TECNO-authorized firmware and service procedures."),
    "infinix": ("Infinix", "Use Infinix-authorized firmware and service procedures."),
    "itel": ("itel", "Use itel-authorized firmware and service procedures."),
    "oppo": ("OPPO", "Use OPPO-authorized recovery and firmware procedures."),
    "vivo": ("vivo", "Use vivo-authorized recovery and firmware procedures."),
    "realme": ("realme", "Use realme-authorized recovery and firmware procedures."),
    "motorola": ("Motorola", "Use Motorola Rescue/official recovery procedures."),
    "nokia": ("Nokia / HMD", "Use HMD-authorized recovery and firmware procedures."),
    "google": ("Google Pixel", "Use Google's official Android Flash Tool and factory images."),
    "oneplus": ("OnePlus", "Use OnePlus-authorized recovery and firmware procedures."),
    "sony": ("Sony", "Use Sony Xperia Companion and authorized service procedures."),
    "asus": ("ASUS", "Use ASUS-authorized recovery and firmware procedures."),
    "honor": ("HONOR", "Use HONOR-authorized recovery and firmware procedures."),
    "huawei": ("Huawei", "Use Huawei-authorized recovery and firmware procedures."),
}


class DeviceProfile:
    def __init__(self, adb: Adb) -> None:
        self.adb = adb

    def detect(self) -> dict:
        info = self.adb.info(refresh=True)
        brand = (info.get("brand") or info.get("manufacturer") or "").strip()
        family, guidance = BRAND_FAMILIES.get(
            brand.lower(), ("Other / unsupported profile", "Use the device manufacturer's official service channel.")
        )
        return {
            "brand": brand,
            "manufacturer": info.get("manufacturer", ""),
            "model": info.get("model", ""),
            "device": info.get("device", ""),
            "family": family,
            "service_guidance": guidance,
        }

    def run(self) -> list[Step]:
        self.adb.ensure_device()
        report = self.detect()
        return [Step(f"profile.{key}", True, str(value or "not reported"))
                for key, value in report.items()]
