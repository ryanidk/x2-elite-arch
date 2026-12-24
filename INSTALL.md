# Starting from USB

There is no installer. Installing to the internal SSD is a later milestone and needs a separate decision.

**Stop here if [STATUS.md](STATUS.md) does not say "external boot candidate".**

## Before you start

1. Back up your files to something other than this tablet.
2. Save your BitLocker recovery key, and check that you can read it on another device. Windows can encrypt the drive
   without telling you. Changing Secure Boot can make Windows ask for this key.
3. Make a Windows recovery USB stick with Microsoft's image for this exact model.
4. Charge above 60 % and connect the keyboard cover.
5. Read [RECOVERY.md](RECOVERY.md).

## Make the stick

1. Format a USB stick of 4 GB or more as FAT32. **This erases the stick.** In Windows, use Explorer's Format command and
   check the drive letter.
2. Copy the *contents* of `usb-files` to it, so that the stick has the folders `EFI` and `surface-x2`.
3. Check the copy. On Windows use `py` instead of `python3` and the stick's letter:

```bash
python3 tools/usb-files.py verify /path/to/stick
```

No disk is written directly, so there is no way to pick the wrong one.

## Secure Boot

The image is not signed, so the tablet starts it only with Secure Boot off. That is your decision, made by you in the
UEFI settings. This project never changes it. See [docs/SECURE-BOOT.md](docs/SECURE-BOOT.md).

## Start

1. Shut Windows down: hold Shift while clicking Shut down.
2. Plug the stick straight into a USB-C port, without a hub or dock.
3. Hold Volume Down and press the power button. Release Volume Down when the menu appears.
4. Choose the first entry. If the screen goes dark or stops, restart and choose "safe mode".
5. When it says the system is in memory, you may unplug the stick.
6. Run this first:

```bash
sudo surface-x2-check
```

Turn the tablet off if a line says `FAIL` for temperature, throttling, the SSD or UEFI variables, or if it gets
unusually hot. Follow [docs/PHYSICAL-VALIDATION.md](docs/PHYSICAL-VALIDATION.md) for the rest.

To return to Windows, turn off, unplug the stick and start normally.
