# Status

**External boot candidate for the OLED model. First started from USB on a Surface Pro 12 on 2026-12-27, not validated.**

Reported by the owner: the normal entry reaches GNOME without a `FAIL`, and the screen, keyboard cover, touchpad, touch, pen, Wi-Fi,
Bluetooth, brightness, speakers, WebGPU and the fan work. It runs without the stick, stays at 77 to 82 °C under full load, and Windows
starts as before. Two faults are fixed here, and the fixes worked when done by hand on the tablet: no cameras, and a **black screen** in safe mode
and "show every boot message". The next image has to show it. Sleep works for 15 minutes. Not tried: a night asleep, the microphone, installation.

The next step is a start from the USB stick, without installing. Install only after that worked, see [INSTALL.md](INSTALL.md).

| | |
|---|---|
| Phase | Everything of Omarchy that is no desktop, brand or preinstalled program was put back, see [docs/OMARCHY.md](docs/OMARCHY.md). Built and checked as kernel 7.3.8-7, support package 1-9 |
| Works in a virtual machine | Loader, menu, GNOME, power profiles, start-up from memory, refusal on other computers and of damaged files, both ways to install, start from the SSD, repair after a broken update, snapshots that can be started and put back |
| Checked in the built files | Kernel settings, safety patches, drivers, device trees, image contents |
| Sources | Linux 7.3.8, Omarchy packages `d0ed8017`. All pins: [docs/SOURCES.md](docs/SOURCES.md) |
| Results and gates | [docs/TESTING.md](docs/TESTING.md) |

## What is needed before the first start

1. An image built and checked by the owner with [BUILD.md](BUILD.md), because it contains firmware that may not be passed on.
   Done on an ARM virtual machine, by the owner's report.
2. The owner's preparations in [INSTALL.md](INSTALL.md): BitLocker recovery key, a recovery stick that was tried, a backup.
3. The owner's explicit go-ahead.

The old UEFI version no longer blocks it (R17): the owner updated the tablet to 8.5140.155, installed Omarchy on it, and
reports that everything works.

The first start follows
[docs/PHYSICAL-VALIDATION.md](docs/PHYSICAL-VALIDATION.md).

## Decisions

- Runs from memory, so a USB-C reset cannot take the system away.
- GRUB starts the image from memory, because systemd's stub can otherwise store a permanent UEFI variable.
- Everything Omarchy enables is on, as the owner asked: SSD, UEFI variables, TPM, clock. What still differs:
  [docs/OMARCHY.md](docs/OMARCHY.md#different-on-purpose).
- The installer never resizes a partition and never uses Windows' boot partition.

## Open

- LCD image: not built.
- Other risks that only a start can settle: R18. The next image has to show that the black screen of safe mode (R11) is gone.
- [Known issues](docs/KNOWN-ISSUES.md).
