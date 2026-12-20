# RedmiBook TM2309 Linux Modes

Four firmware modes plus two optional software presets for **Xiaomi RedmiBook Pro 16 2024 / TM2309**,
with a small PyQt6 desktop app, a model-specific WMI driver workaround,
and an optional Intel thermald workaround for Arch Linux / EndeavourOS.

**[Русская документация → README.ru.md](README.ru.md)**

![Six-button app, read-only preview on the test laptop](docs/app-preview.png)

This is an experimental community project, not an official Xiaomi, Arch,
EndeavourOS or Linux kernel release. The firmware mode changes were verified
on one laptop. Reboot, suspend/resume and AC/DC transition testing remains
incomplete. The app is installed on the original test laptop; the Arch
packages here provide a reproducible packaging path and have not replaced
that laptop's existing manual installation.

## Supported configuration

| Component | Verified value |
|---|---|
| Laptop / board | Xiaomi RedmiBook Pro 16 2024 / `XIAOMI`, `TM2309` |
| BIOS | **`RMAMT6B0P0B0B`** |
| CPU / graphics | Intel Core Ultra 5 125H / integrated Intel Arc |
| Distribution / desktop | EndeavourOS, KDE Plasma |
| Hardware checks | `7.2.8-arch1-2` (original), `7.3.4-arch1-1` (mode changes), `7.3.9-arch1-1` (read-only) |
| DKMS build range | `7.2.x` / `7.3.x`; individual releases are not all verified |
| Related versions | power-profiles-daemon 0.30; thermald 2.5.13; PyQt6 6.11 and 6.12.1 |

**LTS 6.18 and kernels 7.4+ are not supported by this version.** A successful
DKMS build does not establish hardware compatibility. Do not loosen the
model/BIOS or kernel guards just to try a different machine.

## What it does

| App button | Firmware code | Intel DTT `odvp1` | Selection path |
|---|---:|---:|---|
| Quiet / Тихий | 2 | 2 | PPD `power-saver` |
| Balanced / Баланс | 1 | 0 | PPD `balanced` |
| Turbo / Турбо | 3 | 1 | PPD `performance` |
| Fullspeed / Geek | 4 | 4 | PPD performance + explicit driver control, AC only |

- Reads the firmware mode back after changing it.
- Handles PPD skipping a write when its logical profile is unchanged:
  Fullspeed and Turbo both appear as `performance` to PPD.
- Shows CPU package temperature and adaptive power **limits**, not current
  power consumption. The CPU reading is not an Intel Arc temperature sensor.
- Uses firmware WMI commands, not raw EC writes or manual fan PWM control.
- Hides unsupported fan/temperature/keyboard interfaces on the matched BIOS.
- The GUI runs only while open. The package does not autostart the GUI or
  force a preferred mode at boot.

**Fullspeed does not mean verified 100% fan RPM.** The tested firmware fan
RPM command is unsupported. The firmware remains responsible for cooling;
this project does not disable thermal protections.

## Additional software presets

- **Ultra economy**: OEM Quiet (2), CPU Turbo Boost disabled.
- **Cool (experimental)**: OEM Turbo (3), package MSR PL1 capped at 35 W and PL2 at 40 W; AC only. Existing lower limits are respected. This preset does not use Fullspeed.

Both are separate buttons; the original four OEM modes retain their meaning. Limits apply to the CPU/SoC package, not dedicated GPU VRAM. MMIO/DTT, thermald and thermal protections remain active. Sustained gaming temperature and FPS benefits are not yet established.

The privileged controller saves previous settings. Its on-demand `redmibook-presets.service` keeps the selected preset active after closing the window and cancels it within about two seconds after an external OEM mode or controlled-setting change. External edits are respected, not repeatedly overwritten. Disconnecting AC cancels Cool and selects Quiet. Selecting an ordinary mode inside the app first removes preset-owned changes. Admin authentication is required for preset entry/exit.

The service is not enabled at boot; software presets are not automatically reselected after reboot. Suspend/resume remains unverified. Root-owned runtime state is stored under `/run/redmibook-presets`. These are fixed presets, not adaptive temperature/FPS controllers. See the [development roadmap (Russian)](ROADMAP.md) and [preset details](docs/SOFTWARE-PRESETS.md).

## Kernel update — v0.1.2

The previous release only built its driver on Linux 7.2.x. **v0.1.2** restores all six controls on 7.3.x and retains 7.2.x support. The app and helpers expect module `0.1.1-tm2309`. If the driver interface is missing after an update, the app disables the buttons and explains what to check.

KDE still offers three profiles. The app adds explicit Fullspeed and the two fixed presets. The firmware mode codes and power limits are unchanged.

