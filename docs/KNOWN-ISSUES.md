# Known issues

## Not available

| Feature | Why |
|---|---|
| Speakers | Off for safety. The full protection chain is not verified for this board |
| Internal SSD | Hidden in the live system |
| TPM, BitLocker volumes, fingerprint and face sign-in | TPM storage writes are a risk to Windows. No drivers for the rest |
| Light, rotation and other sensors | They need a DSP registry that the DSP writes to. Only done upstream for another model |
| Sound over DisplayPort | Upstream wires it on other boards only. It would need a new audio topology tested on this board |
| NPU | Upstream work is not finished |
| Hibernation | Not supported on this chip |
| Power profiles (quiet, balanced, performance) | They change a setting in the embedded controller, which Windows may keep |
| Installation | Later milestone |

## Expected

- The kernel log warns `Unknown panel SDC` for the SDC423A OLED panel. It then uses slower, safe panel timings.
- Pen input is unconfirmed for the ELAN digitizer. Touch is reported to work upstream.
- The Wi-Fi power saving modes are off, because downloads stall with them. This costs some battery.
- One USB-C plug direction may run at USB 2 speed in safe mode.
- A start copies the whole system from the stick, which can take a minute.
- `pacman` works after the signing keys are made, about a minute after the start. The package list must be fetched first
  with `pacman -Sy`. Everything installed is gone after a restart.
- `ddcutil` and `i2cdetect` do not work. The interface they need can write to power chips.
- The menu checks the boot image before it starts it. How long that takes on the tablet is not known.
- The charge limit can be read but not set.
- UEFI 6.4600.155 is older than every unit in the upstream reports.
