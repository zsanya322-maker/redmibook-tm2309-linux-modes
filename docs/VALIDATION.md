# Source release validation

## v0.1.2 — 2026-12-20

### Linux 7.3.9-arch1-1 — release checks

- Built the WMI module separately with `W=1` against the matching headers. The resulting module reports `0.1.1-tm2309` and the expected 7.3.9 kernel version.
- Built `redmibook-tm2309-dkms 0.1.2-1` with makepkg dependency and source checksum checks enabled. Inspected the package contents. No package installation or module replacement was performed.
- All 48 hardware-free tests passed, including profile transitions, restoration, kernel guards, source checksums and driver patch reproduction.
- The existing manual installation had the matching DKMS driver loaded. On AC, the app opened offscreen with Qt 6.12.1 and all six buttons available. The firmware reported Balanced (1), matching the desktop profile. No mode was switched during this check.

### Linux 7.3.4-arch1-1 — hardware checks on 2026-11-14

- Exact upstream bitland-mifs-wmi from Linux 7.3.4 matches the saved v7.2 base byte for byte; the local firmware quirk is unchanged apart from module version 0.1.1.
- All 48 hardware-free tests pass, including accepted 7.3 guards and rejection of LTS/7.4/7.30.
- Module builds with W=1 against 7.3.4-arch1-1; signed DKMS module 0.1.1 installed and loaded on the original manual installation.
- Arch package 0.1.2-1 assembled with makepkg --nodeps; source hashes passed. That package was not installed over the existing manual installation.
- Real lightweight checks verified Quiet (2), Balanced (1), Turbo (3), Fullspeed (4), Fullspeed-to-Turbo, Ultra with Boost disabled and an active watcher, restoration on leaving Ultra, Cool with 35/40 W caps and an active watcher, and cap restoration after an external PPD change.
- Original power-saver profile restored. No workload or stress test; sampled CPU temperatures 51–58 C. thermald/DTT were left running and their configuration was not changed.
- Package thermal-throttle counters increased from 1 at the start of the session to 15 by final inspection; core counters remained zero. The exact time/cause was not captured. A final 12-second idle observation held at 51 C with no counter increase. This is not a claim of zero thermal events throughout the installation/test session.
- [Sanitized results](../evidence/kernel-7.3.4-port.json). Reboot, suspend/resume, physical AC-disconnect and sustained load are not newly tested.

## v0.1.1 — 2026-10-06

- All 44 hardware-free checks passed, including 22 preset ownership/rollback/transition checks. No actual profile action was executed by these tests.
- Python source syntax, package/launcher shell syntax, and Git whitespace checks passed.
- Main Arch package 0.1.1-1 assembled successfully in a temporary directory with makepkg --nodeps: dependency checks were skipped; no package was installed and no DKMS hook/module build was invoked.
- Package checksums passed. Payload contains the preset helper, on-demand systemd unit and unchanged driver sources under /usr/src/bitland-mifs-tm2309-0.1.0. Driver ABI/module version remains 0.1.0.
- Included the previously rendered and visually checked six-button read-only preview; publication did not switch power modes.
- Allowlisted changed source/docs passed checks for private user paths, credential patterns and relative Markdown links. Private ACPI dumps, raw logs, backups and local package artifacts are not included.
- Prior hardware transition checks and the short gaming observation from the original manual installation are summarized in SOFTWARE-PRESETS.md. They are not a test of installing this packaged release.
- Fixed software presets are published; the two adaptive proposals exist only in ROADMAP.md. No adaptive control was installed or enabled.

Pending: packaged-install reboot, suspend/resume, complete crash recovery, sustained mixed CPU/GPU workloads, per-mode FPS/frametime, battery energy comparisons and reliable fan RPM. Existing thermald and driver code are unchanged; their earlier build results are recorded below.

## v0.1.0 — 2026-10-06

- 22 hardware-free Python regression checks passed. They cover exact DMI/BIOS,
  module and kernel guards; battery rejection; argument/root validation;
  PPD no-op handling; failed readback; patch reproduction and source hashes.
- Both package recipes and the launcher passed shell syntax checks.
- Main Arch DKMS/app package built successfully; its payload paths were inspected.
- Patched WMI module compiled against installed 7.2.8-arch1-2 headers with W=1.
- The optional thermald source compiled successfully from the official v2.5.13
  archive after applying the patch. Build-time gtk-doc macros were supplied
  through the recipe's fixture paths; gtk-doc was not installed on the laptop,
  and makepkg dependency checking was explicitly skipped for that local build.
- The optional thermald package was assembled successfully and its payload
  was checked: a separate binary and example drop-in, with no active service
  override or replacement of the distribution's binary.
- A read-only offscreen GUI preview rendered all four buttons. No GUI action
  handler or real power-profile command was executed during that preview.
- Published driver matches the included v7.2 base plus the preserved patch.
- Allowlisted source/docs were checked for private paths, email receipts,
  credentials, key files and build artifacts.

No new package was installed, no rebuilt module was loaded and no thermal
service was replaced while preparing this publication. The existing manual
installation remains the original test setup. Builds and simulated tests do
not establish missing reboot, suspend, AC transition or fan-RPM results.

An optional GitHub workflow template under `docs/ci-source-checks.yml`
repeats only the hardware-free checks. It is not active: the publishing
connection lacks permission to create GitHub Actions workflow files.
The repository does not publish locally built kernel modules or thermald binaries.
