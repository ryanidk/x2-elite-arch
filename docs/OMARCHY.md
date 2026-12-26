# Compared with Omarchy

The hardware support is Omarchy's. The system around it is plain Arch Linux ARM with GNOME. Compared at omarchy-pkgs
`d0ed8017` and omarchy `fc75a661`, and with the packages Omarchy ships.

The owner's evidence is that Omarchy 4.6.3 works on this tablet. What is the same here inherits that. What differs does
not, so this page lists all of it. 4.6.3 is in Omarchy's stable channel, the default, and in edge. Its stable channel differs from what is ported here:

| Part | 4.6.3, stable | Here | What that means |
|---|---|---|---|
| Kernel | 7.3.8-26 | 7.3.8-37 | 17 more patches. 11 concern this tablet: TPM, screen, hardware video, sound during sleep, Wi-Fi 7. The others are for other models |
| Graphics driver | Arch Linux ARM's Mesa 26.3.1, which does not know the Adreno X2-45: the CPU draws | Mesa 26.3.3 with Omarchy's patch from edge | Graphics by the GPU is covered by [Omarchy's own test](https://github.com/omacom/omarchy-pkgs/pull/5113) on this model, not by stable |
| `iptsd`, power profiles | 3.1.1, 0.30-10 | 3.1.2, 0.30-12 | Small updates |
| Firmware, sound, camera and Wi-Fi files | Same | Same | |

## Taken

| Part | Changes here |
|---|---|
| Kernel patches (all 782), device tree patches (17) | Not changed. Our own come after them |
| Kernel configuration | Omarchy's whole file, every driver. About 60 settings are fixed on top, most to the value they have anyway. The build fails if anything else is lost. What changes: no debug information, no compression of the kernel file, longer wait before a forced power-off, restart after a freeze, no made-up temperatures, start-up file systems built in |
| Mesa support for the Adreno X2-45 | On Arch's current Mesa, plus a patch that compiles large WebGPU shaders faster |
| Speaker and microphone profiles, limiters | Not changed. The kernel adds a volume limit, see [KNOWN-ISSUES.md](KNOWN-ISSUES.md) |
| `power-profiles-daemon`, speed floor, `qcom-va-driver`, `iptsd` | Not changed |
| Wi-Fi, Bluetooth, camera, NPU and sleep rules | Not changed |
| Chromium switches for video and cameras | For all users, with WebGPU added |
| Start-up image: drivers and firmware, with the audio processor started there | Not changed for an installed system. The live system starts that processor later, because it resets USB |
| Firmware from Microsoft | USB4 firmware comes from Microsoft's download, not from the Windows partition |
| Installation: free space or whole disk, Btrfs, encryption, systemd-boot, one boot image | Our own program, `surface-x2-install`. Omarchy's is tied to its desktop |
| Memory compression and its settings by memory size, large memory pages, SSD and network tuning, TPM access, Bluetooth privacy, Wi-Fi country, Wi-Fi power saving off | Not changed |
| Closing network folders before sleep, setting the clock when a network comes up, SSD encryption settings | Not changed |
| At login: waiting for the speakers' amplifiers and the cameras before the sound service looks for them | Not changed. Our own part also holds the login screen until the sound card is there |
| Ending the program that fills the memory before everything stalls (`systemd-oomd`), firewall that lets nothing in, real-time sound (`rtkit`), old drivers kept until the restart after a kernel update | Not changed. The firewall has no exceptions for Omarchy's apps |

## Left out

| Part | Why |
|---|---|
| Hyprland, themes, apps, menus, keyboard shortcuts | Not wanted |
| Tools that read firmware from the Windows partition | Not needed, all firmware is downloaded |
| Signing for Secure Boot, snapshots of the system | Optional in Omarchy, not ported |
| `fastrpc` for the NPU | Omarchy does not install it for this tablet either |
| Hibernation, camera relay, sensors | Made for other models |
| Drivers for external graphics cards over USB4 | They also need another graphics library. Omarchy has them, but nobody has reported one working on this tablet |
| Loading other process schedulers while running (`sched_ext`) | Optional in Omarchy, for a program (`scx-scheds`) that it does not install. Needs large debugging data in the kernel |
| Settings and start-up scripts for other processors | Not in this tablet |
| Firmware for graphics cards, for built-in parts of other computers and for Marvell adapters | Not in the image. `pacman -S linux-firmware-marvell` and the like add it |
| Kernel headers for building extra drivers | Not packaged |
| Wireless Xbox controllers' extra driver (`xpadneo`) | Omarchy does not have it on ARM either. The kernel's own driver is there |
| What the power button and the lid do, short shutdown time, log size, own time and connection check servers | GNOME handles the first, and the rest is Arch's default |

## Different on purpose

Everything else is on as in Omarchy. These protect the hardware and take nothing away that you would miss:

| Difference | Why |
|---|---|
| Speakers stop at -18 dB in the kernel | Protects them from programs that go around the limiters. One option lifts it, see [KNOWN-ISSUES.md](KNOWN-ISSUES.md) |
| No charge limit below 50 % | The tablet keeps it, and could seem not to charge in Windows |
| CPU slows down at 95 °C, the power chips' limits stay as set | Omarchy only shuts down at the limit |
| Unknown speed grade of the graphics chip runs slowly | Avoids clocks it may not stand |
| USB controller without a port is off, a crashed USB-C processor is left alone | Fixes for wake-ups and for losing USB-C |
| Live system does not set up the TPM | So trying it leaves nothing behind |
