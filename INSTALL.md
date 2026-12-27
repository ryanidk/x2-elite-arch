# Starting from USB, and installing

The stick starts a live system that leaves the SSD alone. [Installing](#install) is a separate step you start yourself.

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
4. **Look at your UEFI version** (Windows: `msinfo32`, "BIOS Version/Date"). It should be 8.5140.155, on which this hardware
   support is reported to work. If it is older, let Windows Update install the newer firmware first. It cannot go back.
5. Charge above 60 % and connect the keyboard cover.

## Make the stick

Use a different stick from the Windows recovery stick.

1. Unplug every other external drive.
2. Format the stick as FAT32. **Formatting erases what you pick.** In Windows, open This PC, find the stick by its size and
   name, right-click it and choose Format. Look again before you press Start: picking another drive erases that one.
   Windows may not offer FAT32 above 32 GB. Use a smaller stick then, not a disk tool.
   On a Mac, use Disk Utility: show all devices, pick the stick itself, format "MS-DOS (FAT)", scheme "Master Boot Record".
3. Copy the *contents* of `usb-files` to it, so that the stick has the folders `EFI` and `surface-x2`.
4. Eject the stick and plug it in again. Then check the copy. **Do not skip this.** On Linux or a Mac
   (there the stick is `/Volumes/` and its name):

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
5. Safe mode ends in a text login, the normal entry in GNOME. Run this first, in GNOME with the Console app:

```bash
sudo surface-x2-check
```

Turn the tablet off if a line says `FAIL` for temperature, CPU sensors, throttling or the USB-C processor, or if it gets unusually hot. Follow [docs/PHYSICAL-VALIDATION.md](docs/PHYSICAL-VALIDATION.md) for the rest.
It says when to use the normal entry. On the one tablet tried so far, the screen goes black in
"show every boot message" and in safe mode, although the system runs. Turn it off then and choose the normal entry.

## Install

**This changes the SSD.** Do it only when the live system works well on your tablet, with a backup, the BitLocker key and a
tried recovery stick at hand, and the charger connected.

To keep Windows, make room first. In Windows, right-click the Start button, open Disk Management, right-click `C:` and
choose Shrink Volume. Free at least 32 GB, better 100 GB. Leave the space unallocated. If Omarchy is on the disk and you no
longer want it, delete its partitions in the live system's Disks app: look at sizes and names twice, and never delete
Windows', recovery or "EFI system" partitions you are not sure about.

Then start the normal entry and open "Install Arch Linux ARM", or run:

```bash
sudo surface-x2-install
```

It asks everything first and writes nothing before the last question:

- `beside` uses the free space and leaves every other partition as it is. Then type `install`.
- `erase` deletes **everything**: Windows, its recovery and all files. Then type `erase` and the disk's name.

It makes a boot partition of 2 GB and a Btrfs partition, encrypted if you say so, copies the system, and adds itself to
the tablet's boot menu in first place. Your Wi-Fi networks from the live system are kept. Afterwards unplug the stick and restart.

To start Windows, open "Restart into Windows". Secure Boot must stay off for the installed system.

## After a bad update

The start menu has the last boot image that worked and a snapshot of the system from before each of the last five updates. Start
one. If it is good, make it the system again and restart:

```bash
sudo surface-x2-snapshot restore
```

Your files in `/home` stay as they are. `sudo surface-x2-snapshot create "before I try this"` makes one by hand.

## Back to Windows

Without an installation: turn off, unplug the stick and start normally. Turn Secure Boot back on when you are done.
