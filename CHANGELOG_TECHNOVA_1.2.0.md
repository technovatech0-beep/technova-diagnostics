# TECHNOVA 1.2.0 — integrated diagnostics expansion

- Added read-only device health diagnostics (battery, `/data` storage, memory, uptime).
- Added read-only connectivity diagnostics (Wi-Fi summary, IP routes, DNS).
- Added third-party Android package-name inventory; no app-private data is accessed.
- Integrated these modules into the combined `diagnostics` job and CLI.
- Improved the `devices` command message when no ADB device is detected.
- Retained prior module files and legacy command names.
- Bundled the original source archive under `BACKUP/`.
- Regression verification: 6 standard-library tests passed; Python compilation passed.
