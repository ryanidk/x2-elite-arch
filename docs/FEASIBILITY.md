# Feasibility (Phase 0)

> Research from before any code was written, kept as the record of why things are the way they are.
> The current state is in [STATUS.md](../STATUS.md) and [SAFETY-AUDIT.md](SAFETY-AUDIT.md).

Research date: 2026-12-24 (UTC). Nothing here was run on a physical Surface.

Evidence labels used in every document:

- **[V]** Verified by this project: read in pinned source, or computed or run in this environment.
- **[U]** Upstream claim: someone else reports it. We have not reproduced it.
- **[I]** Engineering inference.
- **[?]** Unresolved.

## Conclusion

An Arch Linux ARM port is feasible. An external, non-destructive boot is viable in principle: an owner of
the same X2 Elite OLED model booted Omarchy's Snapdragon image from USB to a root shell [U, report 60d9e07d].
That boot then lost USB-C. The proposed first image avoids that failure by not needing USB after the
firmware has loaded it. The project later chose a single live image that copies itself to memory instead
(see [ARCHITECTURE.md](ARCHITECTURE.md)).

## Key findings

1. **The SoC is Mahua, not Glymur.** The 13-inch 12th Edition uses X2P-64-100 (10-core) or X2E-78-100
   (12-core), both Mahua [V: board DTS patch 0020 header; X2 Elite in reports 191a6471 and 60d9e07d].
2. **Mainline does not support this board.** Linux 7.4 has `mahua.dtsi`, the CRD/QCB and a ThinkPad T14s Gen 7
   tree, but no Surface Pro 12th Edition tree. linux-next has none either [V]. Arch Linux ARM's
   `linux-aarch64` 7.4-3 therefore cannot be used unmodified.
3. **SMBIOS cannot tell OLED from LCD.** An X2 Elite OLED unit (60d9e07d) and an X2 Plus LCD unit (01f88b8d)
   have identical hardware IDs 0-14 [V, compared]. Only the EDID-derived IDs differ.
4. **Upstream falls back to the OLED tree.** All non-panel IDs belong to the OLED tree [V]. An LCD unit
   whose firmware exposes no EDID gets the OLED tree.
5. **`DeviceTree=` does not override that fallback.** In systemd-stub 262.2 a matching `.dtbauto` section always
   wins over `.dtb` [V: `src/boot/stub.c` `install_embedded_devicetree`]. See DEVICE-TREE REGRESSION below.
6. **The known X2 Elite units have an OLED panel that merged upstream does not list.** Both X2 Elite reports show
   `SDC423A`. The tree lists `SDC4241`. The generic fallback still selects the OLED tree. The fix,
   omarchy-pkgs #6009, is open [V]. X2 Elite with LCD has not been ruled out [?].
7. **Most quoted bare-metal validation is for the X2 Plus LCD unit** (SKU 2076, X2P-64-100, BIOS 7.4560.155) [U].
   It does not automatically carry over to an X2 Elite, whose GPU configuration differs.
8. **Upstream writes to the security processor's storage.** Patches 3064-3066 and 0134 attach the Pluton TPM's
   secure NVM, and upstream tested persistent TPM NV writes [V source, U test]. The drivers are built in
   (`CONFIG_QCOM_SPSS_NVM=y`, `CONFIG_TCG_QCOM_SPSS=y`), so a module blacklist cannot stop them [V].
   It was compiled out at first. On 2026-12-25 the owner decided to enable everything Omarchy enables, this included.
9. **UEFI variables are writable by default.** The kernel enables QSEECOM on all Mahua machines [V: patch 2787].
   `qcom_scm.qseecom=off` removes the interface and `roefivars` makes it read-only [V: patch 2785].
10. **CPU thermal zones have no OS throttling step.** Glymur/Mahua trees define critical trips (115 C) for them.
    Only the GPU zones (11 on Mahua) have passive trips (95 C) with a cooling device [V]. CPU throttling must come from
    firmware [I]. `CONFIG_THERMAL_EMERGENCY_POWEROFF_DELAY_MS=0` also means no forced power-off if an orderly
    shutdown hangs [V].
11. **Speaker protection is largely in userspace.** The per-band limiter is a PipeWire filter chain. The kernel
    raises the digital ceiling from -3 dB to 0 dB for this board and does not poll for amplifier faults here
    [V: patches 3067, 3068]. Anything that opens the ALSA device directly bypasses the limiter [V: upstream's
    own config calls the raw sink "no limiter"].

## Device tree regression (PR #23585)

Status on 2026-12-24: **open, not merged** [V]. Head `8520e232`.

Reproduced here in a mock filesystem as user `nobody`, with the PR's test against both versions [V]:

| Code under test | Result |
|---|---|
| `quattro` at 60218e81 | exit 1: "reapplying hardware must keep the Surface LCD pin alone" |
| PR head 8520e232 | exit 0 |

On failure, `uki.conf` holds two managed blocks, with `DeviceTree=<LCD>` and `DeviceTreeAuto=<list>`. Because of
finding 5, the automatic list wins whenever it matches, and because of findings 3 and 4 it matches the OLED tree
when EDID is missing. Not yet tested: a real UKI built from that file (planned for Phase 5).

This project avoids the class of bug: no automatic list, one explicit tree per image, and a refusal to
build when the panel is unknown.

## Component classes

| Component | Class |
|---|---|
| Kernel 7.3.8 plus Mahua/Glymur patches; board DTB | A: boot |
| pinctrl-glymur, GENI UART/I2C, SAM core, registry, hub and HID modules | A/B: keyboard at boot |
| simpledrm (built in) | A: display before the GPU driver |
| msm, panel-edp, phy_qcom_edp, gpucc_glymur, gxclkctl_kaanapali, Adreno firmware | B: display and GPU |
| leds_qcom_lpg, pwm_bl | B: LCD variant only |
| qrtr, qcom_q6v5_pas (SOCCP attach), pmic_glink, altmode, ucsi_glink | B: USB-C, DisplayPort |
| ADSP/CDSP firmware (Microsoft MSI) | B: audio, sensors, NPU |
| surface_platform_profile, surface_fan, surface_temp, tsens | C: thermal |
| WSA8845 2S/4-ohm profile, PipeWire limiter | C: speaker safety |
| Limine hooks, `omarchy-*` commands, theming, snapper | D: Omarchy only, excluded |
| BORE, muQSS, -O3, N1x, Intel and AMD patches in the 770-patch kernel | D/E: not needed |
| SPSS NVM/TPM, hibernation, cameras, NPU | F: excluded at first |
| `surface-pro-12th-edition-usb4-firmware`, `qcom-firmware-extract` | F: mount the Windows partition, excluded |

Nothing board-specific is class G yet, because no upstream kernel carries this board.
