# Boot

## Menu

| Entry | Difference | Use |
|---|---|---|
| Normal | - | First choice |
| Safe mode | No graphics, USB4 or processor drivers. The screen keeps the picture mode UEFI set | Dark or broken screen |
| Show every boot message | Safe mode, all messages, restarts 2 minutes after a crash instead of 30 seconds | Photographs for a report |

Older versions on the stick have the first two entries.

GRUB compares the SHA-256 of the boot image with `boot.sha256` before each start and refuses a damaged one.

## Kernel command line

| Option | Why |
|---|---|
| `clk_ignore_unused pd_ignore_unused regulator_ignore_unused` | Linux would switch off clocks and power that UEFI left on for the screen |
| `arm64.nopauth`, `iommu.passthrough=0` | From Omarchy, for this chip family |
| `qcom_scm.qseecom=roefivars` | UEFI variables read-only at the firmware interface. The kernel patch does it again, one layer up |
| `module_blacklist=nvme` | No SSD driver |
| `systemd.gpt_auto=0` | systemd must not mount or swap on partitions it finds |
| `systemd.tpm2_wait=0` | There is no TPM driver to wait for |
| `panic=30` | Restart after a crash, so the tablet does not stay hot |

## Early drivers

`packages/surface-x2-support/initcpio/surface-x2.conf` lists them. A missing one stops the build.

## Not known until it runs on the tablet

- How long UEFI takes to load a boot image of this size, twice: once to check it, once to start it.
- Whether the screen stays on between UEFI and the graphics driver.
- Whether the USB port resets while the root image is being copied. The copy is retried, but this is untested.
