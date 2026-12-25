# Recovery

The live system stores nothing in the tablet by itself, so the cure for most problems with it is to turn it off and start
Windows. If you installed, start the stick to repair.

| Problem | What to do |
|---|---|
| Frozen or dark screen | Hold the power button until it turns off (up to 20 seconds). Unplug the stick. Start normally |
| Panic text, then a restart after 30 seconds to 2 minutes | Expected. Photograph the text if you can |
| "The boot image is damaged and was not started" | Copy the files to the stick again and run `verify` |
| The picture freezes, then the tablet restarts after about a minute | Expected when Linux hangs. Choose safe mode. Report it |
| USB-C or charging stops working under Linux | Turn the tablet off completely and on again |
| "No usable system image" and a shell | Try the other port. Type `exit` to look again, or turn off |
| The menu says "Not a Surface Pro 13-inch, 12th Edition" | The image is for another model. Nothing was started |
| "Secure Boot violation" or straight to Windows | Secure Boot is on, or the stick was not found |
| A new version does not start | Choose the older version in the menu, or see [docs/ROLLBACK.md](docs/ROLLBACK.md) |
| Windows asks for a BitLocker key while Secure Boot is off | Expected. Enter the recovery key, or turn Secure Boot back on first |
| It still asks after Secure Boot is back on and you entered the key once | Not expected. Stop using the image and report it |
| Windows does not start | Use Microsoft's recovery stick for this model |
| The tablet gets very hot | Turn it off and let it cool. Do not start this system again. Report it |
| It does not turn on at all | Charge it for 30 minutes, then hold the power button for 20 seconds. After that, contact Microsoft |

Microsoft's own instructions and recovery images are at <https://support.microsoft.com/surface-recovery-image>.

## The installed system

| Problem | What to do |
|---|---|
| It does not start after an update | Choose "Arch Linux ARM, last boot image that worked" in the start menu (press a key when it shows). Then run `sudo surface-x2-update-boot`, or put the older package back with `pacman -U` |
| The tablet starts Windows instead | UEFI settings (Volume Up while turning on), Boot configuration: move "Arch Linux ARM" up. Or start the stick and repair as below |
| The passphrase is refused | Check the keyboard layout you chose, and Caps Lock |
| Nothing is found to start | Start the stick, and repair as below |

To repair from the stick, find the partitions with `lsblk -f`, then (without encryption, leave out the first line and use the
partition's own name):

```bash
sudo cryptsetup open /dev/nvme0n1pROOT root
```

```bash
sudo mount -o subvol=@ /dev/mapper/root /mnt && sudo mount /dev/nvme0n1pBOOT /mnt/boot && sudo arch-chroot /mnt surface-x2-update-boot
```

If the tablet finds nothing to start at all, put the loader and its entry back too. `N` is the number of the "Arch boot" partition:

```bash
sudo arch-chroot /mnt bootctl --no-variables install
```

```bash
sudo efibootmgr --create --disk /dev/nvme0n1 --part N --label "Arch Linux ARM" --loader '\EFI\systemd\systemd-bootaa64.efi'
```

## Remove the installed system

1. Start Windows with "Restart into Windows", and check that it works.
2. Start the stick. In the Disks app delete the two partitions named "Arch boot" and "Arch root". Nothing else.
3. Remove the boot entry. The first command shows its four digits, the second uses them:

```bash
efibootmgr | grep "Arch Linux ARM"
```

```bash
sudo efibootmgr --delete-bootnum --bootnum XXXX
```

4. Turn Secure Boot back on. In Windows' Disk Management, extend `C:` over the free space.

The partition table from before the installation is kept in `/etc/surface-x2/partitions.before`, as text for `sfdisk`.

## If something changed that should not have

The live system changes the SSD and UEFI variables only when you tell it to. Like any boot loader it adds measurements to the
TPM that disappear at the next restart. Linux also talks to the embedded controller, as Windows does. If Windows' files or
settings changed without your doing, stop using the image, keep
the stick as it is, and open an issue with the report from `surface-x2-check --report`. Read the report first. It leaves
out addresses and serial numbers, but check it yourself.
