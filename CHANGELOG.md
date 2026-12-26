# Changelog

## Unreleased

- `surface-x2-install` installs to the internal SSD: into free space beside Windows, or on the whole disk. Btrfs, optional
  encryption, systemd-boot, boot images kept up to date by pacman, and a copy of the last one that worked in the menu.
- Everything Omarchy enables is enabled: the internal SSD, writable UEFI variables, the TPM with its storage, the clock,
  the battery alarm, compressed swap in memory, its disk and network settings. Earlier builds had these off.
- "Restart into Windows" in the installed system.
- Linux 7.3.8 with Omarchy's `linux-omarchy-aarch64` 7.3.8-37 patches. New in those: the TPM no longer stops working on some
  starts or keeps the tablet from sleeping, sound stops cleanly for sleep, fixes for
  hardware video, and Wi-Fi no longer stalls on some Wi-Fi 7 routers.
- The kernel uses Omarchy's whole configuration. Earlier builds left out 5,900 drivers for other hardware, and with them by
  mistake about 70 for USB devices and the setting that corrects the hardware clock.
- `tools/build-all.sh` runs every build step and check in an Ubuntu virtual machine. Building on an ARM computer made packages of
  the wrong format before, and the base system's download address had a certificate that does not fit it.
- Firmware for USB network adapters (Realtek, MediaTek, Ralink, Broadcom).
- An installed system starts the audio processor as early as Omarchy does.
- Taken from Omarchy as well: sound and cameras are ready before the login looks for them, Wi-Fi power saving is really off,
  a firewall, memory settings by memory size, and drivers stay loadable after a kernel update until the restart. Network folders are
  closed before sleep, the clock is set when a network comes up, and encryption is set up for an SSD.
- The speakers use Omarchy's tuning and limiters, which copy Windows'. The kernel adds a limit of -18 dB, which can be lifted.
- `mesa-surface-x2`: Arch's Mesa with support for this tablet's graphics chip (from Omarchy) and faster compiling of large
  WebGPU shaders. Arch's own Mesa does not know the chip, so earlier builds would have drawn everything with the CPU.
- WebGPU and hardware video are on in Chromium. `qcom-va-driver` does the same for programs that use VA-API.
- Omarchy's `power-profiles-daemon`, so GNOME's power slider works.
- The audio processor's memory is kept away from Linux, which froze other laptops.
- Charge limits below 50 % are refused.
- The speed floor for programs and the NPU access rule are Omarchy's.
- The live image has GNOME. Safe mode starts in text.
- The power chips keep the temperature limits their firmware set, and no program can raise a temperature limit.
- A crashed USB-C processor is left alone instead of shut down.
- A frozen kernel restarts the tablet.
- The menu checks the boot image's hash before starting it.
- An X2 whose graphics speed grade is unknown runs at the lowest grade's clocks. Upstream allows every clock.
- CPU cores slow down at 95 °C. The upstream trees only had a shutdown limit.
- The unused USB controller that woke the tablet every five minutes is off
  ([omarchy-pkgs#6089](https://github.com/omacom/omarchy-pkgs/pull/6089)).
- USB4 firmware comes from Microsoft's download. Upstream reads it from the Windows partition.
- Live system that runs from memory, with verified updates and older versions in the menu.
