# Validation on the tablet

**Step 1 was tried on 2026-12-27 and failed:** the screen went black, but the system ran: Caps Lock worked, and logging in and
`sudo poweroff`, typed blind, turned the tablet off. Safe mode goes black too. If that is what you see, go on with step 5, and then do steps 2 and 3
there. **Steps 5, 2, 3, 4, 6, 7, 8, 11, 12 and 13 passed** in the normal entry (of step 9, GNOME and the brightness keys), without a `FAIL`: 40 °C at the start and 40 °C eleven minutes later. Windows starts as
before. The load test went from 37 to 40 °C on one core and levelled off near 65 °C on all. With graphics load
added it stayed at 77 to 82 °C, with the fan at about 5700 rpm. Slowing down at 95 °C was not reached. The rest has not been done. Do it only when STATUS.md says "external boot candidate" and after
[INSTALL.md](../INSTALL.md)'s preparations. Stop at the first line marked "stop".

| # | Step | Expect | Otherwise |
|---|---|---|---|
| 1 | Choose "show every boot message" | Text, then a login | Photograph the last lines. Stop |
| 2 | `sudo surface-x2-check` | No `FAIL` | Mute the sound if speakers `FAIL`. Stop on SSD, UEFI variables, temperature, CPU sensors or throttling |
| 3 | Leave it idle for 10 minutes, repeat step 2 | Hottest sensor below 70 °C | 70 to 90 °C: check again after 5 minutes, and stop if it still rises. Above 90 °C: turn off. Stop |
| 4 | Restart into Windows | Windows as before. It may ask for the BitLocker key while Secure Boot is off | Stop if it still asks after Secure Boot is back on and the key was entered once. See RECOVERY.md |
| 5 | Choose the normal entry, repeat step 2 | Screen comes back after a short blank | Use safe mode |
| 6 | Unplug the stick, use the system | It keeps working | Report |
| 7 | Keyboard, touchpad, touch, pen | Each works | Report |
| 8 | Wi-Fi with `nmtui`, Bluetooth with `bluetoothctl` | Connects | Report |
| 9 | GNOME, the on-screen keyboard, the brightness keys (or `brightnessctl set 50%`), attach a screen | Works | Report |
| 10 | Microphone: `arecord`, camera: `cam -l` | Listed | Report |
| 11 | Load test, see below | Temperatures level off, at the latest near 95 °C | Turn off above 100 °C. Stop |
| 12 | Speakers: volume at 20 %, play a voice, then music. Raise it slowly | Clean sound | Crackling, buzzing or a smell: mute at once, turn off. Stop |
| 13 | In Chromium open <https://webgpureport.org> | Shows a Qualcomm Adreno adapter | Use the other switches in `/etc/chromium-flags.conf`, report which worked |
| 14 | Move GNOME's power slider, run `powerprofilesctl` | Follows the slider | Report |
| 15 | `systemctl suspend` for 10 minutes | Wakes, little battery used | Report |

Also at step 2, note what the power chips' firmware allows. Three rising numbers per chip are expected, in thousandths of
a degree. Report them:

```bash
sudo dmesg | grep "limits set by firmware"
```

## Load test

Do not leave the tablet while this runs. Start `tmux`, press Ctrl+B then `"` for a second pane, and show the four highest
temperatures there, in thousandths of a degree:

```bash
watch -n1 "cat /sys/class/thermal/thermal_zone*/temp | sort -n | tail -4"
```

In the first pane (Ctrl+B, then an arrow key), load one core for 10 seconds, then for a minute, then all of them:

```bash
openssl speed -seconds 10 -bytes 16384 -evp sha256
```

```bash
openssl speed -seconds 60 -bytes 16384 -evp sha256
```

```bash
openssl speed -seconds 60 -bytes 16384 -multi 12 -evp sha256
```

`surface-x2-check` calls 90 °C a failure. That is right for an idle tablet. During this test it is expected, because the
processor starts to slow down only at 95 °C. Ctrl+C ends the test at once.

## Keeping the evidence

```bash
sudo surface-x2-check --report /tmp/report.txt
```

Read the report before you share it. To keep it, plug in another stick, find its name with `lsblk`, and replace `sdX1`:

```bash
sudo mount /dev/sdX1 /mnt && sudo cp /tmp/report.txt /mnt/; sudo umount /mnt
```

## Installation

Only after steps 1 to 10 went well, and as a decision of its own: it changes the SSD for good. Follow
[INSTALL.md](../INSTALL.md#install), then:

| # | Step | Expect | Otherwise |
|---|---|---|---|
| 16 | Start without the stick | Passphrase, then GNOME's login | Start the stick, see [RECOVERY.md](../RECOVERY.md) |
| 17 | `sudo surface-x2-check` | No `FAIL` | As in step 2 |
| 18 | "Restart into Windows" | Windows as before, clock right | Enter the BitLocker key once. Stop if it asks every time |
| 19 | Restart twice, suspend once | Starts each time, files still there | Report |
