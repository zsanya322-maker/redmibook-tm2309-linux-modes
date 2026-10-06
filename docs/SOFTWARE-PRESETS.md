# Software presets — v0.1.1

The six-button app retains the four OEM modes and adds two independent software presets. These presets are **fixed**, not adaptive temperature or FPS controllers. Planned automation is recorded separately in [ROADMAP.md](../ROADMAP.md).

| Preset | OEM mode | Additional control | Power source |
|---|---|---|---|
| Ultra Economy / Ультраэкономия | Quiet (2) | CPU Turbo Boost disabled through intel_pstate/no_turbo | AC or battery |
| Cool / Прохладный (experimental) | Turbo (3) | Package MSR PL1 at most 35 W; PL2 at most 40 W; existing lower limits respected | AC only |

Cool does not use Fullspeed. Package limits cover the CPU/SoC with integrated graphics; they are not a dedicated GPU fan or VRAM setting. Temperature protections and the existing thermald/MMIO policy remain active. Reliable fan RPM and independent fan PWM control are unavailable on the tested BIOS.

## Ownership and lifecycle

The root helper saves original values before applying a preset. It verifies the exact model, BIOS, kernel series and driver version. The on-demand service checks state about every two seconds without constantly rewriting settings. It cancels the preset after an external OEM mode or controlled-setting change, preserving external edits. Cool is cancelled on AC disconnect and selects Quiet.

Selecting an ordinary mode in the app first removes preset-owned changes. Cool leaves its aggressive OEM profile before restoring higher original power limits. Ultra's disabled Boost is restored before selecting Cool, so the presets do not mix their settings. Returning values are written only when the current value still equals the preset-owned target.

The preset continues after closing the GUI. The service is not enabled at boot and presets are not automatically reselected after reboot. Suspend/resume and complete crash-recovery hardware validation remain pending. Choosing the same underlying logical profile through KDE can be a no-op; use the ordinary Turbo/Quiet button in this app to explicitly leave its matching software preset.

The package installs the helper under /usr/lib/redmibook-tm2309 and a systemd unit under /usr/lib/systemd/system. Runtime state is root-owned under /run/redmibook-presets. No passwordless polkit rule is installed. See [installation/removal](INSTALL.md) before upgrading or removing a running preset.

## Existing hardware checks — original manual installation

On 2026-10-06, the original test laptop verified Ultra, Ultra-to-Cool, Cool-to-Quiet, and external transitions to Balanced, including restoration of original settings. These checks used the manually installed helper, not an installed package from this source release. Simulated tests additionally exercise rollback, preset isolation, lower pre-existing limits and external ownership.

A short AC gaming comparison used Find The Needle Demo, an unchanged scene/camera, and 60 seconds per preset; the last 30 seconds were summarized:

| Mode | Mean package power | Mean CPU package temperature | Median Arc frequency |
|---|---:|---:|---:|
| Cool | 34.99 W | 66.93 C | 1900 MHz |
| Balanced | 46.30 W | 73.93 C | 2200 MHz |
| Turbo | 46.61 W | 72.33 C | 2200 MHz |

This is a preliminary observation on one machine, not a sustained equilibrium test or an optimal tuning result. The user reported a 60 FPS cap and fluctuations around 45–60 FPS, but no per-mode FPS/frametime trace was recorded. Equal gaming performance is not established. Fan RPM/noise was not measured. The difference in Arc frequency may indicate a performance cost. No new temperature-throttling events were observed in that short pass.

The verified local PL1 averaging window was about 27.98 seconds. A limit is not instantaneous power consumption and should not be interpreted as a guaranteed temperature.
