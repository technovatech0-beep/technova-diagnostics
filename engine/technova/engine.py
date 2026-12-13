

"""Job orchestrator: one JSON contract for the TECHNOVA UI."""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from typing import Callable

from .transport import Adb, Step, ToolError
from .error_manager import get_logger

logger = get_logger('TECHNOVA.engine')


@dataclass
class JobResult:
    job: str
    serial: str
    ok: bool
    duration: float
    steps: list[Step] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"job": self.job, "serial": self.serial, "ok": self.ok,
                "duration": round(self.duration, 2),
                "steps": [asdict(s) for s in self.steps], "meta": self.meta}


JOBS: dict[str, Callable[[Adb, dict], list[Step]]] = {}


def job(name: str):
    def deco(fn):
        JOBS[name] = fn
        return fn
    return deco


@job("frp")
def _frp(adb, o):
    from .frp import Frp
    return Frp(adb).run(aggressive=o.get("aggressive", False),
                        dry_run=o.get("dry_run", False))


@job("mdm")
def _mdm(adb, o):
    from .mdm import Mdm
    return Mdm(adb).remove(force_uninstall=not o.get("keep_packages"),
                           remove_profiles=not o.get("keep_profiles"),
                           scrub=o.get("aggressive", False))


@job("knox")
def _knox(adb, o):
    from .knox import Knox
    return Knox(adb, at_port=o.get("at_port")).clear(
        set_state=o.get("set_state"), probe_only=o.get("probe_only", False))


@job("lock")
def _lock(adb, o):
    from .lockscreen import LockScreen
    return LockScreen(adb).clear(password=o.get("password"), new_pin=o.get("new_pin"),
                                 aggressive=o.get("aggressive", False),
                                 twrp=o.get("twrp", False))


@job("wipe")
def _wipe(adb, o):
    from .wipe import Wipe
    return Wipe(adb).wipe(chain=o.get("chain", "standard"),
                          format_userdata=not o.get("erase_only", False))


@job("network")
def _network(adb, o):
    from .network import NetworkDiagnostics
    return NetworkDiagnostics(adb).run()


@job("network-unlock-check")
def _network_unlock_check(adb, o):
    from .network import NetworkDiagnostics
    report = NetworkDiagnostics(adb).detect()
    return [
        Step("SIM state", True, report.get("sim_state") or "not reported"),
        Step("SIM operator", True, report.get("sim_operator") or "not reported"),
        Step("carrier lock status", True, report["sim_lock_status"]),
        Step("carrier unlock route", True,
             "Request an eligibility check and unlock from the original carrier/OEM. "
             "No carrier restriction or device identifier is modified."),
    ]


@job("chipset")
def _chipset(adb, o):
    from .chipset import ChipsetDiagnostics
    return ChipsetDiagnostics(adb).run()


@job("firmware")
def _firmware(adb, o):
    from .firmware import FirmwareDiagnostics
    return FirmwareDiagnostics(adb).run()


@job("profile")
def _profile(adb, o):
    from .profiles import DeviceProfile
    return DeviceProfile(adb).run()


@job("health")
def _health(adb, o):
    from .health import DeviceHealth
    return DeviceHealth(adb).run()


@job("connectivity")
def _connectivity(adb, o):
    from .connectivity import ConnectivityDiagnostics
    return ConnectivityDiagnostics(adb).run()


@job("apps")
def _apps(adb, o):
    from .apps import AppInventory
    return AppInventory(adb).run()


@job("diagnostics")
def _diagnostics(adb, o):
    steps: list[Step] = []
    for name in ("profile", "chipset", "firmware", "network", "connectivity", "health", "apps"):
        steps.extend(JOBS[name](adb, o))
    return steps


@job("security-status")
def _security_status(adb, o):
    """Read-only status checks; does not change device security settings."""
    import json
    from .frp import Frp
    from .mdm import Mdm
    from .knox import Knox
    from .lockscreen import LockScreen

    checks = (
        ("FRP", Frp(adb).detect),
        ("MDM", Mdm(adb).detect),
        ("Knox", Knox(adb).detect),
        ("Lock screen", LockScreen(adb).detect),
    )
    steps = []
    for label, detect in checks:
        try:
            report = detect()
            detail = json.dumps(report, ensure_ascii=False, default=str)
            steps.append(Step(f"{label} status", True, detail[:1200]))
        except Exception as exc:
            steps.append(Step(f"{label} status", False,
                              f"{type(exc).__name__}: {exc}"))

    steps.append(Step(
        "Wipe status", True,
        "No wipe was started. Wipe requires a separate owner-authorized process."
    ))
    steps.append(Step(
        "Reset status", True,
        "Status only. No reset or security changes were started."
    ))
    return steps


@job("reset")
def _reset(adb, o):
    steps: list[Step] = []
    for name in ("frp", "mdm", "knox", "lock"):
        steps += JOBS[name](adb, {})
    steps += JOBS["wipe"](adb, {"chain": o.get("chain", "full")})
    return steps


def execute(job_name: str, serial: str | None = None,
           adb_path: str | None = None, **opts) -> JobResult:
    start = time.monotonic()

    if job_name not in JOBS:
        return JobResult(
            job_name, serial or "", False, 0.0,
            [Step("job", False,
                  f"Unknown job: {job_name}. Available: {sorted(JOBS)}")]
        )

    try:
        adb = Adb(serial=serial, adb_path=adb_path)
        adb.ensure_device()
        info = adb.info()
        steps = JOBS[job_name](adb, opts)

        if not steps:
            logger.warning("Job %s returned no steps", job_name)
            return JobResult(
                job_name, adb.serial or "", False,
                time.monotonic() - start,
                [Step("result", False, "Job returned no results.")]
            )

        return JobResult(
            job_name, adb.serial or "",
            all(step.ok for step in steps),
            time.monotonic() - start,
            steps,
            {
                "model": info.get("model", ""),
                "android": info.get("android", ""),
                "build": info.get("build", ""),
            },
        )

    except ToolError as exc:
        logger.warning("Tool error in %s: %s", job_name, exc)
        return JobResult(
            job_name, serial or "", False, time.monotonic() - start,
            [Step("device/tool", False, str(exc), code=exc.code)]
        )

    except Exception as exc:
        logger.exception("Unexpected error in job %s", job_name)
        return JobResult(
            job_name, serial or "", False, time.monotonic() - start,
            [Step("internal", False, f"{type(exc).__name__}: {exc}")]
        )

def render(result: JobResult, json_out: bool = False) -> str:
    if json_out:
        return json.dumps(result.as_dict(), indent=2, ensure_ascii=False)
    head = (f"TECHNOVA :: {result.job} -> {result.serial or '?'} "
            f"({result.meta.get('model', '?')}, Android {result.meta.get('android', '?')})")
    lines = [head, "-" * 70]
    for s in result.steps:
        mark = "OK  " if s.ok else "FAIL"
        lines.append(f"[{mark}] {s.name}" + (f"  :: {s.detail}" if s.detail else ""))
    lines += ["-" * 70,
              f"RESULT: {'PASS' if result.ok else 'PARTIAL/FAIL'} in {result.duration:.1f}s"]
    return "\n".join(lines)
