"""FRP bypass: setup-wizard flags, wizard neutralization, optional root scrub, fastboot erase."""
from __future__ import annotations

import json
import time

from .transport import Adb, Fastboot, Step

# (namespace, key, value) — idempotent version of the classic content-insert tricks
FRP_FLAGS = [
    ("global", "device_provisioned", "1"),
    ("secure", "user_setup_complete", "1"),
    ("secure", "tv_user_setup_complete", "1"),
    ("global", "setup_wizard_has_run", "1"),
]


class Frp:
    def __init__(self, adb: Adb) -> None:
        self.adb = adb

    # ---------- probe ----------
    def detect(self) -> dict:
        a = self.adb
        a.ensure_device()
        flags: dict[str, str] = {}
        for ns, key, _ in FRP_FLAGS:
            res = a.shell(f"settings get {ns} {key}")
            flags[key] = res.out.strip() if res.ok else "?"

        packages = a.shell("pm list packages -e").out
        return {
            "flags": flags,
            "provisioned": flags.get("device_provisioned") == "1"
                           and flags.get("user_setup_complete") == "1",
            "setupwizard_enabled": "com.google.android.setupwizard" in packages,
            "gms_present": "com.google.android.gms" in packages,
            "model": a.info()["model"],
            "android": a.info()["android"],
        }

    # ---------- stages ----------
    def clear_flags(self) -> list[Step]:
        a, steps = self.adb, []
        for ns, key, val in FRP_FLAGS:
            res = a.shell(f"settings put {ns} {key} {val}")
            steps.append(Step(f"settings put {ns} {key} {val}", res.ok,
                              (res.err or res.out).strip()[:160], res.code))
        # fallback for ROMs where `settings` writes are restricted
        fallback = [
            "content update --uri content://settings/secure --bind value:s:1 "
            "--where \"name='user_setup_complete'\"",
            "content update --uri content://settings/global --bind value:s:1 "
            "--where \"name='device_provisioned'\"",
        ]
        for cmd in fallback:
            res = a.shell(cmd)
            steps.append(Step("content update fallback", res.ok,
                              (res.err or res.out).strip()[:120], res.code))
        return steps

    def neutralize_setup_wizard(self) -> list[Step]:
        a, steps = self.adb, []
        plan = [
            ("pm clear --user 0 com.google.android.setupwizard", "clear setup-wizard data"),
            ("pm disable-user --user 0 com.google.android.setupwizard", "disable setup-wizard"),
            ("am start -a android.intent.action.MAIN -c android.intent.category.HOME",
             "return to launcher"),
        ]
        for cmd, label in plan:
            res = a.shell(cmd)
            steps.append(Step(label, res.ok, (res.err or res.out).strip()[:160], res.code))
        return steps

    def root_scrub(self) -> list[Step]:
        """Needs su/Magisk. Only accounts are removed — user data stays."""
        a = self.adb
        if not a.is_root():
            return [Step("root scrub", False, "no root (enable Magisk/su)")]
        bak = a.backup_path("frp")
        steps = [Step("backup dir", True, bak)]
        steps[-1].code = a.su(f"mkdir -p {bak}").code
        targets = [
            "/data/system_ce/0/accounts_ce.db", "/data/system_ce/0/accounts_ce.db-journal",
            "/data/system_de/0/accounts_de.db", "/data/system_de/0/accounts_de.db-journal",
        ]
        for path in targets:
            res = a.su(f"cp -f {path} {bak}/ 2>/dev/null; rm -f {path}")
            steps.append(Step(f"scrub {path}", res.ok, "(backed up)", res.code))
        res = a.su("rm -rf /data/data/com.google.android.gsf/databases/*")
        steps.append(Step("scrub GSF databases", res.ok, "", res.code))
        return steps

    def fastboot_erase(self, parts: tuple[str, ...] = ("frp", "persistent")) -> list[Step]:
        a = self.adb
        steps = [Step("reboot bootloader", True, "sent", a.shell("reboot bootloader").code)]
        time.sleep(2)
        fb = Fastboot(a.serial)
        if not fb.wait(60):
            steps.append(Step("fastboot", False, "device did not enter bootloader"))
            return steps
        for part in parts:
            ok, text = fb.erase(part)
            steps.append(Step(f"fastboot erase {part}", ok, text[:160]))
        fb.run("reboot")
        steps.append(Step("wait boot", a.wait_boot(300), "boot_completed"))
        return steps

    def _verify(self) -> tuple[bool, str]:
        det = self.detect()
        return det["provisioned"], (
            f"device_provisioned={det['flags'].get('device_provisioned')} "
            f"user_setup_complete={det['flags'].get('user_setup_complete')}")

    # ---------- pipeline ----------
    def run(self, mode: str = "auto", aggressive: bool = False,
            dry_run: bool = False) -> list[Step]:
        a = self.adb
        a.ensure_device()
        if dry_run:
            return [Step("detect", True, json.dumps(self.detect(), indent=2)[:900])]
        steps: list[Step] = []
        if mode in ("auto", "adb"):
            steps += self.clear_flags()
            steps += self.neutralize_setup_wizard()
        if aggressive:
            steps += self.root_scrub()
        if mode == "fastboot":
            steps += self.fastboot_erase()
        ok, detail = self._verify()
        steps.append(Step("verify FRP", ok, detail))
        return steps
