# Risk register

P0: possible hardware damage, firmware corruption, destroyed disk contents, or no way back. P1: does not start, loses
data, weakens security or removes a way to recover. P2: hardware works wrongly or unstably. P3: maintenance or documents.

P0 and P1 risks must be closed in software before a first start. "Closed in software" means built and tested without
the tablet. [TESTING.md](TESTING.md) says which tests have run.

| ID | Sev | Risk | Control | Status |
|---|---|---|---|---|
| R1 | P0 | Linux's TPM driver stores things in the Pluton security processor and disturbs Windows' TPM keys or BitLocker | Omarchy's driver, unchanged. Its authors checked it on the X2 Plus model with an LCD: Windows' existing TPM keys stayed intact. The live system does not set the TPM up, and the installer does not use it. **An installed system does**: at its start systemd makes a storage key if there is none, and small counters of its own. It is made to leave existing keys alone. Omarchy does the same | Accepted, as in Omarchy, which runs on the target tablet. Have the BitLocker recovery key |
| R2 | P0 | Speakers damaged | Omarchy's limiters, copied from Windows' tuning. The normal output does not play without them. Whatever goes around them (a "Pro Audio" profile, direct access) is not protected | **Accepted by the owner** on 2026-12-27: the kernel's extra limit of -18 dB made the speakers too quiet, so it is lifted to Omarchy's level. The owner used the speakers with the same limiters and level in Omarchy. One setting brings the limit back |
| R3 | P0 | The installer or the desktop damages Windows or other files on the internal SSD | The live system mounts nothing by itself. The installer uses only free space, never resizes, checks every other partition's entry afterwards, and removes only partitions it made. Erasing the whole disk needs the words `erase` and the disk's name | VM cases, see [TESTING.md](TESTING.md). **A backup is the owner's action** |
| R4 | P0 | Overheating | 95 °C throttling, sensors early, forced power-off | Closed in software. Watch temperatures at the first start |
| R16 | P1 | Keyboard cover flashed by a tool | The interface is there, as in Omarchy. No tool for it is in the image | Accepted |
| R5 | P1 | A wrong UEFI variable stops the tablet from starting by itself | Variables are writable, as in Omarchy. systemd mounts the dangerous ones protected against deletion. Only the installer (one boot entry), `surface-x2-windows` (next start) and systemd (its own) write any. Holding Volume Down starts a stick regardless of them | Accepted |
| R6 | P1 | Wrong panel tree | Named at build, compared at run time | Closed in software |
| R7 | P1 | USB-C resets and takes the root away | System in memory, copy retried | Closed in software |
| R8 | P1 | No keyboard | Cover drivers in the initramfs, build fails without them. USB keyboard works too | Closed in software |
| R9 | P1 | Turning Secure Boot off triggers BitLocker recovery | Instructions put the recovery key first | **Owner's action** |
| R10 | P1 | No usable recovery stick | Instructions | **Owner's action** |
| R17 | P1 | UEFI older than any tested unit (6.4600.155; tested ones start at 7.4560.155) | None in software. The firmware's tables and USB-C processor may behave differently | Closed 2026-12-24: the owner updated through Windows to 8.5140.155, the version of three of the four upstream units, among them one with the same SKU, processor and panel |
| R11 | P2 | Screen dark when Linux drops unclaimed power | Three `_ignore_unused` options, safe mode. Omarchy uses two of them and works on this tablet | **Happened** in both entries without the graphics driver, on 2026-12-27. Both now have it and work on the tablet. Closed |
| R12 | P2 | Linux changes the clock Windows reads | Beside Windows, and in the live system, Linux keeps local time in it, as Windows does. After an erased disk it is UTC | Closed in software |
| R13 | P2 | X2 Elite graphics differ from the tested X2 Plus | Omarchy's driver | Settled: works on the owner's tablet |
| R14 | P2 | Upstream moves daily | Kernel, patches and firmware pinned. Arch packages are signed but not pinned; each image lists its versions | Accepted |
| R15 | P3 | Firmware published by mistake | Not in the repository, ignored by git, tested, warnings | Closed |
| R19 | P1 | The start-up image lacks a driver the USB port needs, so the stick is never found | A check follows every supplier in the device tree | Closed in software |
| R20 | P3 | systemd stores permanent UEFI variables of its own | None from the stick, which GRUB starts from memory (VM cases for both ways). An installed system does store them: systemd-boot's normal behaviour | Accepted |
| R21 | P2 | Camera and video power stays on because their drivers are missing | Drivers required by the policy | Closed in software |
| R18 | P2 | First start with a fault nobody has seen, such as a hang while hot | Restart after a crash or a freeze, instructions to turn off. If all processors freeze at once nothing restarts it | Open until tried |
| R22 | P1 | Linux changes a lasting setting in the embedded controller | The power profile, which is "balanced" at every start, a charge limit if the user sets one, not below 50 % (patch 9004), and the battery alarm | Accepted. Omarchy does the same on this tablet |
| R23 | P2 | Linux weakens the power chips' own overheating shutdown | Their limits are read, never written, and logged (patch 9009). Which chip version and limits this tablet has is unknown | Closed in software. Read the log at the first start |
| R24 | P2 | The USB-C processor crashes and is switched off | Left alone, also in a kernel panic (patch 9012) | Closed in software |
| R25 | P1 | A damaged boot image starts with a wrong value in the device tree | GRUB checks its hash first | Closed in software |
| R26 | P2 | systemd's own installer or partitioner is used on another disk | They are there, as on any Arch system, and do nothing unless started by hand | Accepted |
| R27 | P2 | The live desktop mounts or suspends by itself | Automatic mounting and suspend are off. Windows' partitions are shown in Files and open only on a click | Closed in software |
| R28 | P2 | The speed floor makes the tablet warmer | Only while programs run. Throttling at 95 °C still wins. Same values as Omarchy | Watch temperatures at the first start |
| R29 | P1 | An update replaces the graphics driver with Arch's, which does not know this chip | Own package name that conflicts with Arch's, checked in the image and by `surface-x2-check` | Closed in software |
| R30 | P2 | WebGPU gives websites more of the graphics driver to attack | On because the owner asked for it. Two lines in `/etc/chromium-flags.conf` turn it off | Accepted |
| R31 | P1 | An update leaves the installed system without a boot image that starts | A new image replaces the old one in one step. A copy of the last one that really started stays in the start menu, and no build touches it. The stick starts the tablet in any case | Closed in software, by a VM case that breaks the current image |
| R32 | P1 | The disk passphrase is forgotten or cannot be typed | It is asked twice, the installer names both risks. Without the keyboard cover a USB keyboard works | **Owner's action** |
| R33 | P2 | The SSD disappears or loses data under Linux | Omarchy's driver and settings, which run on this tablet | Settled by use. Keep backups |

A software project cannot guarantee that a device can never be made unbootable.