[Release notes](CHANGELOG.md) · [Upgrade guide](docs/INSTALL.md#software-presets-and-package-upgrades) · [Test results](docs/VALIDATION.md)

## Installation

Read **[the installation and removal guide](docs/INSTALL.md)** first.
Check that your machine, BIOS and running kernel match the table above.

On a supported, fresh Arch/EndeavourOS installation:

```sh
sudo pacman -S --needed base-devel git dkms linux-headers python-pyqt6 power-profiles-daemon polkit
git clone https://github.com/zsanya322-maker/redmibook-tm2309-linux-modes.git
cd redmibook-tm2309-linux-modes
git checkout v0.1.2
makepkg -si
```

The installed headers must match a supported 7.2.x or 7.3.x kernel. On Arch's moving
repositories, blindly installing today's `linux-headers` may not meet that
requirement; this project does not recommend a partial system upgrade.

Use your existing power-profiles-daemon service, then reboot into the
supported kernel after installing the DKMS package. Open **RedmiBook —
power modes / RedmiBook — режимы питания**, or run `redmibook-modes`.
Fullspeed prompts for administrator authorization through polkit.

The Fullspeed helper is installed under `/usr/lib/redmibook-tm2309`; it accepts
only `enable`, validates the exact DMI/BIOS, kernel series and driver
version, and requires connected AC power. There is no passwordless rule.

If you already have the original manual installation, consult the migration
section instead of overwriting its files or forcing pacman through conflicts.

## Optional thermald workaround

The driver selects firmware modes. Intel DTT/thermald separately manages
adaptive power limits. On the tested configuration, thermald 2.5.13 initialized
MSR PL1 from a nominal 28 W PPCC value, masking higher MMIO limits.

`thermald-tm2309.patch` avoids that initialization **only on this exact BIOS**
for `rapl_controller`, preserving the existing firmware MSR ceiling and
adaptive MMIO thermal policy. It does not hardcode four wattages. This is
a local workaround that still needs independent upstream review.

An optional package is provided via `PKGBUILD.thermald`. It installs a
separate binary and an example service override; it **does not activate
the override or replace `/usr/bin/thermald`**. See
[thermald instructions](docs/THERMALD.md) before using it. Updates to the
distribution's thermald package do not update this separate binary.

## Evidence and limitations

In a short AC test with eight CPU SHA256 workers for six seconds per mode:

| Mode | Observed MMIO PL1 | Mean CPU package power | Highest CPU temperature |
|---|---:|---:|---:|
| Quiet | 45 W | 18.47 W | 49 °C |
| Balanced | 49 W | 43.50 W | 70 °C |
| Turbo | 75 W | 42.41 W | 75 °C |
| Fullspeed | 90 W | 46.67 W | 77 °C |

MSR PL1 was 100 W, and no new thermal-throttle events were recorded during
that short test. Firmware mode and `odvp1` changes were verified for all
four controls, including Fullspeed → Turbo. These measurements include
the local thermald workaround. They are adaptive observations, not
guaranteed limits, FPS gains or a claim that the laptop will consume
the entire power budget. See [the report](docs/RESEARCH.md) and
[sanitized data](evidence/verification-summary.json).

Remaining checks include reliable fan RPM, sustained mixed CPU/GPU workloads,
post-install reboot, suspend/resume, and switching between AC and battery.
The exact pending upstream series has not been tested: this is not a
`Tested-by` for that series.

## Project layout

- `mode-control.py`, `profile-control.py`, `fullspeed-helper.py`: application.
- `presets-helper.py`, `redmibook-presets.service`: optional software presets and restoration.
- `ROADMAP.md`: planned adaptive Cool and Ultra Economy work, not implemented features.
- `bitland-mifs-wmi.c`, `dkms.conf`, `Makefile`: patched out-of-tree driver.
- `upstream/bitland-mifs-wmi.c`, `patches/tm2309.patch`: unmodified v7.2 base
  and a reviewable diff.
- `PKGBUILD`, `PKGBUILD.thermald`: separate Arch package recipes.
- `docs/`, `evidence/`, `tests/`: installation, provenance, measurements
  and hardware-free regression checks.

Run `python3 -m unittest discover -s tests -v` for checks that never touch
the actual WMI devices. A build or test run does not install or load modules.
Local build and packaging checks are recorded in [VALIDATION.md](docs/VALIDATION.md).
An optional GitHub Actions template is provided in [docs/ci-source-checks.yml](docs/ci-source-checks.yml);
it is not active in this initial publication.

## Upstream and contributions

The Bitland/Redmi kernel driver developers are already discussing per-machine
mode mappings. [Upstream links and the submitted proposal](docs/UPSTREAM.md)
explain the kernel versus desktop integration work. No merge or release date
is promised. Prefer stock support when it becomes available and verified.

Bug reports should identify the model, BIOS, kernel and component versions,
with serial numbers and private paths removed. See
[CONTRIBUTING.md](CONTRIBUTING.md). Do not run stress tests just to file an issue.

## License and attribution

GPL-2.0-or-later. The kernel driver is derived from Linux v7.2
`bitland-mifs-wmi.c` by Mingyou Chen; existing copyright and author notices
are preserved. The thermald patch applies to Intel's GPL-2.0-or-later source.
The app and packaging additions are distributed under the same license.
See [LICENSE](LICENSE) and [NOTICE](NOTICE).
