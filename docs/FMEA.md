# Failure modes

Severity (S), likelihood (L) and difficulty of noticing (D) from 1 to 5. RPN = S x L x D, after the controls.

| Failure | Effect | Control | S | L | D | RPN |
|---|---|---|---|---|---|---|
| CPU sensors report wrong values | No throttling | Several independent zones, firmware limits, 115 °C shutdown, `surface-x2-check` | 5 | 1 | 4 | 20 |
| Speaker limiters wrong or missing | Speaker damage | The normal output needs them, health check. What goes around them is not limited below 0 dB, by the owner's choice | 4 | 2 | 3 | 24 |
| Arch's graphics driver gets installed | Slow, warm | It conflicts with ours, health check | 2 | 2 | 1 | 4 |
| Screen stays dark | Cannot use it | Power button, older version on the stick | 2 | 3 | 1 | 6 |
| USB port resets during the copy | Start-up shell | Retry three times, other port | 1 | 3 | 1 | 3 |
| Stick has a bad block | Copy refused | SHA-256 before use | 1 | 2 | 1 | 2 |
| Stick removed during an update | Old version still starts | Copy, verify, rename, then menu | 1 | 2 | 1 | 2 |
| Wrong panel image on the tablet | Dark or dim screen | Check at run time | 2 | 2 | 1 | 4 |
| Image started on another computer | Unknown | GRUB guard | 3 | 1 | 1 | 3 |
| A new kernel drops a safety setting | Loss of a layer | Build stops, other layers remain | 4 | 1 | 1 | 4 |
| A patch adds a node that undoes a rule | Loss of a layer | Tree inspection fails | 4 | 2 | 2 | 16 |
| Owner has no BitLocker key | Data out of reach | Instructions | 5 | 2 | 1 | 10 |
| USB-C processor crashes | USB-C and perhaps charging stop | Linux leaves it alone (patch 9012); the check says to turn off | 2 | 2 | 2 | 8 |
| Linux freezes while hot | No throttling by Linux | Processors watch each other, restart after a freeze. Firmware limits stay on | 4 | 2 | 2 | 16 |
| All processors freeze at once | No restart | Firmware limits, power button | 4 | 1 | 2 | 8 |
| Embedded controller keeps a profile, charge limit or battery alarm from Linux | Fan, speed or charge differ in Windows | Switches in Windows for the first two, no limit below 50 % | 1 | 3 | 2 | 6 |
| UEFI boot entries damaged | Tablet does not find its system | Volume Down starts a stick, recovery stick, only one entry is added | 3 | 1 | 2 | 6 |
| Installation stops half-way beside Windows | Space not usable | New partitions are removed again, Windows' are not touched | 2 | 2 | 1 | 4 |
| Wrong disk or mode chosen | Files lost | Only internal unused disks are listed, typed words, backup | 5 | 1 | 1 | 5 |
| Update makes a boot image that does not start | Linux does not start | "Last boot image that worked" in the start menu | 2 | 2 | 1 | 4 |
| TPM storage misbehaves | BitLocker asks for the key | Omarchy's tested driver, recovery key | 4 | 1 | 2 | 8 |
| UEFI refuses the unsigned loader | Windows starts | Expected with Secure Boot on; nothing changes | 1 | 4 | 1 | 4 |
| Battery runs empty | Sudden power-off, only memory is lost | Level in the check | 1 | 3 | 2 | 6 |
| ADSP crashes | No sound, maybe a USB reset | System in memory | 1 | 3 | 1 | 3 |
| Firmware file replaced at the source | Build stops | SHA-256 | 1 | 2 | 1 | 2 |

## Failures during start-up and use

| Failure | How it shows | Way back | Uncertainty |
|---|---|---|---|
| Kernel does not start | Dark or frozen screen, or restart | Power off, Windows starts as before | High until tried |
| Device tree wrong for this unit | Dark screen, dead ports, or a crash | Same | Medium: the tree is reported to work on other units |
| Start-up image lacks a driver | "No usable system image" | Shell, power off | Low: every supplier is checked |
| Boot image damaged on the stick | GRUB compares its hash and refuses it, then starts the older version | Older version | Low |
| Loader damaged on the stick | UEFI error, or Windows starts | Copy the files again | Low |
| Encrypted Linux root cannot be opened | "No key available", then asked again | Check the keyboard layout. Without the passphrase the files are lost | Low |
| Keyboard not found | No typing | USB keyboard, power button | Medium |
| Graphics crash | Frozen picture | Safe mode | Medium |
| Sleep does not end | Dark screen | Hold the power button | Medium |
| Battery drains in sleep | Empty battery | Charge | Medium |
| Wi-Fi or Bluetooth missing | Not in the lists | USB network adapter | Low |
| Recovery stick unusable | Windows cannot be repaired | Microsoft support | Owner checks it before starting |
| Dependency changed in Arch Linux ARM | Build or VM test fails | Older image | Medium: versions are not pinned |
