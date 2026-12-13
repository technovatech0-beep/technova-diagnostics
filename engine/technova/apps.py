"""Read-only inventory of installed third-party Android package names."""
from __future__ import annotations
from .transport import Adb, Step


class AppInventory:
    def __init__(self, adb: Adb) -> None:
        self.adb = adb

    def detect(self) -> dict:
        self.adb.ensure_device()
        result = self.adb.shell("pm list packages -3", timeout=20)
        if not result.ok:
            return {"count": 0, "packages": [], "available": False,
                    "note": result.err.strip() or "Package inventory is not available."}
        packages = sorted({line.split(":", 1)[-1].strip()
                           for line in result.out.splitlines()
                           if line.strip().startswith("package:")})
        return {"count": len(packages), "packages": packages[:300],
                "available": True,
                "truncated": len(packages) > 300,
                "note": "Package names only; app data, credentials and private files are not read."}

    def run(self) -> list[Step]:
        report = self.detect()
        steps = [Step("third-party apps", report["available"],
                      f"{report['count']} package(s) found")]
        steps.extend(Step("package", True, name) for name in report["packages"])
        if report.get("truncated"):
            steps.append(Step("inventory", True, "Output limited to the first 300 package names."))
        steps.append(Step("privacy", True, report["note"]))
        return steps
