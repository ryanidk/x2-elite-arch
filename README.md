# Arch Linux ARM for the Surface Pro 13-inch, 12th Edition (Snapdragon X2)

A plain Arch Linux ARM port for one tablet, built on
[Omarchy](https://github.com/omacom/omarchy)'s kernel and hardware work without its desktop.
Unofficial: not a release of Arch Linux, Arch Linux ARM, Omarchy or Microsoft.

> **Status: external boot candidate for the OLED model: every check that does not need the tablet passed. It has never started on a real tablet.** See [STATUS.md](STATUS.md).

A USB stick starts a live system that runs from memory. From there you can install to the internal SSD, beside Windows or
instead of it, with encryption. Until you do, it writes nothing to the SSD by itself, and it never flashes firmware or resizes Windows.
No one can promise that an operating system port is without risk:
read [docs/SAFETY-AUDIT.md](docs/SAFETY-AUDIT.md) first.

## What is here

| Path | What |
|---|---|
| `packages/linux-surface-x2` | Linux 7.3.8 with Omarchy's patches, a smaller configuration, and this project's safety changes |
| `packages/surface-x2-support` | Hardware detection, health check, installer, boot images, audio, cameras, sleep, network addresses |
| `packages/mesa-surface-x2` | Graphics driver that knows this tablet's chip, which Arch's does not yet |
| `packages/omarchy-power-profiles-daemon`, `qcom-va-driver`, `iptsd` | Omarchy's recipes, unchanged: power slider, hardware video, touch and pen |
| `packages/surface-x2-firmware` | Downloads and unpacks firmware from Microsoft and Qualcomm on your computer |
| `image` | Builds the live USB files |
| `tools/usb-files.py` | Verifies and updates a stick, and keeps the previous version |

Firmware is not in this repository and may not be redistributed. Do not publish an image you build.

## Next

[BUILD.md](BUILD.md) to build it, [INSTALL.md](INSTALL.md) to start it from USB and to install,
[RECOVERY.md](RECOVERY.md) if something goes wrong.

Omarchy's authors and the kernel developers named in each patch did most of the work here.
[docs/SOURCES.md](docs/SOURCES.md) lists every source, [docs/OMARCHY.md](docs/OMARCHY.md) what was taken and what was not.
