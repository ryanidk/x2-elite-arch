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

## How Omarchy was taken out

The aim is Omarchy without its desktop, its brand and its preinstalled programs, and nothing else missing.

The first versions were not made that way. They picked hardware support out of Omarchy and put it on an empty Arch Linux ARM.
So general parts that belong to no desktop fell away, and this page called some of them "optional" or "Arch's default" although
Omarchy has them on: snapshots, printing, shutdown and memory settings, fonts, signed drivers and more. The kernel's
configuration had the same fault before. Both now start from all of Omarchy, and only what has a reason is taken away.

[`manifests/omarchy.tsv`](../manifests/omarchy.tsv) lists all 1,272 files of Omarchy that set up a system (settings, scripts, commands) and all packages, each
with what became of it:

| | Files | Packages |
|---|---|---|
| Used unchanged | 78 | 69 |
| The same in another place | 45 | 11 |
| Another way to the same end | 62 | 6 |
| Omarchy's desktop, brand, commands | 830 | 54 |
| Preinstalled programs | 6 | 79 |
| Other computers and parts | 238 | 1 |
| Has no effect on this tablet in Omarchy either | 13 | 0 |

`tools/compare-omarchy.py` checks that no file or package is missing from the list, also for a newer Omarchy. A unit test checks that every "same" file is
the same. That a file is only for the desktop or for another computer is a judgement, made by reading the scripts and
settings; the commands of Omarchy's menus were sorted by name and use. Not in the list are the folders with nothing but
its desktop: `shell`, `themes`, `applications`, `icons` and the like.

## Taken

| Part | Changes here |
|---|---|
| Kernel patches (all 782), device tree patches (17) | Not changed. Our own come after them |
| Kernel configuration | Omarchy's whole file, every driver. 57 settings are fixed on top, most to the value they have anyway. The build fails if anything else is lost. What changes: longer wait before a forced power-off, restart after a freeze, no made-up temperatures, start-up file systems built in, drivers signed with a key made for each build and thrown away with it instead of Omarchy's |
| Kernel headers, wireless Xbox controllers' driver (`xpadneo`) | Not changed. Only a build on an ARM computer makes the headers package. It is not in the image |
| Mesa support for the Adreno X2-45 | On Arch's current Mesa with all of Omarchy's build options, plus a patch that compiles large WebGPU shaders faster |
| Speaker and microphone profiles, limiters | Not changed. The kernel adds a volume limit, see [KNOWN-ISSUES.md](KNOWN-ISSUES.md) |
| `power-profiles-daemon`, speed floor, `qcom-va-driver`, `iptsd` | Not changed |
| Performance profile while plugged in, balanced on battery | Not changed, but what you choose in GNOME holds only until the charger is plugged in or out |
| Wi-Fi, Bluetooth, camera, NPU and sleep rules | Not changed |
| Chromium switches for video and cameras | For all users, with WebGPU added. Omarchy's own Chromium also has a second way to the video chip (V4L2); Arch's uses `qcom-va-driver` |
| Start-up image: drivers and firmware, with the audio processor started there | Not changed for an installed system. The live system starts that processor later, because it resets USB |
| Firmware | All of `linux-firmware`. What only Microsoft has, USB4 included, comes from its download, not from the Windows partition |
| Installation: free space or whole disk, encryption, systemd-boot, one boot image, 2 GB boot partition, Btrfs with the logs and package files apart | Our own program, `surface-x2-install`. Omarchy's is tied to its desktop |
| Snapshots: one before every update, five kept, each in the start menu with its own boot image, running in memory, and a command that puts one back | Our own program, `surface-x2-snapshot`, with Omarchy's settings and start-up hook. Omarchy's is part of its update command; here `pacman` starts it |
| Memory compression and its settings by memory size, large memory pages, limits for programs that fill the memory, SSD and network tuning, TPM access, Bluetooth privacy, Wi-Fi country, Wi-Fi power saving off | Not changed |
| Short shutdown, log size, open files, lid and sleep delays, ten login attempts, `sudo` settings, SSH keep-alive, signing key servers, Windows programs' synchronisation (`ntsync`) | Not changed |
| Never sleeps by itself, power button opens a menu | GNOME's settings are set to do the same. GNOME would sleep after 15 minutes, on the charger too. Closing the cover or choosing sleep still works |
| Printing, finding printers and computers nearby, network folders, phones, docks, external screens' brightness (`ddcutil`) | Omarchy's packages and services |
| Fonts for all scripts and emoji | `noto-fonts-cjk` in place of Omarchy's own package of the same letters |
| Firewall that lets nothing in, real-time sound (`rtkit`), old drivers kept until the restart after a kernel update | Not changed. The firewall has no exceptions for Omarchy's apps |

## Left out

| Part | Why |
|---|---|
| Hyprland, its shell, themes, splash and login screen, menus, commands, keyboard shortcuts | Not wanted. GNOME does this |
| Preinstalled programs and programmer tools, among them Docker, LibreOffice, `fcitx5` and `yay` | Not wanted. `pacman -S` adds most |
| Omarchy's package servers, update command, clock and connection check servers | They keep a system Omarchy. Arch Linux ARM's are used |
| Signing with Omarchy's key for Secure Boot | Only Omarchy has the key. You can sign with your own, see [SECURE-BOOT.md](SECURE-BOOT.md) |
| Bluetooth pairing without a question, key ring without a password | GNOME has its own way for each |
| Settings and scripts for other computers | Not in this tablet. Among them are hibernation, camera relay and sensors, which Omarchy has on other Snapdragons only |
| Omarchy's choice of fonts | Part of its look |
| Tools that read firmware from the Windows partition | Not needed, all firmware is downloaded |

`fastrpc` for the NPU is not here because Omarchy does not install it for this tablet either.

## Different on purpose

These are ours, not Omarchy's, so your good experience with Omarchy does not cover them:

| Difference | Why |
|---|---|
| Speakers stop at -18 dB in the kernel | Protects them from programs that go around the limiters. One option lifts it, see [KNOWN-ISSUES.md](KNOWN-ISSUES.md) |
| No charge limit below 50 % | The tablet keeps it, and could seem not to charge in Windows |
| CPU slows down at 95 °C, the power chips' limits stay as set | Omarchy only shuts down at the limit |
| Unknown speed grade of the graphics chip runs slowly | Avoids clocks it may not stand |
| USB controller without a port is off, a crashed USB-C processor is left alone | Fixes for wake-ups and for losing USB-C |
| Restart two minutes after the kernel froze | Otherwise it would stay on and drain the battery |
| Snapshots lie beside the system on the disk, not inside it | Putting one back is then one step, which a power failure cannot break in half |
| Live system does not set up the TPM | So trying it leaves nothing behind |
