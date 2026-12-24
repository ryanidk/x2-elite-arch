# Changelog

## Unreleased

- Linux 7.3.8 with Omarchy's `linux-omarchy-aarch64` 7.3.8-29 patches, with about a quarter of its modules.
- UEFI variables are read-only in the kernel.
- The keyboard cover's firmware update interface is gone.
- The TPM's secure storage drivers and device nodes are gone.
- Speakers are off. An opt-in device tree turns them on, limited to -18 dB by the kernel.
- The charge limit, the clock and the firmware storage are read-only. Raw I2C and firmware debug access are gone.
- Nothing is stored in the embedded controller by itself: no battery alarm, and a power profile only when you choose one with
  `surface-x2-power`.
- The speed floor for programs and the NPU access rule are Omarchy's.
- The live image has GNOME. Safe mode starts in text.
- The power chips keep the temperature limits their firmware set, and no program can raise a temperature limit.
- A crashed USB-C processor is left alone instead of shut down.
- A frozen kernel restarts the tablet.
- The menu checks the boot image's hash before starting it.
- systemd's installer, partitioner and related services are removed or masked.
- An X2 whose graphics speed grade is unknown runs at the lowest grade's clocks. Upstream allows every clock.
- CPU cores slow down at 95 °C. The upstream trees only had a shutdown limit.
- The unused USB controller that woke the tablet every five minutes is off
  ([omarchy-pkgs#6089](https://github.com/omacom/omarchy-pkgs/pull/6089)).
- USB4 firmware comes from Microsoft's download. Upstream reads it from the Windows partition.
- Live system that runs from memory, with verified updates and older versions in the menu.
