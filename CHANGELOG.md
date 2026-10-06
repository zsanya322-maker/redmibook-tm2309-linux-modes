# Changelog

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
