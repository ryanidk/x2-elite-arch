# Safety audit

What protects the tablet, where each rule is enforced, and how it was checked. "VM" means a virtual machine, not a Surface.

| Rule | Enforced by | Checked by |
|---|---|---|
| Internal SSD written only on purpose | 1. The start-up image opens only USB disks, read-only, and has no SSD driver 2. nothing is mounted by itself 3. safe mode hides the SSD 4. the installer writes nothing before the typed confirmation, and frees its own partitions again if it fails or is stopped 5. it adds partitions only in free space, compares all others before and after, and never resizes | Unit tests, image contents, VM with a pretend Windows: hashed before and after a live session, and its partitions before and after an installation |
| Erasing the disk | Only with "erase" chosen and "erase" and the disk's name typed. USB disks and disks in use are not offered | Unit tests, VM |
| UEFI variables | Writable, as in Omarchy. The stick's own start writes none. The installer adds one boot entry and puts it first; `surface-x2-windows` sets the next start. systemd-boot keeps its own | VM, firmware storage searched after a live start |
| TPM (Pluton) | On, with its storage, exactly as in Omarchy (patch 0134). The live system does not set it up and the installer stores nothing in it. An installed system lets systemd add a storage key, if there is none, and counters of its own, as Omarchy does | Configuration, compiled trees. **Not tested on hardware by us** |
| No firmware flashed | No flashing tool and no `fwupd` in the image, and nothing here opens `/dev/mem`, I2C, SPI or the embedded controller's debug access. As in Omarchy, the kernel has them, for the administrator only. The tablet's tree has no flash chip for Linux to use | Firmware list test, compiled trees |
| Speakers safe | 1. a limiter for each frequency band, with the ceilings of Windows' tuning, in front of the speakers 2. the normal output that goes around it is hidden, and that one does not play without the limiters. A "Pro Audio" profile, chosen by hand or used if the sound profile does not match, and programs that open the sound device directly do go around them 3. kernel limits the volume controls to 0 dB, Omarchy's level, and locks the two settings that go around them (patch 9003). Since 2026-12-27, by the owner's choice; before it was -18 dB, which also covered those ways around the limiters. They are not protected now. A mixer set up to add several channels together could still be louder | Image contents, unit tests. **Not measured on hardware** |
| Heat | CPUs slow down at 95 °C, shut down at the upstream limit, forced power-off after 10 s if shutdown hangs, sensors loaded at start-up. The limits in the power chips are never changed, and no program can raise a limit of Linux or switch a sensor zone off (patch 9009) | Compiled trees, configuration. **Not tested on hardware** |
| Voltages and regulators | Not changed. No node or driver for them was edited | Diff of the compiled trees |
| Embedded controller | No firmware tool, and nothing here uses the debug access. Linux can set the power profile, a charge limit of 50 % or more (patch 9004) and the battery alarm | Source, configuration |
| Charging | Done by the tablet's own controller. After a crash the USB-C processor is left alone (patch 9012) | Source |
| Clock | Set by Linux, as in Omarchy. Beside Windows it holds local time, as Windows expects | VM |
| Graphics clocks | A chip that is missing from the driver's table gets only the clocks of the slowest one (patch 9007) | Source |
| Crash or freeze | A crash, or a frozen processor that another one notices, restarts the tablet after 30 seconds, or 2 minutes with all messages shown. A lesser kernel error does not, so that it can be read | Configuration |
| Damaged files | GRUB checks the boot image, the boot image checks the root image, both by SHA-256 | VM with one changed bit in each |
| Wrong tablet | GRUB checks vendor and SKU, `surface-x2-detect` checks SKU and EDID, `surface-x2-check` compares panel and tree | VM with another SKU, fixtures |
| Build computer | Runs in a container on plain files. Package scripts get a clean environment and a `/dev` with no disks. The builder refuses to run where UEFI variables are visible | Code review |

## Limits

- Nothing here was run on a Surface Pro 12. Every hardware statement comes from source code or other people's reports,
  including the owner's, that Omarchy works on the target tablet.
- GRUB's menu and GRUB itself are checked only by `usb-files.py verify`.
- If every processor freezes at the same moment, nothing restarts the tablet. The chip has a watchdog that could, but nobody
  has tested it on this board, so it is not armed.
- The live user has `sudo` without a password, and the SSD and UEFI variables are within reach. A wrong command as root can
  destroy Windows, as on any Linux system. Someone determined can still load other software. The rules prevent
  accidents, not intent.
- The kernel carries about 770 patches from Omarchy. Those for this board, UEFI, SAM, sound, power and the security
  processor were read. The rest were not reviewed line by line.
- A wrong temperature reading, a firmware bug or a driver bug can damage hardware in ways no software check rules out.
