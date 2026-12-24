# Risk register

P0 and P1 risks must be closed in software before a first start. "Closed in software" means built and tested without
the tablet.

| ID | Sev | Risk | Control | Status |
|---|---|---|---|---|
| R1 | P0 | Pluton/SPSS storage writes disturb the TPM or BitLocker | Drivers and nodes removed | Closed in software |
| R2 | P0 | Speakers damaged | Off by default. Opt-in capped at -18 dB | Closed in software. Opt-in unvalidated |
| R3 | P0 | Internal SSD modified | Five layers, see the audit | Closed in software |
| R4 | P0 | Overheating | 95 °C throttling, sensors early, forced power-off | Closed in software. Watch temperatures at the first start |
| R16 | P0 | Keyboard cover flashed by a tool | Interface removed | Closed in software |
| R5 | P1 | UEFI variables changed | Read-only in the kernel | Closed in software |
| R6 | P1 | Wrong panel tree | Named at build, compared at run time | Closed in software |
| R7 | P1 | USB-C resets and takes the root away | System in memory, copy retried | Closed in software |
| R8 | P1 | No keyboard | Cover drivers in the initramfs, build fails without them. USB keyboard works too | Closed in software |
| R9 | P1 | Turning Secure Boot off triggers BitLocker recovery | Instructions put the recovery key first | **Owner's action** |
| R10 | P1 | No usable recovery stick | Instructions | **Owner's action** |
| R17 | P1 | UEFI older than any tested unit (6.4600.155; tested ones start at 7.4560.155) | None in software. The firmware's tables and USB-C processor may behave differently | **Open, accept or update through Windows** |
| R11 | P2 | Screen dark when Linux drops unclaimed power | Three `_ignore_unused` options, safe mode | Open until tried |
| R12 | P2 | Linux changes the clock Windows reads | Clock write-back compiled out | Closed in software |
| R13 | P2 | X2 Elite graphics differ from the tested X2 Plus | Safe mode without graphics | Open until tried |
| R14 | P2 | Upstream moves daily | Everything pinned | Closed |
| R15 | P3 | Firmware published by mistake | Not in the repository, ignored by git, tested, warnings | Closed |
| R18 | P2 | First start with a fault nobody has seen, such as a hang while hot | `panic=30`, instructions to turn off | Open until tried |

A software project cannot guarantee that a device can never be made unbootable.
