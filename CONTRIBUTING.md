# Contributing

Start with a read-only report: model, BIOS, kernel, distribution, PPD and
thermald versions, expected behavior and observed firmware mode. Remove
serial numbers, unique system UUIDs, usernames and private file paths from
logs. Do not upload complete ACPI tables, raw mail receipts or backups
without reviewing their contents.

Reports for other machines are research leads, not established support.
Keep firmware quirks narrowly scoped, check unsupported responses, and
preserve thermal protections. Do not add direct EC/PWM writes to extend
Fullspeed behavior or claim 100% fan speed without measurements.

Use hardware-free tests for helper guards and PPD no-op handling. Do not
make CI write to real `/sys` devices, authenticate as root or install/load
a module. State separately which build and hardware checks were performed.

Driver changes should be reviewable against the included upstream base.
Regenerate the diff when updating the source and record the new base
revision/hash. An upstream kernel submission should follow the subsystem's
mailing-list process, with an appropriate new baseline rather than sending
this private package as a request to merge every local interface unchanged.

For security-sensitive issues involving the privileged helper, do not
include credentials or exploit details in a public issue. Review root helper
file ownership and its fixed command/argument surface. There are no
passwordless polkit rules in this package.
