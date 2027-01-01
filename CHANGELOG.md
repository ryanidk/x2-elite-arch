# Changelog

## Unreleased

- Omarchy's fixes up to 2027-01-01. Kernel patches 7.3.8-42: errors when the speakers' connection or the memory paths cannot be switched on are
  no longer ignored; the other six are for other computers. Mesa: a crash of Chromium's graphics process with hardware video. AV1 video is left to the
  processor. The login screen cannot open the speakers and cameras. A security chip that does not answer no longer restarts the computer.
- Two-finger scrolling has Omarchy's speed, 0.4 of GNOME's. The pointer, zooming and other gestures are as before.
  Chromium scrolls as far as GNOME's programs do.
- More settings from Omarchy's desktop folders: key repeat, pasting with the middle button, a silent terminal, a lock when the cover closes on
  the charger, the installer's keyboard layout for the desktop, an SSH agent, letter shapes for Chinese, Japanese and Korean, a larger graphics cache.
- Installed systems keep `/tmp` on the disk instead of in memory, and empty it at each start, as in Omarchy.
- The drivers that switch the power of the cameras and the video decoder are in the start-up image. In the live system the cameras
  were missing without that. The health check no longer takes the pen's battery for the tablet's, and shows the speed of the fan.
- Chromium has three more of Omarchy's switches for video on the graphics hardware, and going back and forward with two fingers.
- Safe mode and "show every boot message" use the same drivers as the normal entry, except the SSD's. The screen went black on the
  tablet without them.
- Restored from Omarchy, which has it on and earlier builds left out: snapshots before every update that can be started and put back,
  printing and finding devices nearby, `ddcutil`, network folders and phones, fonts for all scripts, all firmware, the performance
  profile while plugged in, short shutdown, log and memory limits, login attempts, `sudo` and SSH settings, `ntsync`, signed
  drivers, `sched_ext` and type information in the kernel, the kernel headers package, `xpadneo`, and all of Mesa's drivers.
- The installed system no longer sleeps by itself after 15 minutes, which is GNOME's own setting, and the power button opens a menu.
- `manifests/omarchy.tsv` lists every system file and package of Omarchy with what became of it, and `tools/compare-omarchy.py` checks it.
- The installed system's boot partition has 2 GB, and logs and package files have their own Btrfs subvolumes, as in Omarchy.
- Boot images are signed when you have made keys with `sbctl`. Nothing puts a key into UEFI.
- `surface-x2-install` installs to the internal SSD: into free space beside Windows, or on the whole disk. Btrfs, optional
  encryption, systemd-boot, boot images kept up to date by pacman, and a copy of the last one that worked in the menu.
- Everything Omarchy enables is enabled: the internal SSD, writable UEFI variables, the TPM with its storage, the clock,
  the battery alarm, compressed swap in memory, its disk and network settings. Earlier builds had these off.
- "Restart into Windows" in the installed system.
- Linux 7.3.8 with Omarchy's `linux-omarchy-aarch64` patches. New in 7.3.8-37: the TPM no longer stops working on some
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
- The speakers use Omarchy's tuning and limiters, which copy Windows', at Omarchy's level. The kernel's limit of -18 dB from earlier builds is lifted.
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
