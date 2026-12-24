# Changelog

## Unreleased

- Linux 7.3.8 with Omarchy's `linux-omarchy-aarch64` 7.3.8-32 patches, with about a quarter of its modules.
- UEFI variables are read-only in the kernel.
- The keyboard cover's firmware update interface is gone.
- The TPM's secure storage drivers and device nodes are gone.
- The speakers use Omarchy's tuning and limiters, which copy Windows'. The kernel adds a limit of -18 dB, which can be lifted.
- `mesa-surface-x2`: Arch's Mesa with support for this tablet's graphics chip (from Omarchy) and faster compiling of large
  WebGPU shaders. Arch's own Mesa does not know the chip, so earlier builds would have drawn everything with the CPU.
- WebGPU and hardware video are on in Chromium. `qcom-va-driver` does the same for programs that use VA-API.
- Omarchy's `power-profiles-daemon`, so GNOME's power slider works.
- The audio processor's memory is kept away from Linux, which froze other laptops.
- Charge limits below 50 % are refused.
- The clock and the firmware storage are read-only. Raw I2C and firmware debug access are gone.
- The battery alarm is not stored in the embedded controller.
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
