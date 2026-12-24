# Starting from USB

There is no installer. Installing to the internal SSD is a later milestone and needs a separate decision.

**Stop here if [STATUS.md](STATUS.md) does not say "external boot candidate".**

## Before you start

1. Back up your files to something other than this tablet.
2. Save your BitLocker recovery key, and check that you can read it on another device. Windows can encrypt the drive
   without telling you. Windows will probably ask for this key while Secure Boot is off.
3. Make a Windows recovery USB stick with Microsoft's image for this exact model.
4. Charge above 60 % and connect the keyboard cover.
5. Read [RECOVERY.md](RECOVERY.md).

## Make the stick

Use a different stick from the Windows recovery stick.

1. Unplug every other external drive.
2. Format a USB stick of 4 to 32 GB as FAT32. **Formatting erases what you pick.** In Windows, open This PC, find the
   stick by its size and name, right-click it and choose Format. Look again before you press Start: picking another
   drive erases that one. Windows may not offer FAT32 above 32 GB. Use a smaller stick then, not a disk tool.
3. Copy the *contents* of `usb-files` to it, so that the stick has the folders `EFI` and `surface-x2`.
4. Eject the stick, plug it in again and check the copy. On Windows use `py` instead of `python3` and the stick's letter:

```bash
python3 tools/usb-files.py verify /path/to/stick
```

After the formatting, only files are copied.

## Secure Boot

The image is not signed, so the tablet starts it only with Secure Boot off. That is your decision, made by you in the
UEFI settings. This project never changes it. See [docs/SECURE-BOOT.md](docs/SECURE-BOOT.md).

## Start

1. Shut Windows down completely: hold Shift while clicking Shut down.
2. Plug the stick straight into a USB-C port, without a hub or dock.
3. Hold Volume Down and press the power button. Release Volume Down when the menu appears.
   If Windows starts instead, look in the UEFI settings under Boot configuration whether USB Storage is switched on.
4. The first time, choose "show every boot message", so that a problem can be read. After that use the first entry.
   If the screen goes dark or stops, restart and choose "safe mode".
5. When it says the system is in memory, you may unplug the stick.
6. Run this first:

```bash
sudo surface-x2-check
```

Turn the tablet off if a line says `FAIL` for temperature, CPU sensors, throttling, the SSD or UEFI variables, or if it gets
unusually hot. Follow [docs/PHYSICAL-VALIDATION.md](docs/PHYSICAL-VALIDATION.md) for the rest.

To return to Windows, turn off, unplug the stick and start normally.
