# TECHNOVA expansion (v1.2.0)

This release adds integrated, read-only diagnostics while retaining the original TECHNOVA modules and their existing command names.

## Integrated diagnostic modules

- `network.py`: SIM state, operator, radio, mobile-data and baseband facts; APN inventory excludes credential columns. Carrier/SIM-lock status remains unknown unless the OEM/carrier provides an authoritative result.
- `connectivity.py`: read-only Wi-Fi summary, IP routes and DNS properties.
- `health.py`: battery status, `/data` storage summary, memory summary and uptime.
- `apps.py`: third-party package names only; it does not read app data, credentials or private files.
- `chipset.py`: probable Qualcomm, MediaTek, Exynos and UNISOC identification from device properties.
- `firmware.py`: build fingerprint, Android release, security patch, verified-boot, slot and bootloader inventory. It does not flash firmware.
- `profiles.py`: brand-family recognition and official manufacturer service guidance.

## Commands

Run from `TECHNOVA/engine`:

```bash
python -m technova devices
python -m technova info
python -m technova network
python -m technova network-unlock-check
python -m technova connectivity
python -m technova health
python -m technova apps
python -m technova chipset
python -m technova firmware
python -m technova profile
python -m technova diagnostics
```

Add `--json` for structured output and `-s SERIAL` to select a particular authorized ADB device. `diagnostics` runs the combined profile, chipset, firmware, cellular network, connectivity, health and third-party package inventory checks.

## Carrier/network unlock

TECHNOVA can collect available SIM/network facts and explain how the device owner can request an eligibility check from the original carrier or OEM. It does not bypass carrier restrictions, alter IMEI/device identifiers, or write modem NV/EFS data. ADB does not expose a reliable universal carrier-lock status on every Android build.

## Preservation and safety

- Existing source modules and command names are retained; new diagnostics are additive.
- The new modules are read-only. They do not toggle radio settings, change APNs, flash firmware, wipe data or alter security policy.
- Existing legacy reset/wipe/security modules have not been expanded or invoked during testing. Data-erasing operations require clear owner authorization and can permanently destroy data.
- Run `python -m unittest discover -s tests -v` for the standard-library regression suite. `pytest` can also discover the existing `test_expansion.py` checks when installed.

## Release note

Version `1.2.0` adds connectivity, device-health and third-party-app inventory modules, and includes them in the combined diagnostics job.
