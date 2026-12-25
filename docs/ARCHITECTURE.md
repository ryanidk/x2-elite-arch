# Architecture

```
linux-surface-x2 ----+                 surface-x2-firmware (built by you, never published)
 kernel, modules,    |                        |
 four device trees   +--> image/build-image.sh +--> usb-files/ --> FAT32 USB stick
surface-x2-support --+          |
 detection, boot images,        +-- Arch Linux ARM packages (signed)
 health check, udev, audio
```

```
What needs what at run time

live image
 +- linux-surface-x2 ............ needs coreutils, kmod
 +- surface-x2-support .......... needs mkinitcpio, systemd-ukify, python, alsa-ucm-conf, bluez-utils, iproute2
 |   +- surface-x2-firmware ..... optional: sound, video, USB4, compute
 |   +- linux-firmware-atheros .. optional: Wi-Fi, Bluetooth
 |   +- linux-firmware-qcom ..... optional: graphics
 |   +- mesa-surface-x2 ......... optional: graphics driver
 |   +- qcom-va-driver .......... optional: hardware video
 |   +- omarchy-power-profiles-daemon, lsp-plugins-lv2, pipewire, wireplumber
 +- GNOME, Chromium, ... ......... only in the live image, no package here needs them
```

## Decisions

| Decision | Why |
|---|---|
| Omarchy's whole kernel series, unchanged | It is the only combination people ran on this board. A subset would be a kernel nobody has tried |
| Our changes are separate patches and a policy file | They can be reviewed on their own, and the build fails if a setting does not hold |
| Device trees ship in the kernel package | A tree from another build can no longer be combined with a kernel |
| One panel per image, always named | OLED and LCD units share every other ID. Upstream falls back to OLED when it cannot tell |
| The live system runs from memory | The USB-C controller can reset when Linux takes it over, which would take the root disk away |
| The boot image names the only root image it accepts, by hash | Kernel, modules and root cannot be mixed, and a bad copy is noticed |
| Copy files to a FAT32 stick instead of writing an image | It cannot overwrite the wrong disk |
| GRUB | Omarchy starts this model with it, it writes no UEFI variables, and it can check the model before Linux starts |
| Three packages are built inside an emulated Arch Linux ARM system | Omarchy's recipes work unchanged, with the compiler and libraries the image has |
| Omarchy's behaviour unless there is a reason | It works on this tablet. The differences are listed in [OMARCHY.md](OMARCHY.md) |
| The live-only files (its user, automatic login) lie in a folder that the start-up image lays over the system | The installer copies a clean system: the same image, without that folder |
| The installer makes its own boot partition | Windows' one is small, and stays untouched |
| No dependency on Omarchy's runtime | Files taken from it are in `packages/surface-x2-support/upstream`, unchanged |

## Start-up

1. UEFI starts GRUB. GRUB reads only the partition it came from.
2. GRUB compares the SMBIOS vendor and SKU. On another computer the menu has nothing to start.
3. The boot image starts the kernel with the tree inside it.
4. The initramfs looks for the root image on USB disks only, mounts the partition read-only, copies the image into
   memory, checks its SHA-256 and unmounts it. A failed copy is retried three times, then it offers a shell.
5. The system starts from memory. Then a service starts the audio and compute processors.
6. `surface-x2-check` compares the panel's EDID with the tree that was started.

## Layers

Each important rule holds in more than one place. See [SAFETY-AUDIT.md](SAFETY-AUDIT.md).
