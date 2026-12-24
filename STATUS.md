# Status

**Buildable. Not cleared for a start on a tablet. Nothing has run on a Surface Pro 12.**

| | |
|---|---|
| Phase | Software finished for the OLED model. Three review cycles done |
| Works in a virtual machine | Loader, menu, start-up from memory, refusal on other computers and of damaged files |
| Checked in the built files | Kernel settings, safety patches, drivers, device trees, image contents |
| Sources | Linux 7.3.8, Omarchy packages `a66ab2e8`. All pins: [docs/SOURCES.md](docs/SOURCES.md) |
| Results and gates | [docs/TESTING.md](docs/TESTING.md) |

## What blocks the first start

1. The image was changed on 2026-12-24 (GNOME, speakers, graphics driver, WebGPU) and has to be rebuilt and pass every check again.
2. The owner's preparations in [INSTALL.md](INSTALL.md): BitLocker recovery key, a recovery stick that was tried, a backup.

The old UEFI version no longer blocks it (R17): the owner updated the tablet to 8.5140.155, installed Omarchy on it, and
reports that everything works. Nothing of this project has run on it yet.

The first start still needs the owner's explicit go-ahead. It follows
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
