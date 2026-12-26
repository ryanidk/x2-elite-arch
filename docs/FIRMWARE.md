# Firmware

**Loaded, never flashed.** Linux copies these files into the processors' memory at each start. They are gone at power-off.

| File | For | From |
|---|---|---|
| `qcadsp8480.mbn`, `adsp_dtbs.elf` | Audio processor | Microsoft's driver package |
| `qccdsp8480.mbn`, `cdsp_dtbs.elf` | Compute processor | Microsoft's driver package |
| `qcvss8480.mbn` | Video decoder | Qualcomm's graphics driver |
| `usb4-router-*.bin` | USB4 | Cut out of `QcUsb4Filter8480.sys` in Microsoft's package |
| `gen80100_*` | Graphics | `linux-firmware-qcom` |
| WCN7850 files | Wi-Fi, Bluetooth | `linux-firmware-atheros` |
| Realtek, MediaTek, Ralink, Broadcom files | USB network adapters | `linux-firmware-realtek`, `-mediatek`, `-other`, `-broadcom` |
| `board.bin` | Wi-Fi calibration by name | Qualcomm's record in linux-firmware |

`packages/surface-x2-firmware/firmware.list` has the SHA-256 of every vendor file. One that differs stops the build.

The same downloads hold updaters for UEFI, SSDs, USB-C retimers, the keyboard cover, the pen and docks.
The build reads only the listed files. A test rejects a list that names one of the updaters.

Upstream takes the USB4 files from the Windows partition. This project never opens it.

Microsoft and Qualcomm do not allow redistribution. Build the package yourself and do not publish it or an image
that contains it.
