# Upgrading

## The stick

Build a new image, then add it. Older versions stay on the stick and in the menu:

```bash
python3 tools/usb-files.py update build/out-oled/usb-files /path/to/stick
```

The new version is checked, copied under a temporary name, read back, and only then added to the menu. If the stick is
pulled out half-way it still starts the version it had. An image for the other panel is refused.

## Kernel and patches

1. Change the version in `packages/linux-surface-x2/PKGBUILD` and the files under `patches`.
2. Run `sums.sh` and read the difference in `SHA256SUMS`.
3. Run `make kernel audit`. The build stops if a patch does not apply exactly or a policy setting does not hold.
4. Read the changes to `arch/arm64/boot/dts/qcom`, `drivers/firmware/qcom`, `drivers/platform/surface` and
   `sound/soc/qcom`. New nodes or drivers there can undo a safety rule without a conflict.
5. Build an image, run `make verify-image vm-test PANEL=oled`, then test it from the stick with the old version still on it.

Never update the tablet's own firmware for this project. If you want newer UEFI, let Windows Update install it.
