# Review log

Six independent reviewers read the code, the original requirements and the upstream sources on 2026-12-24. They were not
told what the author thought of the design. None of them had hardware. P0 to P3 are defined in
[RISK-REGISTER.md](RISK-REGISTER.md).

## Cycle 1: independent review

| Sev | Finding | Found by | Resolution |
|---|---|---|---|
| P1 | The start-up image lacked the clock and USB PHY drivers. The tablet would never have found its stick | Kernel, packaging | Drivers added. `inspect-build.py` now follows every supplier in the device tree |
| P1 | The speaker limit could be passed through two mixer settings (opt-in tree only) | Kernel, hardware | Both locked. The mix path is turned down too. No sound card if a limit fails |
| P1 | systemd's stub stores a permanent UEFI variable if UEFI starts it directly | UEFI | Documented, `chainloader` forbidden by a test, VM cases for both ways |
| P1 | The install guide said no wrong drive could be picked, just after telling people to format one | Disks | Guide rewritten |
| P1 | Replacing a boot image had a moment without any image, and a second run lost the last good one | Disks | One rename, plus `--mark-good` |
| P1 | `usb-files.py remove` could delete the last intact version | Disks | Checks another version first |
| P1 | `make audit` could not pass, because it took reserved memory for a TPM path | Tests | Fixed and run |
| P1 | Documents claimed test results that did not exist yet | Tests | See [TESTING.md](TESTING.md) for what really ran |
| P1 | No way to update an installed system's kernel safely | Packaging | Open by design: installing is a later milestone. The kernel package no longer writes to `/boot` |
| P2 | The smaller configuration lost the camera and video drivers, which also kept their power on | Kernel | Restored and required by the policy |
| P2 | `efibc` and the kernel's start-up code could write UEFI variables past our patch | Kernel, hardware, UEFI | Both layers and the start-up code refuse |
| P2 | An unknown graphics speed grade unlocked the highest clocks | Hardware | Patch 9007 |
| P2 | The battery charge limit and the clock could be written | Hardware | Patches 9004 and 9005 |
| P2 | Raw I2C, SCMI, QCOMTEE and made-up temperatures were compiled in | Kernel, hardware | Compiled out |
| P2 | A function that writes firmware storage was still there | Hardware | Refuses (patch 9006) |
| P2 | The fix for wake-ups at every 1 % of battery was lost in the port | Packaging | Rule added |
| P2 | Board settings were ignored when building a boot image for an installed system, and broke other kernels' images | Disks, packaging | Used by `surface-x2-mkuki` only, and always |
| P2 | A stick without a partition table was never found | Disks, UEFI | Accepted |
| P2 | `pacman` did not work in the live system | Packaging | Configuration restored, keys made at start |
| P2 | Tree inspection counted nodes without checking their values. Safety patches could vanish unnoticed | Tests | Values checked, patches and settings named in the tests |
| P2 | The health check passed missing CPU sensors and 112 °C | Tests | Both fail |
| P2 | Several VM checks could not fail | Tests | Rewritten. Five cases added |
| P2 | `verify` ignored the loader and the menu | UEFI, tests | Both checked |
| P2 | BitLocker questions were described as a fault while Secure Boot is off | UEFI | Guides corrected |
| P2 | A crash with all messages shown left the tablet on | Tests | Restarts after 2 minutes |
| P2 | proot is no security boundary | Disks | Documented. The builder refuses to run outside a container or VM |
| P3 | Missing licences, build time stamp, unfinished sentence, same-day builds, interrupted downloads, wrong wording | All | Fixed |

Not changed: `RandomSeed` handling aside, the 770 Omarchy patches are used as they are. No kernel headers package is
built, so DKMS modules cannot be built.
