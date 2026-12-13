"""Knox Guard (KG) / Samsung financing lock: probe state, backup+reset /efs, AT fallback."""
from __future__ import annotations

import shlex
import time

from .transport import Adb, Step

STATE_TOKENS = ("completed", "locked", "checking", "prenormal", "normal")


class Knox:
    def __init__(self, adb: Adb, at_port: str | None = None, baud: int = 115200) -> None:
        self.adb = adb
        self.at_port = at_port
        self.baud = baud

    def detect(self) -> dict:
        a = self.adb
        a.ensure_device()
        props = a.shell("getprop | grep -iE 'knox|kg'").out.strip()
        dumpsys = a.shell(
            "dumpsys | grep -iE 'knoxguard|knox guard|kg_state|kgstate' | head -n 40").out.strip()
        blob = f"{props}\n{dumpsys}".lower()
        state = next((t for t in STATE_TOKENS if t in blob), None)
        efs = ""
        if a.is_root():
            efs = a.su(
                "ls -l /efs/kg 2>/dev/null; "
                "for f in /efs/kg/*; do echo \"== $f\"; cat $f 2>/dev/null; done").out.strip()
        return {"state": state, "props": props, "dumpsys": dumpsys,
                "efs": efs, "root": a.is_root()}

    def at(self, command: str, read_timeout: float = 1.4) -> Step:
        """Raw AT channel (Samsung/MTK USB modem). Needs: pip install pyserial."""
        try:
            import serial  # type: ignore
        except ImportError:
            return Step(f"AT {command}", False, "pyserial missing: pip install pyserial")
        if not self.at_port:
            return Step(f"AT {command}", False, "no --at-port given (e.g. COM7 or /dev/ttyUSB0)")
        try:
            with serial.Serial(self.at_port, self.baud, timeout=read_timeout) as port:
                port.write((command + "\r").encode())
                time.sleep(0.3)
                data = port.read(4096).decode("utf-8", "replace").strip()
            ok = "OK" in data and "ERROR" not in data
            return Step(f"AT {command}", ok, data[:200])
        except Exception as exc:  # noqa: BLE001 - port errors are device specific
            return Step(f"AT {command}", False, str(exc)[:200])

    def clear(self, set_state: str | None = None, probe_only: bool = False) -> list[Step]:
        a = self.adb
        det = self.detect()
        steps = [Step("probe KG", True, det["state"] or "not reported", 0, det["props"][:400])]
        if probe_only:
            return steps
        if not a.is_root():
            steps.append(Step("root needed for /efs", False, "no root — use --at-port fallback"))
            if self.at_port:
                steps += [self.at("AT+KGSTATE?"), self.at("AT+KGON")]
            return steps

        bak = a.backup_path("knox_guard")
        res = a.su(f"mkdir -p {bak} && cp -rf /efs/kg {bak}/ 2>/dev/null; ls -R {bak} | head -n 20")
        steps.append(Step("backup /efs/kg", res.ok, bak, res.code))
        a.su("mount -o rw,remount /efs 2>/dev/null || true")

        names = a.su("ls /efs/kg 2>/dev/null").out.split()
        targets = [f"/efs/kg/{n}" for n in names
                   if "state" in n.lower() or n.endswith(".dat")] or ["/efs/kg/kg_state"]

        value = set_state or "Normal"
        for path in targets:
            res = a.su(f"printf '%s' {shlex.quote(value)} > {path}")
            steps.append(Step(f"write {value!r} -> {path}", res.ok, "", res.code))
        steps.append(Step("sync", a.su("sync").ok, ""))
        a.shell("reboot")
        steps.append(Step("reboot", a.wait_boot(300), "boot_completed"))
        steps.append(Step("verify KG", True, self.detect()["state"] or "re-check manually"))
        return steps
