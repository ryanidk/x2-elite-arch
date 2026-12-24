# Risk register

P0: possible hardware damage, firmware corruption, destroyed disk contents, or no way back. P1: does not start, loses
data, weakens security or removes a way to recover. P2: hardware works wrongly or unstably. P3: maintenance or documents.

P0 and P1 risks must be closed in software before a first start. "Closed in software" means built and tested without
the tablet. [TESTING.md](TESTING.md) says which tests have run.

| ID | Sev | Risk | Control | Status |
|---|---|---|---|---|
| R1 | P0 | Pluton/SPSS storage writes disturb the TPM or BitLocker | Drivers and nodes removed | Closed in software |
| R2 | P0 | Speakers damaged | Omarchy's limiters, copied from Windows' tuning. The normal output does not play without them. Whatever goes around them (a "Pro Audio" profile, direct access) is capped by the kernel at -18 dB | Closed in software. The owner reports that the speakers work with the same limiters in Omarchy, at a higher cap |
| R3 | P0 | Internal SSD modified | Five layers, see the audit | Closed in software |
| R4 | P0 | Overheating | 95 °C throttling, sensors early, forced power-off | Closed in software. Watch temperatures at the first start |
| R16 | P0 | Keyboard cover flashed by a tool | Interface removed | Closed in software |
| R5 | P1 | UEFI variables changed | Read-only in the kernel | Closed in software |
| R6 | P1 | Wrong panel tree | Named at build, compared at run time | Closed in software |
| R7 | P1 | USB-C resets and takes the root away | System in memory, copy retried | Closed in software |
| R8 | P1 | No keyboard | Cover drivers in the initramfs, build fails without them. USB keyboard works too | Closed in software |
| R9 | P1 | Turning Secure Boot off triggers BitLocker recovery | Instructions put the recovery key first | **Owner's action** |
| R10 | P1 | No usable recovery stick | Instructions | **Owner's action** |
| R17 | P1 | UEFI older than any tested unit (6.4600.155; tested ones start at 7.4560.155) | None in software. The firmware's tables and USB-C processor may behave differently | Closed 2026-12-24: the owner updated through Windows to 8.5140.155, the version of three of the four upstream units, among them one with the same SKU, processor and panel |
| R11 | P2 | Screen dark when Linux drops unclaimed power | Three `_ignore_unused` options, safe mode. Omarchy uses two of them and works on this tablet | Unlikely, settled at the first start |
| R12 | P2 | Linux changes the clock Windows reads | No driver can set it (patch 9005) | Closed in software |
| R13 | P2 | X2 Elite graphics differ from the tested X2 Plus | Safe mode without graphics. Omarchy's driver works on this tablet | Unlikely, settled at the first start |
| R14 | P2 | Upstream moves daily | Kernel, patches and firmware pinned. Arch packages are signed but not pinned; each image lists its versions | Accepted |
| R15 | P3 | Firmware published by mistake | Not in the repository, ignored by git, tested, warnings | Closed |
| R19 | P1 | The start-up image lacks a driver the USB port needs, so the stick is never found | A check follows every supplier in the device tree | Closed in software |
| R20 | P1 | systemd's stub stores a permanent UEFI variable | GRUB starts it from memory, VM cases for both ways | Closed in software. On the tablet it depends on its UEFI behaving like others |
| R21 | P2 | Camera and video power stays on because their drivers are missing | Drivers required by the policy | Closed in software |
| R18 | P2 | First start with a fault nobody has seen, such as a hang while hot | Restart after a crash or a freeze, instructions to turn off. If all processors freeze at once nothing restarts it | Open until tried |
| R22 | P1 | Linux changes a lasting setting in the embedded controller | Two are left, both with a switch in Windows too: the power profile, which is "balanced" at every start, and a charge limit, only if the user sets one and not below 50 % (patch 9004). The battery alarm is not sent (patch 9008) | Accepted. Omarchy does the same on this tablet |
| R23 | P2 | Linux weakens the power chips' own overheating shutdown | Their limits are read, never written, and logged (patch 9009). Which chip version and limits this tablet has is unknown | Closed in software. Read the log at the first start |
| R24 | P2 | The USB-C processor crashes and is switched off | Left alone, also in a kernel panic (patch 9012) | Closed in software |
| R25 | P1 | A damaged boot image starts with a wrong value in the device tree | GRUB checks its hash first | Closed in software |
| R26 | P2 | systemd's own installer or partitioner is used on another USB disk | Removed or masked | Closed in software |
| R27 | P2 | The desktop mounts, partitions or suspends by itself | Its disk, RAID and SSH services masked, their tools deleted, automatic mounting and suspend off | Closed in software |
| R28 | P2 | The speed floor makes the tablet warmer | Only while programs run. Throttling at 95 °C still wins. Same values as Omarchy | Watch temperatures at the first start |
| R29 | P1 | An update replaces the graphics driver with Arch's, which does not know this chip | Own package name that conflicts with Arch's, checked in the image and by `surface-x2-check` | Closed in software |
| R30 | P2 | WebGPU gives websites more of the graphics driver to attack | On because the owner asked for it. Two lines in `/etc/chromium-flags.conf` turn it off | Accepted |

A software project cannot guarantee that a device can never be made unbootable.
