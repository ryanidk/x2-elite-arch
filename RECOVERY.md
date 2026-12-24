# Recovery

The live system stores nothing in the tablet, so the cure for most problems is to turn it off and start Windows.

| Problem | What to do |
|---|---|
| Frozen or dark screen | Hold the power button until it turns off (up to 20 seconds). Unplug the stick. Start normally |
| Panic text, then a restart after 30 seconds to 2 minutes | Expected. Photograph the text if you can |
| "The boot image is damaged and was not started" | Copy the files to the stick again and run `verify` |
| The picture freezes, then the tablet restarts after about a minute | Expected when Linux hangs. Choose safe mode. Report it |
| USB-C or charging stops working under Linux | Turn the tablet off completely and on again |
| "No usable system image" and a shell | Try the other port. Type `exit` to look again, or turn off |
| The menu says "Not a Surface Pro 13-inch, 12th Edition" | The image is for another model. Nothing was started |
| "Secure Boot violation" or straight to Windows | Secure Boot is on, or the stick was not found |
| A new version does not start | Choose the older version in the menu, or see [docs/ROLLBACK.md](docs/ROLLBACK.md) |
| Windows asks for a BitLocker key while Secure Boot is off | Expected. Enter the recovery key, or turn Secure Boot back on first |
| It still asks after Secure Boot is back on and you entered the key once | Not expected. Stop using the image and report it |
| Windows does not start | Use Microsoft's recovery stick for this model |
| The tablet gets very hot | Turn it off and let it cool. Do not start this system again. Report it |
| It does not turn on at all | Charge it for 30 minutes, then hold the power button for 20 seconds. After that, contact Microsoft |

Microsoft's own instructions and recovery images are at <https://support.microsoft.com/surface-recovery-image>.

## If something changed that should not have

The design prevents lasting changes to the SSD, UEFI variables and the TPM. (Like any boot loader, it adds
measurements to the TPM that disappear at the next restart. Linux also talks to the embedded
controller, as Windows does, to receive its events and to run the keyboard cover. The
only settings sent to it are the power profile and, if you set one, the charge limit. Windows has both switches too.) If you see a sign of one, stop using the image, keep
the stick as it is, and open an issue with the report from `surface-x2-check --report`. Read the report first. It leaves
out addresses and serial numbers, but check it yourself.
