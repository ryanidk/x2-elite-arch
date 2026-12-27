# Secure Boot

The boot files are not signed, so UEFI refuses them while Secure Boot is on. This is expected. You can sign an installed system
with a key of your own, see [below](#signing-with-your-own-key).

This project never changes Secure Boot, its keys or BitLocker's settings. (An installed system uses the TPM a little, see R1
in the [risk register](RISK-REGISTER.md).) If you turn Secure Boot off, you do it in the
UEFI settings (hold Volume Up while pressing the power button, then Security), and you should know this first:

- Windows will probably ask for the BitLocker recovery key when it starts while Secure Boot is off. Save the key and
  test that you can read it (see [INSTALL.md](../INSTALL.md)). Microsoft recommends suspending BitLocker before such a change; it resumes by itself after
  the next start of Windows. That is a Windows setting and your decision.
- The tablet shows an unlocked padlock at start-up while it is off.
- Without it, any system on a USB stick can start. Turn it back on when you are done.

## Signing with your own key

**Not tested.** Omarchy signs its kernel and start-up files with a key that only Omarchy has, so that part cannot be taken over. What works without it is here:

- The kernel's drivers are signed when they are built. With Secure Boot on, the kernel refuses all others, also ones you build yourself.
- Once you have made keys with `sbctl`, every new boot image is signed with them.

Installing your key in UEFI is yours to do, and it is the risky part. Keep Microsoft's keys (`-m`), or Windows will not
start and parts of the tablet's own firmware may not either. The 12th Edition's settings may offer only Microsoft's keys; then this way is
closed.

**Beside Windows, leave Secure Boot off for now.** The closest report is from another project, on a Surface Laptop 7 (Snapdragon X):
Linux started with its own key and Secure Boot on, but once Windows had been started, the firmware only started Windows until Secure
Boot was set to "None" again. The cause is not confirmed. See its
[README](https://github.com/slaren/Archlinux-ARM64-Surface#secure-boot). Nobody has reported trying it on the 12th Edition.

In the installed system, with Secure Boot off:

```bash
sudo pacman -S sbctl
```

```bash
sudo sbctl create-keys
```

```bash
sudo surface-x2-update-boot
```

```bash
sudo sbctl sign -s /boot/EFI/systemd/systemd-bootaa64.efi
```

```bash
sudo sbctl sign -s /boot/EFI/BOOT/BOOTAA64.EFI
```

`sudo sbctl verify` must show all of them as signed before you go on with `sbctl enroll-keys -m`. This project never runs that command.

While Secure Boot is on, snapshots do not start from the menu: the boot image then accepts only its built-in command line. The USB
stick does not start either, because its files are not signed. Turn Secure Boot off for both.
