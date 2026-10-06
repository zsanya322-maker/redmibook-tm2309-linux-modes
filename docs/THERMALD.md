# Optional thermald 2.5.13 workaround

This component is independent of the GUI/WMI mode mapping. On the original
test machine, nominal PPCC initialization set MSR PL1 to 28 W while
adaptive Xiaomi GDDV policy selected higher MMIO limits. The lower enabled
limit constrained the package.

The patch skips nominal PPCC initialization only for `rapl_controller`
on `XIAOMI / TM2309 / RMAMT6B0P0B0B`. It retains the firmware's existing
MSR ceiling and the adaptive MMIO policy. It does not set the ceiling to
100 W, force four fixed power budgets or disable temperature protection.
Changing the driver alone does not reproduce the power-policy measurements
published in this repository.

## Build the optional package

From the repository root, as your normal user:

```sh
makepkg -p PKGBUILD.thermald --verifysource
makepkg -p PKGBUILD.thermald -si
```

The recipe downloads the official Intel v2.5.13 source archive with a fixed
SHA256 checksum and applies the provided patch. Build dependencies include
autoconf-archive and gtk-doc; the latter supplies autogen's macro even
though documentation generation is disabled. Runtime dependencies include
the distribution's thermald package and its service.

The package only installs:

- `/usr/lib/redmibook-tm2309/thermald-tm2309`;
- an example drop-in under `/usr/share/doc/thermald-tm2309-adaptive/`;
- license information.

It does not replace `/usr/bin/thermald`, enable a service or activate an
override. Ordinary upgrades of the distribution's thermald package do not
upgrade this separate v2.5.13 binary. Reassess it after BIOS or thermald updates.

## Activate only after reviewing your current configuration

Read the model/BIOS first and inspect the service:

```sh
cat /sys/class/dmi/id/sys_vendor
cat /sys/class/dmi/id/board_name
cat /sys/class/dmi/id/bios_version
systemctl cat thermald.service
```

If `tm2309.conf` or another ExecStart override already exists, stop here:
save and review that configuration instead of overwriting it. On a fresh
configuration, the following first refuses to overwrite an existing file:

```sh
sudo install -d -m755 /etc/systemd/system/thermald.service.d
sudo cp --no-clobber /usr/share/doc/thermald-tm2309-adaptive/tm2309.conf /etc/systemd/system/thermald.service.d/tm2309.conf
sudo systemctl daemon-reload
sudo systemctl enable --now thermald.service
sudo systemctl restart thermald.service
systemctl status thermald.service --no-pager
journalctl -u thermald.service -b --no-pager
```

For scripts, `cp --no-clobber` may return success even when it skips copying;
always check the actual `systemctl cat` output. Confirm the selected
ExecStart points to the packaged binary. Do not infer an active workaround
merely because the package is installed.

## Deactivate the packaged override

Only for the exact `tm2309.conf` you installed through this guide:

```sh
sudo mv /etc/systemd/system/thermald.service.d/tm2309.conf /etc/systemd/system/thermald.service.d/tm2309.conf.disabled
sudo systemctl daemon-reload
sudo systemctl restart thermald.service
systemctl cat thermald.service
```

Choose a different backup name if `.disabled` already exists; do not overwrite
it. With this drop-in inactive and no other ExecStart override, the stock
service should again use the distribution's binary. You can then remove
the separate package with `sudo pacman -R thermald-tm2309-adaptive`.
Do not delete unrelated thermald configuration files or disable the
distribution's thermal service as a generic uninstall step.

This guide does not silently replace the original laptop's earlier override
under `/usr/local/libexec`; migration requires a separate review.
