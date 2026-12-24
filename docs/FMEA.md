# Failure modes

Severity (S), likelihood (L) and difficulty of noticing (D) from 1 to 5. RPN = S x L x D, after the controls.

| Failure | Effect | Control | S | L | D | RPN |
|---|---|---|---|---|---|---|
| CPU sensors report wrong values | No throttling | Several independent zones, firmware limits, 115 °C shutdown, `surface-x2-check` | 5 | 1 | 4 | 20 |
| Speaker cap wrong by design | Speaker damage | Speakers off by default | 4 | 1 | 4 | 16 |
| Screen stays dark | Cannot use it | Safe mode, power button | 2 | 3 | 1 | 6 |
| USB port resets during the copy | Start-up shell | Retry three times, other port | 1 | 3 | 1 | 3 |
| Stick has a bad block | Copy refused | SHA-256 before use | 1 | 2 | 1 | 2 |
| Stick removed during an update | Old version still starts | Copy, verify, rename, then menu | 1 | 2 | 1 | 2 |
| Wrong panel image on the tablet | Dark or dim screen | Check at run time, safe mode | 2 | 2 | 1 | 4 |
| Image started on another computer | Unknown | GRUB guard | 3 | 1 | 1 | 3 |
| A new kernel drops a safety setting | Loss of a layer | Build stops, other layers remain | 4 | 1 | 1 | 4 |
| A patch adds a node that undoes a rule | Loss of a layer | Tree inspection fails | 4 | 2 | 2 | 16 |
| Owner has no BitLocker key | Data out of reach | Instructions | 5 | 2 | 1 | 10 |
| ADSP crashes | No sound, maybe a USB reset | System in memory | 1 | 3 | 1 | 3 |
| Firmware file replaced at the source | Build stops | SHA-256 | 1 | 2 | 1 | 2 |

## Failures during start-up and use

| Failure | How it shows | Way back | Uncertainty |
|---|---|---|---|
| Kernel does not start | Dark or frozen screen, or restart | Power off, Windows starts as before | High until tried |
| Device tree wrong for this unit | Dark screen, dead ports, or a crash | Same | Medium: the tree is reported to work on other units |
| Start-up image lacks a driver | "No usable system image" | Shell, power off | Low: every supplier is checked |
| Boot image damaged on the stick | UEFI or GRUB error, then the older version | Older version | Low |
| Keyboard not found | No typing | USB keyboard, power button | Medium |
| Storage controller appears after all | `surface-x2-check` fails | Power off. No driver for it is present | Low |
| Graphics crash | Frozen picture | Safe mode | Medium |
| Sleep does not end | Dark screen | Hold the power button | Medium |
| Battery drains in sleep | Empty battery | Charge | Medium |
| Wi-Fi or Bluetooth missing | Not in the lists | USB network adapter | Low |
| Recovery stick unusable | Windows cannot be repaired | Microsoft support | Owner checks it before starting |
| Dependency changed in Arch Linux ARM | Build or VM test fails | Older image | Medium: versions are not pinned |
