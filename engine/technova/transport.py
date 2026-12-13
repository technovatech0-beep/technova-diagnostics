"""technova.transport — ADB / Fastboot engine (timeout, retries, parallel, su)."""
from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Sequence
from .error_manager import get_logger

logger = get_logger('TECHNOVA.transport')


class ToolError(RuntimeError):
    def __init__(self, cmd: Sequence[str], code: int, out: str, err: str) -> None:
        self.cmd, self.code, self.out, self.err = list(cmd), code, out, err
        msg = (err or out or "no output").strip()
        super().__init__(f"{' '.join(self.cmd)} -> exit {code}: {msg}")


@dataclass
class Result:
    cmd: list
    code: int
    out: str = ""
    err: str = ""
    duration: float = 0.0

    @property
    def ok(self) -> bool:
        return self.code == 0

    def lines(self) -> list[str]:
        return [l.strip() for l in self.out.splitlines() if l.strip()]

    def __str__(self) -> str:
        return self.out


@dataclass
class Step:
    name: str
    ok: bool
    detail: str = ""
    code: int = 0
    output: str = ""


_COMMON_PATHS = {
    "adb": [
        os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"),
        "/usr/lib/android-sdk/platform-tools/adb",
        "/opt/homebrew/bin/adb",
        "/usr/local/bin/adb",
    ],
    "fastboot": [
        os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\fastboot.exe"),
        "/usr/lib/android-sdk/platform-tools/fastboot",
        "/opt/homebrew/bin/fastboot",
        "/usr/local/bin/fastboot",
    ],
}


def find_tool(name: str, override: str | None = None) -> str | None:
    if override:
        return override
    env = os.environ.get(f"TECHNOVA_{name.upper()}")
    if env:
        return env
    hit = shutil.which(name)
    if hit:
        return hit
    for path in _COMMON_PATHS.get(name, []):
        if path and os.path.exists(path):
            return path
    return None


def _esc(s: str) -> str:
    return (s.replace("\\", "\\\\").replace('"', '\\"')
             .replace("$", "\\$").replace("`", "\\`"))


class Tool:
    """Subprocess wrapper: one binary, many calls, hard timeouts."""

    def __init__(self, name: str, binary: str | None = None) -> None:
        self.name = name
        self.binary = find_tool(name, binary)
        if not self.binary:
            raise ToolError([name], 127, "", f"{name} not found. Install Android platform-tools.")

    def run(self, *args, timeout: float = 30.0, retries: int = 0,
            check: bool = False, input_text: str | None = None) -> Result:
        cmd = [self.binary, *[str(a) for a in args]]
        res = Result(cmd, 1, "", "not executed")
        if not isinstance(timeout, (int, float)) or timeout <= 0:
            raise ValueError("timeout must be a positive number")
        if not isinstance(retries, int) or isinstance(retries, bool) or retries < 0:
            raise ValueError("retries must be a non-negative integer")

        for attempt in range(retries + 1):
            start = time.monotonic()
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                                      input=input_text, errors="replace")
                res = Result(cmd, proc.returncode, proc.stdout or "", proc.stderr or "",
                             time.monotonic() - start)
            except subprocess.TimeoutExpired as exc:
                raw = exc.stdout or ""
                out = raw if isinstance(raw, str) else raw.decode("utf-8", "replace")
                res = Result(cmd, 124, out, f"timeout after {timeout}s",
                             time.monotonic() - start)
            except FileNotFoundError as exc:
                res = Result(cmd, 127, "", str(exc), 0.0)
                logger.error("%s executable was not found", self.name)
            except OSError as exc:
                res = Result(cmd, 126, "", str(exc), time.monotonic() - start)
                logger.error("%s execution failed: %s", self.name, exc)
            except subprocess.SubprocessError as exc:
                res = Result(cmd, 1, "", str(exc), time.monotonic() - start)
                logger.error("%s subprocess failed: %s", self.name, exc)

            if res.ok or attempt == retries:
                break
            time.sleep(0.4 * (attempt + 1))
        if not res.ok:
            logger.warning("%s command failed with exit code %s", self.name, res.code)
        if check and not res.ok:
            raise ToolError(res.cmd, res.code, res.out, res.err)
        return res


