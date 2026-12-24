# Status

**Buildable. Not cleared for a start on a tablet. Nothing has run on a Surface Pro 12.**

| | |
|---|---|
| Phase | Software finished for the OLED model. Three review cycles done |
| Works in a virtual machine | Loader, menu, start-up from memory, refusal on other computers and of damaged files |
| Checked in the built files | Kernel settings, safety patches, drivers, device trees, image contents |
| Sources | Linux 7.3.8, Omarchy packages `a3080a17`. All pins: [docs/SOURCES.md](docs/SOURCES.md) |
| Results and gates | [docs/TESTING.md](docs/TESTING.md) |

## What blocks the first start

1. **R17.** The target tablet has UEFI 6.4600.155. Every tablet in the upstream reports had 7.4560.155 or later. Linux relies
   on that firmware for USB-C, charging and start-up. Either Windows Update brings a newer version, or the owner
   accepts the risk knowingly.
2. The owner's preparations in [INSTALL.md](INSTALL.md): BitLocker recovery key, a recovery stick that was tried, a backup.

After that the state becomes "external boot candidate", and the first start still needs the owner's explicit go-ahead.
It follows [docs/PHYSICAL-VALIDATION.md](docs/PHYSICAL-VALIDATION.md).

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
