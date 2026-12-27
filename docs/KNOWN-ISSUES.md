# Known issues

## Not available

| Feature | Why |
|---|---|
| Fingerprint and face sign-in | No drivers |
| Making Windows smaller | Do it in Windows' Disk Management. The installer uses the space that becomes free |
| Secure Boot | The files are not signed. You can do it with your own key, see [SECURE-BOOT.md](SECURE-BOOT.md) |
| Light, rotation and other sensors | They need a DSP registry that the DSP writes to. Only done upstream for another model |
| Sound over DisplayPort | Upstream wires it on other boards only. It would need a new audio topology tested on this board |
| NPU | The device is there for the logged-in user, but the image has no software for it, and neither does Omarchy. Its `fastrpc` recipe is a start |
| Hibernation | Not supported on this chip |

## Open faults

- The screen goes black in "show every boot message" and in safe mode of sticks made before 2026-12-28, which leave out the drivers
  for graphics, USB4 and the audio processor. With only graphics put back the tablet froze: that driver waits for the others. Both
  entries now have the same drivers as the normal one, except the SSD's. Safe mode edited that way by hand gave a text login on the
  tablet; "show every boot message" has not been tried again.
- No cameras in the live system of support package 1-9: their power driver came only after the copy from the stick, when Linux had
  given up waiting for it. Package 1-10 loads it earlier, and the video decoder's too. Not tried as a whole yet, but starting the camera
  drivers again by hand on the tablet made all three cameras appear, which confirms the cause.
- The camera picture is blurry and grainy, with odd colours and light. The colours of these cameras have not been measured, for us or
  in Omarchy, and the device tree describes no focus motor. The settings for the front camera are Omarchy's.

## Expected

- The disk passphrase is asked on a plain text screen before the graphics driver starts. The on-screen keyboard does not
  exist there: use the keyboard cover or a USB keyboard.
- Beside Windows, the clock keeps local time. After a daylight saving change it can be an hour off until the network corrects it.
- BitLocker can ask for the recovery key after the boot order changed. "Restart into Windows" lets the firmware start
  Windows itself, which avoids most of that.
- GNOME shows Windows' partitions. Opening a BitLocker one needs the recovery key.
- The kernel log warns `Unknown panel SDC` for the SDC423A OLED panel. It then uses slower, safe panel timings. The long
  warning from `panel-edp.c` with a call trace is the same message.
- Scrolling with the touchpad is faster than in Omarchy, which slows it to 0.4. GNOME 51.2 lists a setting for this (`scroll-speed`),
  but its window manager does not read it.
- The battery entry "hid-over-i2c 04F3:4504 Stylus" comes from the touchscreen and stays at 0 %. For the real level, pair the pen: hold
  its top button until the light flashes white, then Settings, Bluetooth. Windows may then need pairing again.
- USB4 routers appear only while something for USB4 or Thunderbolt is connected.
- The Wi-Fi power saving modes are off, because downloads stall with them. This costs some battery.
- The firewall lets nothing in, as in Omarchy. To share files or the screen, or to log in with SSH, allow it first, for
  example `sudo ufw allow ssh`.
- A start copies the whole system from the stick, which can take a minute.
- `pacman` works after the signing keys are made, about a minute after the start. The package list must be fetched first
  with `pacman -Sy`. Everything installed is gone after a restart.
- `ddcutil` sets the brightness of external screens. `i2cset` can write to power chips with the same interface: do not use it.
- The menu checks the boot image before it starts it. How long that takes on the tablet is not known.
- **The speakers are quieter than in Omarchy or Windows.** The sound goes through Omarchy's limiters, which copy Windows'
  tuning. On top of that the kernel stops at -18 dB, for programs that go around the limiters. If the sound is clean, you
  can lift that to Omarchy's level by adding `snd_soc_x1e80100.surface_full_volume=1` to the kernel command line: press
  `e` on the menu entry, add it to the end of the line that starts with `linux`, and press Ctrl+X. After that, nothing protects the speakers from programs that
  go around the limiters, or from the "Pro Audio" profile, just as in Omarchy.
- A charge limit is kept by the tablet and shared with Windows. In adaptive mode the tablet also stops at 80 %, but charges to full when
  it sees fit; this happened on the owner's tablet. A fixed limit is "Limit to 80%" in the Surface app, or
  `echo 80 | sudo tee /sys/class/power_supply/BAT1/charge_control_end_threshold`, not tried yet. At the limit the battery can read "Discharging" with the charger connected. Limits below 50 % are refused.
- GNOME's power slider changes the tablet's own power mode, as the one in Windows does. As in Omarchy it is set to
  "Performance" when the charger is plugged in and to "Balanced" when it is pulled out. `systemctl --user mask --now surface-x2-power-source`
  leaves it to you.
- WebGPU is on in Chromium through `/etc/chromium-flags.conf`. Nobody has tried these exact switches on this tablet. The
  file also has the ones that Omarchy measured as working on another laptop with this graphics chip, in case a page finds no graphics adapter.
- Google Chrome does not read that file. Copy its switches to `~/.config/chrome-flags.conf`.
- Do not replace `mesa-surface-x2` with Arch's `mesa`: that one does not know this graphics chip yet, and the CPU would draw
  everything.
- A snapshot is made before every update. It holds the system, not `/home` and not the logs. It takes no room at first and grows as the system changes.
- A snapshot started from the menu runs in memory. What you change in the system there is gone after the restart; files in `/home` are really changed.
- After `surface-x2-snapshot restore`, the system it replaced stays on the disk as `@before-restore` until the next restore.
- Programs that do not end within five seconds are stopped at shutdown, as in Omarchy.
