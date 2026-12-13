"""MDM: enumerate + strip Device Owner / Profile Owner / managed profiles."""
from __future__ import annotations

import re

from .transport import Adb, Step

COMPONENT_RE = re.compile(r"ComponentInfo\{([^/}]+)/([^}]+)\}")
USER_RE = re.compile(r"UserInfo\{(\d+):([^:}]*):([0-9a-fA-Fx]+)\}")


def _flags(text: str) -> int:
    try:
        return int(text, 0)
    except ValueError:
        return int(text, 10)


class Mdm:
    def __init__(self, adb: Adb) -> None:
        self.adb = adb

    def users(self) -> list[dict]:
        out = self.adb.shell("pm list users").out
        users = []
        for line in out.splitlines():
            match = USER_RE.search(line)
            if not match:
                continue
            flags = _flags(match.group(3))
            users.append({"id": int(match.group(1)), "name": match.group(2),
                          "flags": flags, "managed_profile": bool(flags & 0x30)})
        return users

    def detect(self) -> dict:
        a = self.adb
        a.ensure_device()
        owners = a.shell("dpm list-owners").out.strip()
        policy = a.shell("dumpsys device_policy").out
        admins = sorted({f"{m.group(1)}/{m.group(2)}" for m in COMPONENT_RE.finditer(policy)})
        packages = sorted({c.split("/")[0] for c in admins})
        return {"owners": owners, "admins": admins, "packages": packages,
                "users": self.users()}

    def remove(self, force_uninstall: bool = True, remove_profiles: bool = True,
               scrub: bool = False) -> list[Step]:
        a = self.adb
        det = self.detect()
        steps: list[Step] = [Step("detect owners", True,
                                  det["owners"][:200] or ", ".join(det["admins"]) or "none found")]

        for comp in det["admins"]:
            pkg = comp.split("/")[0]
            res = a.shell(f"dpm remove-active-admin --user 0 {comp}")
            steps.append(Step(f"remove-active-admin {comp}", res.ok,
                              (res.err or res.out).strip()[:180], res.code))
            if not res.ok:  # components without android:testOnly need the short form
                res = a.shell(f"dpm remove-active-admin {comp}")
                steps.append(Step(f"remove-active-admin (short) {comp}", res.ok,
                                  (res.err or res.out).strip()[:180], res.code))
            if force_uninstall:
                for cmd, label in (
                    (f"am force-stop {pkg}", "force-stop"),
                    (f"pm clear --user 0 {pkg}", "clear data"),
                    (f"pm uninstall -k --user 0 {pkg}", "uninstall --user 0"),
                    (f"pm uninstall {pkg}", "uninstall"),
                ):
                    res = a.shell(cmd)
                    steps.append(Step(f"{label} {pkg}", res.ok,
                                      (res.err or res.out).strip()[:140], res.code))

        if remove_profiles:
            for user in det["users"]:
                if user["managed_profile"] and user["id"] != 0:
                    res = a.shell(f"pm remove-user {user['id']}")
                    steps.append(Step(f"remove managed profile user {user['id']}", res.ok,
                                      (res.err or res.out).strip()[:140], res.code))

        if scrub:
            if a.is_root():
                bak = a.backup_path("mdm")
                a.su(f"mkdir -p {bak}")
                for path in ("/data/system/device_owner.xml",
                             "/data/system/device_policies.xml",
                             "/data/system/device_policies_version"):
                    res = a.su(f"cp -f {path} {bak}/ 2>/dev/null; rm -f {path}")
                    steps.append(Step(f"scrub {path}", True, f"removed -> {bak}", res.code))
                a.shell("reboot")
                steps.append(Step("reboot", a.wait_boot(300), "boot_completed"))
            else:
                steps.append(Step("root scrub", False, "no root (Magisk/su required)"))

        fresh = self.detect()
        clean = not fresh["admins"] and "owner" not in fresh["owners"].lower()
        steps.append(Step("verify owners", clean,
                          f"admins={fresh['admins'] or '[]'}"))
        return steps
