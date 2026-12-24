# Safety audit

What protects the tablet, where each rule is enforced, and how it was checked. "VM" means a virtual machine, not a Surface.

| Rule | Enforced by | Checked by |
|---|---|---|
| Internal SSD not written | 1. SSD controller off in the live tree 2. `module_blacklist=nvme` 3. NVMe drivers deleted from the image 4. start-up opens only USB disks, read-only 5. no automount, swap, repair or partition services | Compiled tree, image contents, VM with a pretend SSD hashed before and after |
| UEFI variables not written | 1. kernel refuses every write (patch 9001) 2. firmware interface opened read-only 3. no `efibootmgr`, no pstore or capsule driver 4. GRUB writes none | Configuration, VM write, remount and delete attempts |
| TPM and Pluton storage untouched | Drivers compiled out, nodes off, patch 0134 left out | Configuration, module list, compiled trees |
| No firmware flashed | No flashing tool, no `fwupd`, cover update interface removed (patch 9002), `/dev/mem`, SPI, MTD and SAM debug access compiled out | Configuration, image contents, firmware list test |
| Speakers safe | 1. amplifiers and their link off in the tree 2. opt-in tree limited to -18 dB by the kernel (patch 9003) | Compiled trees. **The limit is not measured on hardware** |
| Heat | CPUs slow down at 95 °C, shut down at the upstream limit, forced power-off after 10 s if shutdown hangs, sensors loaded at start-up | Compiled trees, configuration. **Not tested on hardware** |
| Voltages, regulators, charging | Not changed. No node or driver for them was edited | Diff of the compiled trees |
| Wrong tablet | GRUB checks vendor and SKU, `surface-x2-detect` checks SKU and EDID, `surface-x2-check` compares panel and tree | VM with another SKU, fixtures |
| Build computer | Runs in a container on plain files. Package scripts get a clean environment and a `/dev` with no disks. The builder refuses to run where UEFI variables are visible | Code review |

## Limits

- Nothing here was run on a Surface Pro 12. Every hardware statement comes from source code or other people's reports.
- The live user has `sudo` without a password. Someone determined can still load other software. The rules prevent
  accidents, not intent.
- The kernel carries about 770 patches from Omarchy. Those for this board, UEFI, SAM, sound, power and the security
  processor were read. The rest were not reviewed line by line.
- A wrong temperature reading, a firmware bug or a driver bug can damage hardware in ways no software check rules out.
