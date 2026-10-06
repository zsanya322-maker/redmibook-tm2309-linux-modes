# Findings and validation

Recorded on 2026-10-06, XIAOMI TM2309, BIOS RMAMT6B0P0B0B,
Core Ultra 5 125H, EndeavourOS KDE, kernel 7.2.8-arch1-2.

## WMI driver

The Linux v7.2 base is included unmodified in `upstream/`. Its Git blob
and SHA256 are recorded in `evidence/source-provenance.json`.
Applying `patches/tm2309.patch` to that file reproduces the patched driver.

Control GUID: `B60BFB48-3E5B-49E4-A0E9-8CFFE1B3434B`.
Event GUID: `46C93E13-EE9B-4262-8488-563BCA757FEF`.
Firmware mode command: 8; GET/SET use the driver's existing WMI method.

On this BIOS:

- Mode 2 is Quiet, 1 is Balanced, 3 is Turbo, 4 is Geek/Fullspeed.
- Modes 0 and 1 both signal OEM value 0 to DTT. That does not establish
  equal fan behavior; fan behavior for mode 0 was not measured.
- GET echoes the function identifier; SET does not. The local quirk checks
  status and validates the function identifier only for GET.
- The generic AC type, fan/temperature and several keyboard-related commands
  are absent or do not represent the expected feature. Unsupported zero
  readings are not exposed as valid tachometer or temperature readings.
- Firmware mode 4 is an explicit, AC-only choice. It is not advertised
  as a fourth PPD logical profile, and its sysfs attribute is experimental.

The local helper has additional strict model/BIOS, kernel and module-version
checks. The published helpers differ from the original installed scripts
by these guards, license headers and installation paths. The kernel patch
and measurement data are unchanged.

## Original profiles and the 28 W observation

Quiet and Balanced already changed Intel CPU EPP/EPB before the local fix.
The original driver used mode 0 for Balanced; the local mapping uses 1.
On a later reproduction with the original module and thermald stopped,
Quiet and Balanced both showed MMIO PL1 28 W and MSR PL1 100 W while their
EPP and OEM mode differed.

The earliest historical measurement read MSR but not MMIO. Therefore we
cannot claim every pre-change condition was always capped at 28 W.
Identical limits also do not imply identical consumption or frequency
selection below the limit.

## Optional thermald change

After enabling stock thermald 2.5.13 in the investigation, it initialized
MSR PL1 from nominal 28 W PPCC. The separate local patch preserves the
existing MSR ceiling while firmware GDDV/adaptive policy controls MMIO.
It is scoped to the exact DMI/BIOS and `rapl_controller`.

The observed firmware policy ranges on AC were Quiet 25–45 W, Balanced
45–75 W, Turbo 55–75 W, and Geek 70–90 W, with additional thermal conditions.
Those ranges are observations of this firmware, not hardcoded settings in
the patch or promised budgets. Battery behavior was not validated.

## Four-button test

The original app's handlers were tested for all modes. WMI readback,
Intel DTT `odvp1`, CPU EPP and power limits were captured. Eight SHA256
CPU workers ran for at most six seconds per mode on AC, with an 85 °C
temperature cutoff. The cutoff was not reached. No new per-CPU thermal
throttle counter events were recorded in this test.

The sanitized record includes each mode, adaptive MMIO values, actual
mean CPU package power, maximum temperature and the Fullspeed → Turbo
transition. Before Fullspeed load the MMIO limit was 89 W, then 90 W
under load. Immediately after returning to Turbo it was 76.5 W: adaptation
does not have to settle instantly when the firmware code changes.

Quiet/Balanced/Turbo/Fullspeed actual means were approximately
18.47/43.50/42.41/46.67 W. This workload did not need each mode's full
budget. It was not a maximum performance comparison or an FPS benchmark.

## Not yet established

- Reliable fan RPM or fixed 100% fan operation.
- Sustained game or mixed CPU/GPU performance.
- Post-install reboot and selected-mode persistence.
- Suspend/resume and AC unplug/replug behavior.
- Other BIOS versions, models, CPUs or kernel branches.
- Exact pending upstream series compatibility; no `Tested-by` is claimed.

Automated repository tests use simulated filesystem data and mocked PPD.
They check guards and mode selection logic, not real firmware compatibility.

## Primary references

- [Linux v7.2 driver](https://github.com/torvalds/linux/blob/v7.2/drivers/platform/x86/bitland-mifs-wmi.c)
- [WMI device documentation](https://docs.kernel.org/wmi/devices/bitland-mifs-wmi.html)
- [Platform profile API](https://docs.kernel.org/userspace-api/sysfs-platform_profile.html)
- [Intel P-state / EPP](https://docs.kernel.org/admin-guide/pm/intel_pstate.html)
- [Intel thermald v2.5.13](https://github.com/intel/thermal_daemon/tree/v2.5.13)
- [Existing model discussion](https://lists.openwall.net/linux-kernel/2026/10/02/8)
- [Four-mode TM2307 follow-up](https://lists.openwall.net/linux-kernel/2026/10/02/47)
