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

- Sticks with support package 1-9 have a black screen in "show every boot message" and safe mode, and no
  cameras. Fixed in 1-10, and seen working on the first tablet: use a new image.
- The camera picture is blurry and grainy, with odd colours and light. The colours of these cameras have not been measured, for us or
  in Omarchy, and the device tree describes no focus motor. The settings for the front camera are Omarchy's.
- The speakers stopped once when a microphone test started, on the owner's tablet with the second image, and the owner could not repeat it. The
  cause is not known. If it returns, save `sudo dmesg | grep -iE 'apm|q6|soundwire|wsa|lpass|asoc' | tail -n 40` first, then try
  `systemctl --user restart wireplumber pipewire pipewire-pulse`.
- The microphones are quiet even with the slider at its end. The profile, the same as Omarchy's, sets a fixed gain of +16 dB, and the
  slider can only lower it. `wpctl set-volume @DEFAULT_AUDIO_SOURCE@ 150%` should add about 10 dB; not tried on the tablet yet.

## Expected

- The login screen makes no sound, so its screen reader cannot be heard. In Omarchy, too, the login screen cannot open the sound hardware.
- The disk passphrase is asked on a plain text screen before the graphics driver starts. The on-screen keyboard does not
  exist there: use the keyboard cover or a USB keyboard.
- Beside Windows, the clock keeps local time. After a daylight saving change it can be an hour off until the network corrects it.
- BitLocker can ask for the recovery key after the boot order changed. "Restart into Windows" lets the firmware start
  Windows itself, which avoids most of that.
- GNOME shows Windows' partitions. Opening a BitLocker one needs the recovery key.
- The kernel log warns `Unknown panel SDC` for the SDC423A OLED panel. It then uses slower, safe panel timings. The long
  warning from `panel-edp.c` with a call trace is the same message.
- Images with support package 1-12 or older scroll faster with the touchpad than Omarchy does. From 1-13 on it has Omarchy's speed, 0.4, through a
  plug-in for the touchpad library, because GNOME 51.2 ignores its own setting (`scroll-speed`). For another speed copy
  `/usr/lib/libinput/plugins/50-surface-x2-scroll-speed.lua` to `/etc/libinput/plugins`, edit the number in it, and log in again.
- Chromium scrolled about five times as far as other programs, because it treats a touchpad like a mouse wheel. From support package 1-14 on a
  switch in `/etc/chromium-flags.conf` corrects that. Google Chrome and programs built with Electron do not read that file.
- In the live system Chromium asks for a keyring password, as its user has none. Leave it empty and continue, or cancel.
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
- **The speakers can be as loud as in Omarchy**, behind Omarchy's limiters, which copy Windows' tuning. Programs that go around the
  limiters, and the "Pro Audio" profile, have no protection then, just as in Omarchy: do not choose that profile. Images with support
  package 1-11 or older stop at -18 dB. There, add `snd_soc_x1e80100.surface_full_volume=1` to the kernel command line: press `e` on the
  menu entry, go to the line that starts with `linux`, press Ctrl+E, type a space and the text, and press Ctrl+X. For the lower limit in
  a newer image, use the same text with `0`, or see `/usr/lib/modprobe.d/surface-x2-speakers.conf`.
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
