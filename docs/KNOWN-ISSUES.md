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
| Installation | Later milestone |

## Expected

- The kernel log warns `Unknown panel SDC` for the SDC423A OLED panel. It then uses slower, safe panel timings.
- Pen input is unconfirmed for the ELAN digitizer. Touch is reported to work upstream.
- The Wi-Fi power saving modes are off, because downloads stall with them. This costs some battery.
- One USB-C plug direction may run at USB 2 speed in safe mode.
- A start copies the whole system from the stick, which can take a minute.
- UEFI 6.4600.155 is older than every unit in the upstream reports.
