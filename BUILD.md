# Building

Build on Linux, x86_64 or aarch64, in a container or virtual machine. No step needs a real disk or UEFI variables.
The kernel has all of Omarchy's drivers. On four x86_64 cores the kernel and the graphics
driver took about five hours side by side, and the image with all checks about three. Have 60 GB of disk free.

## All in one go

For an Ubuntu 24.04 virtual machine with at least 60 GB of free disk and 10 GB of memory, or 8 GB and a
swap file of 2 GB. With 18 GB or more it runs two test machines at once. An ARM one
suits best, because only the virtual tablet of the checks is emulated there. **No whole build has been finished on an
ARM computer yet.** Install the [tools](#tools) first, without `proot`, which the script builds itself. Then:

```bash
sudo tools/build-all.sh
```

It runs every step and check below and writes only under `build`. It uses root only for the steps that need it, and hides the
virtual machine's UEFI variables from them. It prints one line for each step and ends with "Everything passed" or with
what failed; the logs are in `build/logs`. Run it again to go on after an interruption.

## Tools

Names in Ubuntu 24.04. Older versions, such as 20.04 and 22.04, lack some of them or have ones too old:

```bash
sudo apt install -y bc bison gawk flex build-essential gcc-aarch64-linux-gnu libssl-dev libelf-dev dwarves bsdextrautils cpio rsync python3 python3-pefile device-tree-compiler libtalloc-dev pkg-config makepkg pacman-package-manager libarchive-tools zstd xz-utils 7zip msitools alsa-utils m4 git gnupg curl erofs-utils mtools gdisk grub-common qemu-user-static qemu-system-arm qemu-efi-aarch64 shellcheck
```

`proot` must be version 5.5.0. Debian and Ubuntu ship 5.1, which misses a system call and makes programs look
up files on the wrong computer; 5.4.0 crashed here at random. Build tag `v5.5.0` of
<https://github.com/proot-me/proot> with [`tools/proot-arm64.patch`](tools/proot-arm64.patch), which an ARM computer needs,
and pass its path, for example `make image PANEL=oled PROOT=/path/to/proot`.

`makepkg` refuses to run as root, and the steps after `make audit` need root. So run everything up to `make audit` as a normal user,
and `make arm-packages`, `make image`, `verify-image`, `vm-test` and `sbom` as root in the same container.

The tablet is not enough: you need another computer. Windows with a Linux virtual machine should do, but
nobody has tried it.

## Steps

```bash
make doctor
```

```bash
make fetch-key
```

```bash
make packages
```

```bash
make audit
```

`make audit` checks the sources, runs the unit tests and inspects the kernel package.

The next steps need root for file ownership, so run them in a container. They refuse to run where UEFI variables are visible.
This one builds the graphics driver, the power slider's service and the video driver inside an emulated Arch Linux ARM
system. On an x86_64 computer that takes an hour or more.

```bash
make arm-packages
```

```bash
make image PANEL=oled
```

```bash
make verify-image PANEL=oled
```

```bash
make vm-test PANEL=oled
```

```bash
make sbom PANEL=oled
```

To build a second time, see [docs/UPGRADING.md](docs/UPGRADING.md#building-again).

`PANEL` is `oled` or `lcd`. There is no default, because the wrong one can leave the screen dark.
[docs/HARDWARE.md](docs/HARDWARE.md) shows how to read it in Windows.

The result is `build/out-oled/usb-files` (copy to a stick) and an `.img` with the same content.
**Both contain Microsoft's and Qualcomm's firmware. Do not publish them.**

## What is pinned

| Input | Pinned by |
|---|---|
| Linux 7.3.8 | SHA-256 and Greg Kroah-Hartman's signature |
| 799 Omarchy patches and the configuration | `packages/linux-surface-x2/SHA256SUMS` |
| Sources of Mesa 26.3.3, `iptsd`, the video driver and the power slider's service | SHA-256; Mesa also by signature |
| Microsoft's MSI, Qualcomm's driver, each file taken from them | SHA-256 |
| Wi-Fi board data, audio topology | SHA-256 of source and result |
| Arch Linux ARM base system | Signature |
| Arch Linux ARM packages | Signatures. **Versions are whatever the mirror has that day** |

Arch Linux ARM keeps no archive, so an image cannot be rebuilt bit for bit later. Each image lists its exact package
versions in `packages.txt`.
