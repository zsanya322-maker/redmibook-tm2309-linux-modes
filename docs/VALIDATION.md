# Source release validation

Recorded on 2026-10-06 for release 0.1.0.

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