class Adb:
    def __init__(self, serial: str | None = None, timeout: float = 30.0,
                 adb_path: str | None = None) -> None:
        self.tool = Tool("adb", adb_path)
        self.serial = serial or os.environ.get("ANDROID_SERIAL") or None
        self.timeout = timeout
        self._is_root: bool | None = None
        self._info: dict | None = None
        self._lock = threading.Lock()

    # ---------- low level ----------
    @property
    def _prefix(self) -> list[str]:
        return ["-s", self.serial] if self.serial else []

    def run(self, *args, timeout: float | None = None, check: bool = False,
            retries: int = 0) -> Result:
        return self.tool.run(*self._prefix, *args,
                             timeout=self.timeout if timeout is None else timeout,
                             check=check, retries=retries)

    def shell(self, command: str, timeout: float | None = None,
              check: bool = False, retries: int = 0) -> Result:
        return self.run("shell", command, timeout=timeout, check=check, retries=retries)

    def script(self, commands: Sequence[str], timeout: float | None = None,
               root: bool = False) -> Result:
        """One ADB round-trip for many device commands (changu kwambiri)."""
        body = " ; ".join(c.strip().rstrip(";") for c in commands if c.strip())
        return self.su(body, timeout=timeout) if root else self.shell(body, timeout=timeout)

    def su(self, command: str, timeout: float | None = None) -> Result:
        timeout = self.timeout if timeout is None else timeout
        quoted = _esc(command)
        res = Result(["su"], 1, "", "not executed")
        for candidate in (f'su -c "{quoted}"', f'su 0 sh -c "{quoted}"',
                          f'su root sh -c "{quoted}"'):
            res = self.shell(candidate, timeout=timeout)
            if res.ok:
                return res
        return res

    # ---------- device state ----------
    def devices(self) -> list[dict]:
        res = self.tool.run("devices", "-l")
        if not res.ok:
            raise ToolError(res.cmd, res.code, res.out, res.err)
        out: list[dict] = []
        for line in res.lines()[1:]:
            parts = line.split()
            if len(parts) < 2:
                continue
            props = dict(p.split(":", 1) for p in parts[2:] if ":" in p)
            out.append({"serial": parts[0], "state": parts[1], **props})
        return out

    def ensure_device(self) -> str:
        devs = self.devices()
        if self.serial:
            match = [d for d in devs if d["serial"] == self.serial]
            if not match:
                raise ToolError(["adb"], 1, "", f"device {self.serial} not attached")
            if match[0]["state"] != "device":
                raise ToolError(["adb"], 2, "", f"device {self.serial} state={match[0]['state']}")
            return self.serial
        online = [d for d in devs if d["state"] == "device"]
        if not online:
            seen = ", ".join(f"{d['serial']}:{d['state']}" for d in devs) or "none"
            raise ToolError(["adb"], 3, "", f"no authorized device (found: {seen})")
        self.serial = online[0]["serial"]
        return self.serial

    def info(self, refresh: bool = False) -> dict:
        if self._info and not refresh:
            return self._info
        self.ensure_device()
        props: dict[str, str] = {}
        prop_result = self.shell("getprop", check=True)
        for line in prop_result.out.splitlines():
            line = line.strip()
            if not line.startswith("[") or "]: [" not in line:
                continue
            key, val = line[1:].split("]: [", 1)
            props[key] = val.rstrip("]")

        def g(*keys: str, default: str = "") -> str:
            for k in keys:
                if props.get(k):
                    return props[k]
            return default

        sdk_text = g("ro.build.version.sdk", default="0")
        try:
            sdk_value = int(sdk_text or "0")
        except (TypeError, ValueError):
            logger.warning("Device returned an invalid Android SDK value")
            sdk_value = 0

        info = {
            "serial": self.serial,
            "brand": g("ro.product.brand"),
            "manufacturer": g("ro.product.manufacturer"),
            "model": g("ro.product.model", "ro.product.vendor.model"),
            "device": g("ro.product.device"),
            "android": g("ro.build.version.release"),
            "sdk": sdk_value,
            "build": g("ro.build.display.id"),
            "security_patch": g("ro.build.version.security_patch"),
            "bootloader": g("ro.bootloader"),
            "slot": g("ro.boot.slot_suffix"),
            "boot_state": g("ro.boot.verifiedbootstate", "ro.boot.flash.locked"),
            "props": props,
        }
        self._info = info
        return info

    def wait_boot(self, timeout: float = 240) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            result = self.shell("getprop sys.boot_completed", timeout=10)
            if result.ok and result.out.strip() == "1":
                return True
            time.sleep(2)
        return False

    def is_root(self) -> bool:
        if self._is_root is not None:
            return self._is_root
        result = self.shell("id -u")
        root = result.ok and result.out.strip() == "0"
        if not root:
            res = self.shell("su -c id -u")
            root_lines = res.out.strip().splitlines()
            root = res.ok and bool(root_lines) and root_lines[-1].strip() == "0"
        self._is_root = root
        return root

    def backup_path(self, tag: str) -> str:
        return f"/sdcard/technova/backups/{time.strftime('%Y%m%d-%H%M%S')}_{tag}"

    def batch(self, commands: Sequence[str], workers: int = 4,
              timeout: float = 15) -> list[Result]:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            return list(pool.map(lambda c: self.shell(c, timeout=timeout), commands))


class Fastboot:
    def __init__(self, serial: str | None = None, binary: str | None = None) -> None:
        self.tool = Tool("fastboot", binary)
        self.serial = serial

    @property
    def _prefix(self) -> list[str]:
        return ["-s", self.serial] if self.serial else []

    def run(self, *args, timeout: float = 180, check: bool = False) -> Result:
        return self.tool.run(*self._prefix, *args, timeout=timeout, check=check)

    def devices(self) -> list[str]:
        result = self.tool.run("devices")
        if not result.ok:
            raise ToolError(result.cmd, result.code, result.out, result.err)
        return [
            line.split()[0]
            for line in result.lines()
            if len(line.split()) >= 2 and line.split()[-1] == "fastboot"
        ]

    def wait(self, timeout: float = 60) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.devices():
                return True
            time.sleep(1.5)
        return False

    def getvar(self, name: str) -> str:
        res = self.run("getvar", name, timeout=15)
        for line in (res.out + res.err).splitlines():
            if f"{name}:" in line:
                return line.split(f"{name}:", 1)[1].strip()
        return ""

    def erase(self, part: str) -> tuple[bool, str]:
        res = self.run("erase", part)
        text = (res.out + res.err).strip()
        return res.ok and "failed" not in text.lower(), text
