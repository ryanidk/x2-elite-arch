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
