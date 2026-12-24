# Validation on the tablet

**Nothing in this list has been done.** Do it only when STATUS.md says "external boot candidate" and after
[INSTALL.md](../INSTALL.md)'s preparations. Stop at the first line marked "stop".

| # | Step | Expect | Otherwise |
|---|---|---|---|
| 1 | Choose "show every boot message" | Text, then a login | Photograph the last lines. Stop |
| 2 | `sudo surface-x2-check` | No `FAIL` | Stop on SSD, UEFI variables, temperature, CPU sensors or throttling |
| 3 | Leave it idle for 10 minutes, repeat step 2 | Hottest sensor below 70 °C | Turn off above 90 °C. Stop |
| 4 | Restart into Windows | Windows as before. It may ask for the BitLocker key while Secure Boot is off | Stop if it still asks after Secure Boot is back on and the key was entered once. See RECOVERY.md |
| 5 | Choose the normal entry, repeat step 2 | Screen comes back after a short blank | Use safe mode |
| 6 | Unplug the stick, use the system | It keeps working | Report |
| 7 | Keyboard, touchpad, touch, pen | Each works | Report |
| 8 | Wi-Fi with `nmtui`, Bluetooth with `bluetoothctl` | Connects | Report |
| 9 | `sway`, change brightness, attach a screen | Works | Report |
| 10 | Microphone: `arecord`, camera: `cam -l` | Listed | Report |
| 11 | Load one core for 1 minute, then all for 1 minute, and watch temperatures | Frequency drops near 95 °C | Turn off above 100 °C. Stop |
| 12 | `systemctl suspend` for 10 minutes | Wakes, little battery used | Report |

Save the evidence to another USB stick, and read it before you share it:

```bash
sudo surface-x2-check --report /tmp/report.txt
```

Speakers and installation are not part of this list.
