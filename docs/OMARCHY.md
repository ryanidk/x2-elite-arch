# Compared with Omarchy

The hardware support is Omarchy's. The system around it is plain Arch Linux ARM with GNOME. Compared at omarchy-pkgs
`a66ab2e8` and omarchy `7a141768`.

## Taken

| Part | Changes here |
|---|---|
| Kernel patches (all 772), device tree patches (17) | Not changed. Our own come after them |
| Kernel configuration | Fewer modules: drivers for hardware the tablet does not have. TPM, UEFI variables, SSD, Btrfs, encryption and memory compression as in Omarchy |
| Mesa support for the Adreno X2-45 | On Arch's current Mesa, plus a patch that compiles large WebGPU shaders faster |
| Speaker and microphone profiles, limiters | Not changed. The kernel adds a volume limit, see [KNOWN-ISSUES.md](KNOWN-ISSUES.md) |
| `power-profiles-daemon`, speed floor, `qcom-va-driver`, `iptsd` | Not changed |
| Wi-Fi, Bluetooth, camera, NPU and sleep rules | Not changed |
| Chromium switches for video and cameras | For all users, with WebGPU added |
| Firmware from Microsoft | USB4 firmware comes from Microsoft's download, not from the Windows partition |
| Installation: free space or whole disk, Btrfs, encryption, systemd-boot, one boot image | Our own program, `surface-x2-install`. Omarchy's is tied to its desktop |
| Memory compression, SSD and network tuning, TPM access, Bluetooth privacy, Wi-Fi country | Not changed |

## Left out

| Part | Why |
|---|---|
| Hyprland, themes, apps, menus, keyboard shortcuts | Not wanted |
| Tools that read firmware from the Windows partition | Not needed, all firmware is downloaded |
| Signing for Secure Boot, snapshots of the system | Optional in Omarchy, not ported |
| `fastrpc` for the NPU | Omarchy does not install it for this tablet either |
| Hibernation, camera relay, sensors | Made for other models |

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
