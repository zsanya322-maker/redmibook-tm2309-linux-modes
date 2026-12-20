# Changelog

## 0.1.2 — 2026-12-20

Linux 7.3 support for the RedmiBook Pro 16 2024 (TM2309, BIOS `RMAMT6B0P0B0B`).

- **Kernel compatibility.** DKMS now builds on Linux 7.2.x and 7.3.x. The previous 7.2-only rule could leave all six controls unavailable after a kernel upgrade. The standard profile controller, Fullspeed helper and preset helper now check the same kernel series and require module `0.1.1-tm2309`.
- **Desktop app.** When the firmware mode interface is missing, the app explains that the driver needs a compatible build. An unknown firmware code is displayed separately. Long status messages wrap.
- **Arch packaging.** The app package is `0.1.2-1` and the DKMS source version is `0.1.1`. Updated the package checksums, module directory, driver patch and `.SRCINFO`. [Upgrade instructions](docs/INSTALL.md#software-presets-and-package-upgrades) cover restoring active presets and checking the loaded module.
- **Verification.** Added four tests for the kernel checks. All 48 hardware-free tests pass. See [validation](docs/VALIDATION.md) for mode transitions on 7.3.4 and build and read-only checks on 7.3.9.
- **Unchanged behavior.** The saved Linux 7.2 driver base matches the 7.3.4 source. The four OEM codes, Ultra Economy and Cool settings, AC restrictions and optional thermald patch are unchanged. Linux 6.18 LTS and 7.4+ remain outside the supported range.

## 0.1.1 — 2026-10-06

- Add separate Ultra Economy and Cool buttons, preserving all four OEM modes.
- Cool uses Turbo, with conservative 35 W / 40 W package limits; never Fullspeed.
- Save and restore preset-owned settings with an on-demand watchdog.
- Respect external settings; cancel Cool on AC disconnect.
- Add simulated rollback/transition tests, packaged helper/unit paths, and updated Arch packaging.
- Record separate adaptive Cool and Ultra Economy proposals in ROADMAP.md; automation is not implemented.
- Keep the driver/DKMS module version at 0.1.0; no driver or thermald behavior changes.
- No automatic software-preset activation at boot; gaming benefit remains experimental.

## 0.1.0 — 2026-10-06

- Publish the existing TM2309/BIOS-specific WMI driver workaround.
- Include Quiet, Balanced, Turbo and explicit AC-only Fullspeed controls.
- Preserve PPD no-op handling for Fullspeed → Turbo and legacy Balanced.
- Prepare reproducible Arch DKMS/app and optional thermald package recipes.
- Use system-owned helper paths and stricter public helper preflight guards.
- Include original driver provenance, reviewable patches, sanitized measured
  results, Russian/English documentation and hardware-free checks.

This source release does not migrate the original user's installed files
and does not establish reboot/suspend/AC-transition compatibility.
