from __future__ import annotations

import argparse
import json
import sys

from .engine import JOBS, execute, render
from .transport import Adb, ToolError
from .wipe import CHAINS
from .error_manager import get_logger

logger = get_logger('TECHNOVA.cli')


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="technova", description="TECHNOVA phone-repair engine")
    p.add_argument("-s", "--serial", help="device serial (default: first online device)")
    p.add_argument("--adb", help="path to adb binary")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("-y", "--yes", action="store_true", help="skip destructive confirmation")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("devices")
    sub.add_parser("info")
    sub.add_parser("network", help="read-only SIM and cellular network diagnostics")
    sub.add_parser("network-unlock-check", help="check available SIM details and explain official carrier unlock route")
    sub.add_parser("chipset", help="identify chipset and modem properties")
    sub.add_parser("firmware", help="inspect firmware/build and verified-boot properties")
    sub.add_parser("profile", help="identify device brand family and official service route")
    sub.add_parser("connectivity", help="read-only Wi-Fi, IP route and DNS diagnostics")
    sub.add_parser("health", help="read-only battery, storage, memory and uptime summary")
    sub.add_parser("apps", help="list third-party package names without reading app data")
    sub.add_parser("diagnostics", help="run combined profile, chipset, firmware, network, connectivity and health diagnostics")
    sub.add_parser("security-status", help="read-only FRP, MDM, Knox and lock status")

    f = sub.add_parser("frp")
    f.add_argument("--aggressive", action="store_true", help="root scrub of account DBs")
    f.add_argument("--dry-run", action="store_true")

    m = sub.add_parser("mdm")
    m.add_argument("--aggressive", action="store_true", help="root scrub + reboot")
    m.add_argument("--keep-packages", action="store_true")
    m.add_argument("--keep-profiles", action="store_true")

    k = sub.add_parser("knox")
    k.add_argument("--at-port", help="COM7 or /dev/ttyUSB0 for AT fallback")
    k.add_argument("--set-state", help="state string to write, e.g. Normal")
    k.add_argument("--probe-only", action="store_true")


    w = sub.add_parser("wipe")
    w.add_argument("--chain", default="standard", choices=sorted(CHAINS))
    w.add_argument("--erase-only", action="store_true", help="erase instead of format")

    r = sub.add_parser("reset")
    r.add_argument("--chain", default="full", choices=sorted(CHAINS))
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.cmd == "devices":
        try:
            devices = Adb(adb_path=args.adb).devices()
        except ToolError as exc:
            logger.warning("ADB devices error: %s", exc)
            if args.json:
                print(json.dumps({
                    "ok": False,
                    "error": {"code": "ADB_ERROR", "message": str(exc)}
                }, indent=2, ensure_ascii=False))
            else:
                print(f"ADB ERROR: {exc}", file=sys.stderr)
            return 2

        if args.json:
            print(json.dumps({
                "ok": True,
                "devices": devices
            }, indent=2, ensure_ascii=False))
        else:
            if not devices:
                print("No ADB devices detected. Connect an authorized Android device and retry.")
            for d in devices:
                print(f"{d['serial']:<22} {d['state']:<12} {d.get('model', '')} {d.get('device', '')}")
        return 0

    if args.cmd == "info":
        try:
            adb = Adb(serial=args.serial, adb_path=args.adb)
            adb.ensure_device()
            info = adb.info()
        except ToolError as exc:
            logger.warning("ADB info error: %s", exc)
            message = str(exc)
            code = (
                "NO_AUTHORIZED_DEVICE"
                if "no authorized device" in message.lower()
                else "ADB_ERROR"
            )
            if args.json:
                print(json.dumps({
                    "ok": False,
                    "error": {"code": code, "message": message}
                }, indent=2, ensure_ascii=False))
            else:
                print(f"DEVICE ERROR: {message}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps({k: v for k, v in info.items() if k != "props"}, indent=2))
            return 0
        for key in ("serial", "brand", "model", "device", "android", "sdk",
                    "build", "security_patch", "slot", "boot_state"):
            print(f"{key:<16}{info.get(key)}")
        return 0

    if args.cmd in ("wipe", "reset") and not args.yes:
        try:
            answer = input(
                f"{args.cmd.upper()} on {args.serial or 'first device'} erases data. "
                "Continue? [y/N] "
            )
        except (EOFError, KeyboardInterrupt):
            print("Operation cancelled.", file=sys.stderr)
            return 1

        if answer.strip().lower() not in ("y", "yes"):
            print("Operation cancelled.")
            return 1

    opts = {k: v for k, v in vars(args).items()
            if k not in ("cmd", "serial", "adb", "json", "yes")}
    result = execute(args.cmd, serial=args.serial, adb_path=args.adb, **opts)
    print(render(result, json_out=args.json))
    return 0 if result.ok else 2


if __name__ == "__main__":
    sys.exit(main())
