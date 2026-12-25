# Compared with Omarchy

The hardware support is Omarchy's. The system around it is plain Arch Linux ARM with GNOME. Compared at omarchy-pkgs
`d0ed8017` and omarchy `fc75a661`.

## Taken

| Part | Changes here |
|---|---|
| Kernel patches (all 782), device tree patches (17) | Not changed. Our own come after them |
| Kernel configuration | Fewer modules: left out are drivers for other computers' built-in parts, plug-in cards and external graphics cards. What plugs into USB stays. TPM, UEFI variables, SSD, Btrfs, encryption and memory compression as in Omarchy |
| Mesa support for the Adreno X2-45 | On Arch's current Mesa, plus a patch that compiles large WebGPU shaders faster |
| Speaker and microphone profiles, limiters | Not changed. The kernel adds a volume limit, see [KNOWN-ISSUES.md](KNOWN-ISSUES.md) |
| `power-profiles-daemon`, speed floor, `qcom-va-driver`, `iptsd` | Not changed |
| Wi-Fi, Bluetooth, camera, NPU and sleep rules | Not changed |
| Chromium switches for video and cameras | For all users, with WebGPU added |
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
| Drivers and settings that belong to other processors | Not in this tablet |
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
