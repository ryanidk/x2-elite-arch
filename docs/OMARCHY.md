# Compared with Omarchy

The hardware support is Omarchy's. The system around it is plain Arch Linux ARM with GNOME. Compared at omarchy-pkgs
`a66ab2e8` and omarchy `7a141768`.

## Taken

| Part | Changes here |
|---|---|
| Kernel patches (all 772), device tree patches (16) | Not changed. One is left out: 0134, access to the TPM's storage. Our own come after them |
| Kernel configuration | Fewer modules, `config.policy` for safety |
| Mesa support for the Adreno X2-45 | On Arch's current Mesa, plus a patch that compiles large WebGPU shaders faster |
| Speaker and microphone profiles, limiters | Not changed. The kernel adds a volume limit, see [KNOWN-ISSUES.md](KNOWN-ISSUES.md) |
| `power-profiles-daemon`, speed floor, `qcom-va-driver`, `iptsd` | Not changed |
| Wi-Fi, Bluetooth, camera, NPU and sleep rules | Not changed |
| Chromium switches for video and cameras | For all users, with WebGPU added |
| Firmware from Microsoft | USB4 firmware comes from Microsoft's download, not from the Windows partition |

## Left out

| Part | Why |
|---|---|
| Hyprland, themes, apps, menus, keyboard shortcuts, installer | Not wanted |
| Tools that read firmware from the Windows partition | The live system never opens the internal SSD |
| Access to the TPM's storage, UEFI variables and the keyboard cover's firmware | Could harm Windows or the hardware |
| `fastrpc` for the NPU | Omarchy does not install it for this tablet either |
| Memory compression, Bluetooth privacy, Wi-Fi country, SSD tuning | General settings, not for this hardware |
| Hibernation, camera relay, sensors | Made for other models |
