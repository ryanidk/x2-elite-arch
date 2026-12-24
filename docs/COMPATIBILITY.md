# Hardware status

For the 13-inch Surface Pro 12th Edition, X2 Elite, OLED SDC423A, SKU 2076, UEFI 6.4600.155.
No line is "verified on this exact hardware", because nothing has run on it.

| Component | Status | Note |
|---|---|---|
| Start-up from USB | Simulated or fixture tested | VM for our part. Upstream started its own image on this model |
| Processor, 12 cores | Reported working upstream | |
| CPU throttling at 95 °C | Build validated | Ours |
| OLED screen | Reported working upstream | Slower timings for this panel ID |
| Graphics (Adreno X2) | Reported working upstream | Mostly on X2 Plus |
| Keyboard cover, touchpad | Reported working upstream | |
| Touch | Reported working upstream | |
| Pen | Unknown | |
| Wi-Fi, Bluetooth | Reported working upstream | |
| USB-C data | Reported working upstream | Ports can reset once during start-up |
| USB4 | Experimental | Firmware now from Microsoft's download |
| External display | Reported working upstream | |
| Battery, charging status | Reported working upstream | Charging itself is done by firmware |
| Microphones | Experimental | Audio profile changed here |
| Speakers | Disabled for safety | |
| Cameras | Experimental | |
| Video decoding | Experimental | |
| Suspend | Experimental | Includes the fix for the five-minute wake-ups |
| Hibernation | Unsupported | |
| Internal SSD | Disabled for safety | In the live system |
| TPM (Pluton) | Disabled for safety | |
| NPU | Unsupported | |
| Light and motion sensors | Unsupported | |
| Fingerprint, face sign-in | Unsupported | |

LCD units have device trees that pass the same checks, but this project's target is the OLED unit above.
