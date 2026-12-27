# Upgrading

## The stick

Build a new image, then add it. Older versions stay on the stick and in the menu:

```bash
python3 tools/usb-files.py update build/out-oled/usb-files /path/to/stick
```

The new files come first, the stick second. The new version is checked, copied under a temporary name, read back, and
only then added to the menu. If the stick is pulled out half-way it still starts the version it had. An image for the
other panel, or one older than the stick's, is refused.

The loader `BOOTAA64.EFI` is shared by all versions and is not replaced. The tool says so if the build has another one.

## The installed system

`sudo pacman -Syu` updates Arch's packages. The kernel, graphics driver, firmware and other packages built here are in no
download server: build them again with [BUILD.md](../BUILD.md), copy them to the tablet, and install them:

```bash
sudo pacman -U *.pkg.tar.zst
```

The boot image is built again by itself, and the last one that worked stays in the start menu. pacman refuses an LLVM update that
would break the graphics driver, until you install one built for it.

## Building again

Nothing here deletes your files, so a second build stops when it finds the first one. Move the old results away:

```bash
sudo mv build/out-oled build/out-oled-old
```

When the version of a package of ours changed, move its old file out of `build/packages` as well: the image takes exactly one of each.
`tools/build-all.sh` skips what has a file in `build/done`. Remove those of the changed steps and of all steps after them.

A version is named after the day. For a second one on the same day add a number:

```bash
BUILD_NUMBER=2 make image PANEL=oled
```

## Kernel and patches

1. In `packages/linux-surface-x2/PKGBUILD`, change `pkgver` and the tarball's checksum in `sha256sums`. Raise `pkgrel` if
   only patches changed.
2. Change the files under `patches`, then renew the checksums and read the difference:

```bash
packages/linux-surface-x2/sums.sh && git diff packages/linux-surface-x2/SHA256SUMS
```

3. Move the old kernel package out of `build/packages`; the next steps expect one of each.
4. Run `make kernel audit`. The build stops if a patch does not apply exactly or a policy setting does not hold.
5. Read the changes to `arch/arm64/boot/dts/qcom`, `drivers/firmware/qcom`, `drivers/platform/surface`, `drivers/thermal`,
   `drivers/remoteproc` and `sound/soc/qcom`. New nodes or drivers there can undo a safety rule without a conflict.
6. Build an image, run `make verify-image vm-test PANEL=oled`, then test it from the stick with the old version still on it.

## Omarchy's packages

`packages/omarchy-power-profiles-daemon`, `packages/qcom-va-driver`, `packages/iptsd` and `packages/surface-x2-support/upstream` are unchanged
copies. To take newer ones, copy them again and write the new commit into `upstream/README.md` and `docs/SOURCES.md`.

`packages/mesa-surface-x2` is needed until Arch Linux ARM ships a Mesa that lists "Adreno (TM) X2-45". Rebuild it when Arch
moves to a new major version of LLVM.

Never update the tablet's own firmware for this project's sake. If you want newer UEFI, let Windows Update install it.
