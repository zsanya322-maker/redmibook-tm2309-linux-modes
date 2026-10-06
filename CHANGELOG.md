# Changelog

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
