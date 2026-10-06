# Install, verify, and remove

This guide applies only to `XIAOMI / TM2309`, BIOS `RMAMT6B0P0B0B`, and
kernel 7.2.x. The actual hardware test used 7.2.8-arch1-2. The commands
below change system configuration only when you explicitly run them.

## Read-only preflight

```sh
cat /sys/class/dmi/id/sys_vendor
cat /sys/class/dmi/id/board_name
cat /sys/class/dmi/id/bios_version
uname -r
pacman -Q linux linux-headers power-profiles-daemon
dkms status
systemctl status power-profiles-daemon --no-pager
```

Do not install on a different BIOS/model or on LTS/7.3+. Headers must match
the target kernel. The kernel driver preserves upstream behavior outside
its exact DMI quirk, but replacing a driver on an untested laptop is not
a supported use of this project. The app helpers reject unsupported systems.

## Main Arch package

Build as your ordinary user, not root:

```sh
makepkg --verifysource
makepkg -si
```

Dependencies: base-devel for building; dkms, matching linux-headers,
python, python-pyqt6, power-profiles-daemon, and polkit at runtime.
If a different power management stack is active, investigate its interaction
with PPD rather than running conflicting managers together.

The package puts source under `/usr/src/bitland-mifs-tm2309-0.1.0` and
the app under `/usr/lib/redmibook-tm2309`. Arch's DKMS hooks build the module
for eligible installed kernels. `BUILD_EXCLUSIVE_KERNEL` rejects kernels
outside 7.2.x. Check DKMS's build log if the hook reports failure.

Use the existing PPD service configuration. If it was not enabled:

```sh
sudo systemctl enable --now power-profiles-daemon.service
```

Reboot into the supported kernel instead of forcefully unloading a live
module. This project does not regenerate GRUB, alter partitions or
automatically rebuild your initramfs. If your own initramfs explicitly
contains this WMI driver, its stale copy needs separate review.

## Software presets and package upgrades

Version v0.1.1 adds Ultra Economy and Cool to the app; the DKMS driver remains version 0.1.0. The package installs presets-helper.py and redmibook-presets.service, without enabling the service at boot. Entry/exit uses polkit authentication. Do not enable that watcher directly as a startup preset: it does not choose a mode by itself.

Before upgrading or removing the package, leave any active software preset by selecting **Balanced** in the app. Verify that the preset is inactive and its owned limits have been restored. The controller/unit must remain available until restoration is complete; removing files first can strand modified limits. Read [SOFTWARE-PRESETS.md](SOFTWARE-PRESETS.md) for lifecycle limitations.

## Verify after boot

```sh
uname -r
dkms status
modinfo -F filename bitland-mifs-wmi
cat /sys/module/bitland_mifs_wmi/version
powerprofilesctl list
redmibook-modes
```

The loaded version should be `0.1.0-tm2309`, and the module path selected
by modinfo should come from DKMS. The GUI should show an actual firmware
mode. Expected Quiet/Balanced/Turbo/Fullspeed codes are 2/1/3/4.
Fullspeed requires AC and administrator authorization. To leave Fullspeed,
select Turbo, Balanced or Quiet in the app.

No stress test is needed for basic installation verification. Report an
error instead of repeatedly writing commands or disabling protections.

## Original manual installation

The original test laptop already has a manually registered DKMS module,
a helper under `/usr/local/libexec`, a thermald drop-in pointing to a
local binary, and a user-specific desktop launcher. Those files are not
owned by this new pacman package.

This repository's preparation does not migrate that installation.
Do not use pacman's `--overwrite` option to hide conflicts. Before migration,
record the existing DKMS state and thermald override, preserve their
backups, and remove/replace only the identified local installation under
an explicit maintenance plan. In particular, installing this optional
thermald package does not update an existing `/usr/local/libexec` binary.

## Remove the packaged version

First leave any active software preset as described above. Then deactivate the optional thermald override if you enabled it; follow
[THERMALD.md](THERMALD.md) before removing its separate binary.

```sh
sudo pacman -R redmibook-tm2309-dkms
```

Arch's DKMS removal hooks should remove this module version. Check `dkms
status`, then reboot to let the stock module load. Verify the loaded module
path/version after boot. Stock behavior may include the earlier profile
limitations if they have not yet been fixed upstream.

Do not remove a different DKMS module or delete files from the distribution's
module directories. This package-removal procedure is not a rollback guide
for the original manual installation.
