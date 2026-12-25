# Device trees

Built with the kernel, from Omarchy's board tree plus our changes. They are installed next to the kernel's modules.

| Tree | Panel | Use |
|---|---|---|
| `surface-pro-12-oled-live` | OLED | Live stick |
| `surface-pro-12-lcd-live` | LCD | Live stick |
| `surface-pro-12-oled`, `-lcd` | as named | Installed system |

## Our changes

| File | Change |
|---|---|
| `surface-pro-12-thermal.dtsi` | CPU sensors slow the CPU at 95 °C |
| `surface-pro-12-live.dtsi` | Both USB-C ports fixed to host mode |
| patch 9010 | Switches off a USB controller that has no port |

No register address, GPIO, interrupt, voltage, clock or memory region was added or changed. The changes only switch
existing nodes off or on, restrict them, and connect existing sensors to existing CPU cooling devices.

In the live trees the USB-C ports cannot change role. After a USB4 dock is unplugged, that port may stay at USB 2 speed
until the next start.

## Not used

Automatic selection. systemd-stub and Omarchy choose a tree by hardware IDs, and an LCD unit without EDID gets the
OLED tree. Here the panel is named when the image is built, and `surface-x2-check` compares it with the EDID.

`tests/inspect-build.py kernel` checks all of this in the compiled trees.
