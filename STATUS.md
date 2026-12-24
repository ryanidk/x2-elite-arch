# Status

**External boot candidate, OLED model only. It has never run on a Surface Pro 12.**

That means: the checks marked as passed in [docs/TESTING.md](docs/TESTING.md) are the evidence, no serious software risk is
open, and a first start from a USB stick can be decided on. It does not mean that it is known to start.

| | |
|---|---|
| Phase | Software finished for the OLED model. Four review cycles done |
| Works in a virtual machine | Loader, menu, GNOME, power profiles, start-up from memory, refusal on other computers and of damaged files |
| Checked in the built files | Kernel settings, safety patches, drivers, device trees, image contents |
| Sources | Linux 7.3.8, Omarchy packages `a66ab2e8`. All pins: [docs/SOURCES.md](docs/SOURCES.md) |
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
- Drivers that can store something in the tablet are left out or made read-only: SSD, TPM, UEFI variables, embedded
  controller, keyboard cover, power chips.
- No installer.

## Open

- LCD image: not built.
- Other risks that only a start can settle: R11, R13, R18.
- [Known issues](docs/KNOWN-ISSUES.md).
