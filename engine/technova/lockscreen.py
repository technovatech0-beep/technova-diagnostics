"""Screen lock (PIN / password / pattern / biometric) removal."""
from __future__ import annotations

import shlex

from .transport import Adb, Step

CRED_FILES = [
    "locksettings.db", "locksettings.db-wal", "locksettings.db-shm",
    "gatekeeper.password.key", "gatekeeper.pattern.key",
    "gatekeeper.lockscreen.password.key", "gatekeeper.lockscreen.pattern.key",
    "password.key", "pattern.key", "gesture.key",
    "signature.key", "sparepassword.key",
]
SPBLOB = "users/0/spblob"


class LockScreen:
    def __init__(self, adb: Adb) -> None:
        self.adb = adb

    def detect(self) -> dict:
        a = self.adb
        a.ensure_device()
        return {
            "keyguard": a.shell("dumpsys trust | grep -iE 'DeviceLocked'").out.strip(),
            "lockscreen_disabled": a.shell("settings get secure lockscreen.disabled").out.strip(),
            "root": a.is_root(),
        }

    def clear(self, password: str | None = None, new_pin: str | None = None,
              aggressive: bool = False, twrp: bool = False) -> list[Step]:
        a = self.adb
        a.ensure_device()
        steps: list[Step] = []

        if password:
            res = a.shell(f"locksettings clear --old {shlex.quote(str(password))}")
            steps.append(Step("locksettings clear --old <pw>", res.ok,
                              (res.err or res.out).strip()[:160], res.code))
        res = a.shell("locksettings clear")
        steps.append(Step("locksettings clear", res.ok,
                          (res.err or res.out).strip()[:160], res.code))

        if twrp or a.is_root():
            if twrp:
                a.shell("mount /data")
            run = a.shell if twrp else a.su
            bak = a.backup_path("lockscreen")
            run(f"mkdir -p {bak}")
            files = " ".join(f"/data/system/{f}" for f in CRED_FILES)
            res = run(f"cp -f {files} {bak}/ 2>/dev/null; ls {bak} 2>/dev/null | wc -l")
            steps.append(Step("backup credential files", res.ok,
                              f"{bak} :: {res.out.strip()} files", res.code))
            res = run(f"rm -f {files}")
            steps.append(Step("delete credential files", res.ok, "", res.code))
            if aggressive:
                run(f"cp -f /data/system/{SPBLOB} {bak}/spblob 2>/dev/null")
                res = run(f"rm -f /data/system/{SPBLOB}")
                steps.append(Step("delete synthetic-password blob", res.ok,
                                  "device-dependent (Android 7+ FBE)", res.code))
        else:
            steps.append(Step("file-level scrub", False,
                              "no root / not TWRP: only locksettings commands ran"))

        a.shell("wm dismiss-keyguard")
        if new_pin:
            res = a.shell(f"locksettings set-pin {shlex.quote(str(new_pin))}")
            steps.append(Step(f"locksettings set-pin {new_pin}", res.ok,
                              (res.err or res.out).strip()[:120], res.code))
        return steps
