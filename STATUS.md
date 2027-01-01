# Status

**External boot candidate for the OLED model. First started from USB on a Surface Pro 12 on 2026-12-27, not validated.**

Reported by the owner: the normal entry reaches GNOME without a `FAIL`, and the screen, keyboard cover, touchpad, touch, pen, Wi-Fi,
Bluetooth, brightness, speakers, microphones (quiet), WebGPU and the fan work. It runs without the stick, stays at 77 to 82 °C under full load, and Windows
starts as before. The first image had no cameras and a black screen in safe mode and "show every boot message"; with the second
(support package 1-10) all of these work there. Sleep works, also for a night. Video in Chromium uses the graphics
hardware. The speakers stopped once when a
microphone test started, and have not since. Not tried: installation.

The next image is due for the changes since then, and needs the kernel and the graphics driver built again: Omarchy's fixes up to
2027-01-01 (kernel package 7.3.8-8, Mesa 26.3.3-3, `qcom-va-driver` -3, support package 1-14). Installing is the owner's own decision after that, see [INSTALL.md](INSTALL.md).

| | |
|---|---|
| Phase | Everything of Omarchy that is no desktop, brand or preinstalled program was put back, see [docs/OMARCHY.md](docs/OMARCHY.md). Built and checked as kernel 7.3.8-7, support package 1-10 |
| Works in a virtual machine | Loader, menu, GNOME, power profiles, start-up from memory, refusal on other computers and of damaged files, both ways to install, start from the SSD, repair after a broken update, snapshots that can be started and put back |
| Checked in the built files | Kernel settings, safety patches, drivers, device trees, image contents |
| Sources | Linux 7.3.8, Omarchy packages `43f4bda3`. All pins: [docs/SOURCES.md](docs/SOURCES.md) |
| Results and gates | [docs/TESTING.md](docs/TESTING.md) |

## What is needed before installing

1. The new image, built and checked with [BUILD.md](BUILD.md), and a start from USB with it. The second image passed everything,
   `vm-test` included, on the owner's ARM virtual machine.
2. The owner's preparations in [INSTALL.md](INSTALL.md): BitLocker recovery key, a recovery stick that was tried, a backup, free space.
3. The owner's explicit go-ahead.

## Decisions

- Runs from memory, so a USB-C reset cannot take the system away.
- GRUB starts the image from memory, because systemd's stub can otherwise store a permanent UEFI variable.
- Everything Omarchy enables is on, as the owner asked: SSD, UEFI variables, TPM, clock. What still differs:
  [docs/OMARCHY.md](docs/OMARCHY.md#different-on-purpose).
- The installer never resizes a partition and never uses Windows' boot partition.

## Open

- LCD image: not built.
- Other risks that only a start can settle: R18.
- [Known issues](docs/KNOWN-ISSUES.md).
