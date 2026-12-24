# Safety audit

What protects the tablet, where each rule is enforced, and how it was checked. "VM" means a virtual machine, not a Surface.

| Rule | Enforced by | Checked by |
|---|---|---|
| Internal SSD not written | 1. SSD controller off in the live tree 2. `module_blacklist=nvme` 3. NVMe drivers deleted from the image 4. start-up opens only USB disks, read-only 5. no automount, swap, repair or partition services | Compiled tree, image contents, VM with a pretend SSD hashed before and after |
| UEFI variables not written | 1. kernel refuses every write, in both layers and in its start-up code (patch 9001) 2. firmware interface opened read-only 3. no `efibootmgr`, pstore, capsule or restart-reason driver 4. GRUB writes none, and starts the kernel from memory, which keeps systemd's stub from storing its `LoaderBootSecret` | Configuration, VM write, remount and delete attempts, VM firmware storage searched for that variable |
| TPM and Pluton storage untouched | Drivers compiled out, nodes off, patch 0134 left out | Configuration, module list, compiled trees |
| No firmware flashed | No flashing tool, no `fwupd`, cover update interface removed (patch 9002), storage writes refused (patch 9006), `/dev/mem`, I2C, SPI, MTD, SCMI and SAM debug access compiled out | Configuration, image contents, firmware list test |
| Speakers safe | 1. amplifiers and their link off in the tree 2. opt-in tree: kernel limits the volume controls to -18 dB and locks the two settings that go around them (patch 9003). A mixer set up to add several channels together could still be louder | Compiled trees. **The limit is not measured on hardware** |
| Heat | CPUs slow down at 95 °C, shut down at the upstream limit, forced power-off after 10 s if shutdown hangs, sensors loaded at start-up | Compiled trees, configuration. **Not tested on hardware** |
| Voltages and regulators | Not changed. No node or driver for them was edited | Diff of the compiled trees |
| Charging | Done by the tablet's own controller. The charge limit upstream made adjustable is read-only (patch 9004) | Source |
| Clock | Never set (patch 9005) | Source, configuration |
| Graphics clocks | A chip that is missing from the driver's table gets only the clocks of the slowest one (patch 9007) | Source |
| Crash | Restart after 30 seconds, or 2 minutes with all messages shown | Configuration |
| Wrong tablet | GRUB checks vendor and SKU, `surface-x2-detect` checks SKU and EDID, `surface-x2-check` compares panel and tree | VM with another SKU, fixtures |
| Build computer | Runs in a container on plain files. Package scripts get a clean environment and a `/dev` with no disks. The builder refuses to run where UEFI variables are visible | Code review |

## Limits

- Nothing here was run on a Surface Pro 12. Every hardware statement comes from source code or other people's reports.
- The live user has `sudo` without a password. Someone determined can still load other software. The rules prevent
  accidents, not intent.
- The kernel carries about 770 patches from Omarchy. Those for this board, UEFI, SAM, sound, power and the security
  processor were read. The rest were not reviewed line by line.
- A wrong temperature reading, a firmware bug or a driver bug can damage hardware in ways no software check rules out.
