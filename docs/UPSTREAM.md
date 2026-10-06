# Upstream status

The Linux platform/x86 developers are already discussing merging Redmi
handling into `bitland-mifs-wmi` and using per-machine mode mappings.
This repository is a local workaround; it is not a replacement for review
and integration in that driver.

On 2026-10-06 the laptop owner sent a polite proposal to
`platform-driver-x86@vger.kernel.org`, with copies to the Bitland driver
author and platform/x86 maintainers. [The message text](upstream-proposal.txt)
requests optional Fullspeed and four independently selectable modes on
TM2309, explains the thermald dependency, and clearly states the missing
tests. Gmail confirmed sending; public list-archive publication and delivery
to every recipient have not been verified. No response or merge is claimed.

Related discussion:

- [TM2309 and firmware behavior](https://lists.openwall.net/linux-kernel/2026/10/02/8)
- [Four-mode test on TM2307](https://lists.openwall.net/linux-kernel/2026/10/02/47)
- [Author's reply about possible v10 integration](https://lists.openwall.net/linux-kernel/2026/10/02/57)
- [Proposed Bitland maintainer entry](https://lkml.iu.edu/2610.0/01311.html)

The `torvalds/linux` GitHub mirror does not accept GitHub issues for this
work. The subsystem mailing list is the relevant discussion channel.
Use plain-text email and reply to the actual thread if participating there;
adding `Re:` alone does not preserve threading.

Four kernel-level firmware choices and four desktop buttons are separate
tasks. power-profiles-daemon currently exposes three logical profiles in
the tested configuration. Our local Fullspeed control is an experiment,
not a stable upstream ABI. The thermald change needs separate review
with the Intel thermal_daemon project. Do not treat the measurements
as a Tested-by for any untested upstream patch series.

There is no guaranteed release date. When stock support becomes available,
compare firmware readback, power-policy behavior and regressions before
retiring the local components. Do not blindly keep replacing a newer
driver with the old v7.2 copy.
