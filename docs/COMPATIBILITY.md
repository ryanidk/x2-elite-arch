# Hardware status

For the 13-inch Surface Pro 12th Edition, X2 Elite, OLED SDC423A, SKU 2076, UEFI 8.5140.155.
No line is "verified on this exact hardware", because this project has not run on it.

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
| Start-up from USB | Simulated or fixture tested | VM for our part. Upstream started its own image on this model |
| Processor, 12 cores | Reported working upstream | |
| CPU throttling at 95 °C | Build validated | Ours |
| OLED screen | Reported working upstream | Slower timings for this panel ID |
| Graphics (Adreno X2) | Reported working upstream | |
| Vulkan | Unknown | Driver (turnip) included |
| 120 Hz | Unknown | The panel offers it. Upstream names it for the LCD model |
| Brightness | Unknown | Through the panel on OLED. Keys use `brightnessctl` |
| Keyboard cover, touchpad | Reported working upstream | |
| Keyboard light, tablet mode, palm rejection | Unknown | Drivers included |
| Power button, lid | Unknown | |
| Touch | Reported working upstream | |
| Pen | Unknown | |
| Wi-Fi, Bluetooth | Reported working upstream | |
| USB-C data | Reported working upstream | Ports can reset once during start-up |
| USB network adapters, docks | Unknown | Common drivers included |
| USB4 | Experimental | Firmware now from Microsoft's download |
| External display | Reported working upstream | |
| Fan | Unknown | Run by the embedded controller. Linux only reads its speed |
| Power profiles | Build validated | Omarchy's driver, but nothing is sent until you choose one with `surface-x2-power` |
| Speed floor for programs | Simulated or fixture tested | From Omarchy, which measured it on another X2 laptop |
| Battery, charging status | Reported working upstream | Charging itself is done by firmware |
| Microphones | Experimental | Audio profile changed here |
| Speakers | Disabled for safety | |
| USB and Bluetooth headphones | Unknown | |
| Cameras | Experimental | |
| Video decoding | Experimental | |
| Processor idle states | Unknown | |
| Suspend | Experimental | Includes the fix for the five-minute wake-ups |
| Hibernation | Unsupported | |
| Internal SSD | Disabled for safety | In the live system |
| TPM (Pluton) | Disabled for safety | |
| NPU | Experimental | Omarchy's access rule. No software included |
| Light and motion sensors | Unsupported | |
| Fingerprint, face sign-in | Unsupported | |
| Mobile network | Unknown | Not looked into. The target unit is not known to have it |

LCD units have device trees that pass the same checks, but this project's target is the OLED unit above.
