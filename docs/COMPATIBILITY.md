# Hardware status

For the 13-inch Surface Pro 12th Edition, X2 Elite, OLED SDC423A, SKU 2076, UEFI 8.5140.155.
"Works" means seen on the owner's tablet with this project, started from USB on 2026-12-27. The other lines are from before that.

**Its owner installed Omarchy on this very tablet, with this UEFI version, and reports that everything works.** This project
uses the same kernel patches, drivers and board device tree, so that is the best evidence there is. It is a general report:
parts that nobody named, such as the pen, stay "unknown" here. It also says nothing about what this project changed.

**Most other reports come from the X2 Plus model with an LCD.** From an X2 Elite with this OLED panel there is one start of
Omarchy's image from USB to a root shell, after which USB-C stopped working. This
project runs from memory, so that would not stop it.

The driver, firmware and early-start needs of each part are in [HARDWARE.md](HARDWARE.md), [FIRMWARE.md](FIRMWARE.md) and
`packages/surface-x2-support/initcpio/surface-x2.conf`.

| Component | Status | Note |
|---|---|---|
| Start-up from USB | Works | On the owner's tablet, 2026-12-27: all three entries, also after the stick is unplugged |
| Processor, 12 cores | Reported working upstream | |
| CPU throttling at 95 °C | Build validated | Ours |
| OLED screen | Works | On the owner's tablet, 2026-12-27. Slower timings for this panel ID |
| Graphics (Adreno X2) | Reported working upstream | |
| OpenGL, Vulkan | Reported working upstream | Needs our `mesa-surface-x2`, with the same patch as Omarchy's |
| WebGPU in Chromium | Works | On the owner's tablet, 2026-12-27 |
| 120 Hz | Unknown | The panel offers it. Upstream names it for the LCD model |
| Brightness | Works | On the owner's tablet, 2026-12-27, with the keys. Through the panel on OLED. Keys use `brightnessctl` |
| Keyboard cover, touchpad | Works | On the owner's tablet, 2026-12-27 |
| Keyboard light, tablet mode, palm rejection | Unknown | Drivers included |
| Power button, lid | Works | On the owner's tablet, 2026-12-27: closing the cover sends it to sleep on battery, and the power button wakes it. On the charger it should lock and stay awake, from support package 1-14 on; not tried on the tablet |
| Touch | Works | On the owner's tablet, 2026-12-27. The pen too |
| Pen | Works | On the owner's tablet, 2026-12-27, also paired over Bluetooth, which shows its battery level. `iptsd` included, as in Omarchy |
| Wi-Fi, Bluetooth | Works | On the owner's tablet, 2026-12-27. About 500 Mbit/s down |
| USB-C data | Reported working upstream | Ports can reset once during start-up |
| USB network adapters, docks | Unknown | Common drivers included |
| USB4 | Experimental | Firmware now from Microsoft's download |
| External display | Reported working upstream | |
| Fan | Works | On the owner's tablet, 2026-12-27: about 3000 rpm after some minutes of full processor load (67 to 69 °C), about 5700 rpm with graphics load added (77 to 82 °C). The embedded controller runs it. Linux reads its speed and passes on the fan profile that belongs to the power mode, with Omarchy's driver |
| Power profiles | Reported working upstream | Omarchy's driver and `power-profiles-daemon` |
| Charge limit | Experimental | A limit of 80 % set in Windows held at first on the owner's tablet, 2026-12-27, and later the tablet charged past it: it was in adaptive mode, not at a fixed limit. Setting one from Linux: Omarchy's driver, but not below 50 % |
| Speed floor for programs | Simulated or fixture tested | From Omarchy, which measured it on another X2 laptop |
| Battery, charging status | Reported working upstream | Charging itself is done by firmware |
| Microphones | Works, quiet | On the owner's tablet, 2026-12-27. The level is Omarchy's. Once the speakers stopped when a microphone test started; the owner could not repeat it. See [KNOWN-ISSUES.md](KNOWN-ISSUES.md) |
| Speakers | Works | On the owner's tablet, 2026-12-27. Less good than in Windows. Too quiet with the limit of -18 dB of earlier images; with the limit lifted to Omarchy's level, they "seem ok". See [KNOWN-ISSUES.md](KNOWN-ISSUES.md) |
| USB and Bluetooth headphones | Unknown | |
| Cameras | Picture is poor | Front, back and infrared are found on the owner's tablet, 2026-12-27. The picture is blurry and grainy, with odd colours and light. See [KNOWN-ISSUES.md](KNOWN-ISSUES.md) |
| Video decoding | Works | On the owner's tablet, second image: Chromium reports it as hardware accelerated. From the next image on, AV1 is left to the processor, as in Omarchy, because 4K AV1 dropped frames on the video chip |
| Processor idle states | Unknown | |
| Suspend | Works | On the owner's tablet, 2026-12-27, on battery: twice, once for 15 minutes with 0.11 Wh used, about 0.8 % an hour. The chip reached its deepest states. Everything worked again afterwards. A night of about 10 hours used 1.74 Wh, 3 to 5 % of the battery. It woke and slept again once in that night; the reason is not known |
| Hibernation | Unsupported | |
| Internal SSD | Reported working upstream | Omarchy runs from it on this tablet |
| Installation, encryption | Simulated or fixture tested | Our installer, in a virtual machine. See [TESTING.md](TESTING.md) |
| TPM (Pluton) | Reported working upstream | Omarchy's driver |
| NPU | Experimental | Omarchy's access rule. No software included |
| Light and motion sensors | Unsupported | |
| Fingerprint, face sign-in | Unsupported | The infrared camera is found, but nobody has described the infrared light of this model, so its driver cannot switch it on |
| Mobile network | Unknown | Not looked into. The target unit is not known to have it |

LCD units have device trees that pass the same checks, but this project's target is the OLED unit above.
