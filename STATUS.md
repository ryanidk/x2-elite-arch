# Status

**Buildable. It has never run on a Surface Pro 12.**

One test is still running: repairing a broken update after an installation over the whole disk. Everything else that does not
need the tablet passed. If that passes too, this is an external boot candidate for the OLED model.

| | |
|---|---|
| Phase | Last test running |
| Works in a virtual machine | Loader, menu, GNOME, power profiles, start-up from memory, refusal on other computers and of damaged files, both ways to install, start from the SSD |
| Checked in the built files | Kernel settings, safety patches, drivers, device trees, image contents |
| Sources | Linux 7.3.8, Omarchy packages `d0ed8017`. All pins: [docs/SOURCES.md](docs/SOURCES.md) |
| Results and gates | [docs/TESTING.md](docs/TESTING.md) |

## What is needed before the first start

1. An image built and checked by the owner with [BUILD.md](BUILD.md), because it contains firmware that may not be passed on.
2. The owner's preparations in [INSTALL.md](INSTALL.md): BitLocker recovery key, a recovery stick that was tried, a backup.
3. The owner's explicit go-ahead.

The old UEFI version no longer blocks it (R17): the owner updated the tablet to 8.5140.155, installed Omarchy on it, and
reports that everything works. Nothing of this project has run on it yet.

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
- Other risks that only a start can settle: R11, R13, R18.
- [Known issues](docs/KNOWN-ISSUES.md).
