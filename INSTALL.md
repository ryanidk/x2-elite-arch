# Starting from USB

There is no installer. Installing to the internal SSD is a later milestone and needs a separate decision.

**Stop here if [STATUS.md](STATUS.md) does not say "external boot candidate".**

Keep this page open on another device. Have [RECOVERY.md](RECOVERY.md) there too.

## What you need

- The files in `build/out-oled/usb-files`, made with [BUILD.md](BUILD.md) on **another computer with Linux**. They cannot
  be downloaded ready-made, because they contain firmware that may not be passed on. The tablet alone is not enough.
- A USB-C stick of 4 to 32 GB, and a second one for Windows recovery.
- The keyboard cover. A wired USB keyboard is a useful spare, as the cover may not work in the start menu.

## Before you start

1. Back up your files to something other than this tablet.
2. Save your BitLocker recovery key, and check that you can read it on another device. Windows can encrypt the drive
   without telling you. If you use a Microsoft account, look at <https://account.microsoft.com/devices/recoverykey>.
3. Make a Windows recovery stick with Microsoft's image for this exact model:
   <https://support.microsoft.com/surface-recovery-image>.
4. **Look at your UEFI version** (Windows: `msinfo32`, "BIOS Version/Date"). Version 6.4600.155 is older than every tablet
   this kernel was reported to run on; those start at 7.4560.155. What happens on an older one is not known. Either let
   Windows Update install the newer firmware first, which is what we suggest, or accept that you are the first to try.
   Windows Update cannot go back to the old version.
5. Charge above 60 % and connect the keyboard cover.

## Make the stick

Use a different stick from the Windows recovery stick.

1. Unplug every other external drive.
2. Format the stick as FAT32. **Formatting erases what you pick.** In Windows, open This PC, find the stick by its size and
   name, right-click it and choose Format. Look again before you press Start: picking another drive erases that one.
   Windows may not offer FAT32 above 32 GB. Use a smaller stick then, not a disk tool.
3. Copy the *contents* of `usb-files` to it, so that the stick has the folders `EFI` and `surface-x2`.
4. Eject the stick and plug it in again. Then check the copy. **Do not skip this.** On the Linux computer:

```bash
python3 tools/usb-files.py verify /path/to/stick
```

On Windows, install Python from <https://www.python.org>, copy `tools/usb-files.py` over, and use the stick's letter:

```powershell
py usb-files.py verify E:\
```

After the formatting, only files are copied.

## Secure Boot

The image is not signed, so the tablet starts it only with Secure Boot off. This project never changes it. If you decide to:

1. Read [docs/SECURE-BOOT.md](docs/SECURE-BOOT.md), and have the recovery key from above at hand.
2. Shut Windows down completely: hold Shift while clicking Shut down.
3. Hold Volume Up and press the power button. Release Volume Up when the UEFI settings appear.
4. Under Security, change Secure Boot to off. Write down what it was before.
5. Leave the settings. If Windows starts now and asks for the recovery key, that is expected. Enter it, or shut down.

## Start

1. With the tablet off, plug the stick straight into a USB-C port, without a hub or dock.
2. Hold Volume Down and press the power button. Release Volume Down when the menu appears.
   If Windows starts instead, look in the UEFI settings under Boot configuration whether USB Storage is switched on.
3. **Press an arrow key at once.** The menu starts its first entry after 10 seconds, and any key stops the countdown.
   The first time, choose "show every boot message": it is the most cautious entry, and a problem can be read.
   If the keyboard does not work in the menu, turn the tablet off and use a wired USB keyboard in the other port.
4. When it says the system is in memory, you may unplug the stick.
5. Run this first:

```bash
sudo surface-x2-check
```

Turn the tablet off if a line says `FAIL` for temperature, CPU sensors, throttling, the SSD, UEFI variables or the USB-C
processor, or if it gets unusually hot. Follow [docs/PHYSICAL-VALIDATION.md](docs/PHYSICAL-VALIDATION.md) for the rest.
It says when to use the normal entry. If the screen goes dark or stops there, restart and choose "safe mode".

## Back to Windows

Turn off, unplug the stick and start normally. Turn Secure Boot back on when you are done.
