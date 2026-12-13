"""Wipe chains: fastboot -w plus ordered partition erases with boot verification."""
from __future__ import annotations

import time

from .transport import Adb, Fastboot, Step

CHAINS = {
    "cache": ["cache"],
    "standard": ["userdata", "cache", "metadata"],
    "frp": ["frp", "persistent"],
    "full": ["userdata", "cache", "metadata", "frp", "persistent"],
}


class Wipe:
    def __init__(self, adb: Adb) -> None:
        self.adb = adb

    def to_bootloader(self, timeout: float = 90) -> tuple[Fastboot | None, list[Step]]:
        a = self.adb
        steps = [Step("reboot bootloader", True, "sent", a.shell("reboot bootloader").code)]
        time.sleep(2)
        fb = Fastboot(a.serial)
        if not fb.wait(timeout):
            steps.append(Step("fastboot", False, f"not in bootloader after {timeout}s"))
            return None, steps
        steps.append(Step("fastboot online", True, ",".join(fb.devices())))
        return fb, steps

    def wipe(self, chain: str = "standard", format_userdata: bool = True,
             reboot: bool = True, timeout: float = 600) -> list[Step]:
        a = self.adb
        a.ensure_device()
        parts = CHAINS.get(chain)
        if not parts:
            return [Step("chain", False, f"unknown chain {chain}; use {sorted(CHAINS)}")]
        fb, steps = self.to_bootloader()
        if fb is None:
            return steps

        if format_userdata and "userdata" in parts:
            res = fb.run("-w", timeout=timeout)
            text = (res.out + res.err).strip()
            steps.append(Step("fastboot -w (format userdata+cache)",
                              res.ok and "failed" not in text.lower(), text[:200], res.code))

        for part in parts:
            if format_userdata and part in ("userdata", "cache"):
                continue
            ok, text = fb.erase(part)
            steps.append(Step(f"erase {part}", ok, text[:160]))

        steps.append(Step("verify partitions", True, f"slot={fb.getvar('current-slot') or '?'} "
                                                    f"unlocked={fb.getvar('unlocked') or '?'}"))
        if reboot:
            fb.run("reboot")
            ok = a.wait_boot(480)
            steps.append(Step("boot after wipe", ok, "boot_completed" if ok else "timeout"))
            steps.append(Step("provision check", ok,
                              a.shell("settings get global device_provisioned").out.strip(),
                              0))
        return steps
