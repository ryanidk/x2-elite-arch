# Boot

## Menu

| Entry | Difference | Use |
|---|---|---|
| Normal | - | First choice |
| Safe mode | No graphics, USB4, processor or SSD drivers. The screen keeps the picture mode UEFI set | Dark or broken screen |
| Show every boot message | Safe mode, all messages, restarts 2 minutes after a crash instead of 30 seconds | Photographs for a report |

Older versions on the stick have the first two entries.

GRUB compares the SHA-256 of the boot image with `boot.sha256` before each start and refuses a damaged one.

## Kernel command line

| Option | Why |
|---|---|
| `initramfs_async=0` | Unpack the start-up image before anything uses it, as in Omarchy |
| `clk_ignore_unused pd_ignore_unused regulator_ignore_unused` | Linux would switch off clocks and power that UEFI left on for the screen |
| `arm64.nopauth`, `iommu.passthrough=0` | From Omarchy, for this chip family |
| `module_blacklist=...` | Only in safe mode |
| `systemd.gpt_auto=0` | Live system: systemd must not mount or swap on partitions it finds |
| `systemd.tpm2_wait=0` | From Omarchy: do not wait for the TPM at the start |
| `panic=30` | Restart after a crash, so the tablet does not stay hot |

## Installed system

UEFI starts systemd-boot from a boot partition of its own, not from Windows'. It starts one file, `EFI/Linux/arch-surface-x2.efi`,
with the kernel, device tree, firmware and command line in it. The menu shows for three seconds; "last boot image
that worked" is a copy made after the last good start. pacman runs `surface-x2-update-boot` after updates that matter. Run it yourself after a
change to `/etc/kernel/cmdline`:

```bash
sudo surface-x2-update-boot
```

## Early drivers

`packages/surface-x2-support/initcpio/surface-x2.conf` lists them. A missing one stops the build.

## Not known until it runs on the tablet

- How long UEFI takes to load a boot image of this size, twice: once to check it, once to start it.
- Whether the screen stays on between UEFI and the graphics driver.
- Whether the USB port resets while the root image is being copied. The copy is retried, but this is untested.
