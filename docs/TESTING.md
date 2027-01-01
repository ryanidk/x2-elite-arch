# Testing

| Command | What it shows | What it cannot show |
|---|---|---|
| `make test` | Detection, health check, boot image and stick tools on made-up data, including failures | Real hardware |
| `make audit` | The above, plus the built kernel: settings, safety patches, drivers for every device, values in all four trees | That a driver works |
| `make verify-image` | Contents of the image: drivers, firmware, users, services, the installer's tools, all start-up drivers | That it starts |
| `make vm-test` | The real loader, menu, start-up image and system in a virtual ARM machine with a pretend Windows SSD. Installs beside it and over it, and starts the result | Anything about Surface hardware. The kernel is the same, the device tree is not used |
| [PHYSICAL-VALIDATION.md](PHYSICAL-VALIDATION.md) | The tablet itself | |

## Results

Run on 2026-12-26, on the OLED build of the current sources: kernel package 7.3.8-7, Mesa 26.3.3-2,
support package 1-9, commit `d75c7d9`. Changes since then, up to kernel package 7.3.8-8, Mesa 26.3.3-3 and support package 1-14: unit tests (139 run,
138 passed, 1 skipped), ShellCheck and a build of the support package. Kernel, Mesa, video driver and image: NOT RUN, they are due on the owner's machine.

| Check | Result |
|---|---|
| Unit tests | 131 run, 130 passed, 1 skipped (it needs a normal user; CI runs it) |
| ShellCheck | Clean |
| `make audit`, kernel package | 56 checks, 0 failed |
| `make verify-image`, OLED image | 83 checks, 0 failed |
| `make vm-test`, OLED image | 13 of 13 cases passed: 22 checks in the live system, 24 after installing beside Windows, 25 after erasing the disk, 10 for snapshots. Not in one go: with two machines at once the build computer ran out of memory, which stopped three cases. They were run again on the same image; the last two, one at a time, passed on the third try |
| `make sbom` | 724 entries |
| Drivers compared with Omarchy's kernel package 7.3.8-36 | All 8,515 modules are there. Four of them (EROFS, FAT, VFAT, overlay) are built in |
| Kernel headers package | A small module was compiled against it on x86_64 and has the right version. It holds no signing key. On ARM: NOT RUN |
| Build on an ARM computer | On an Ubuntu 24.04 ARM virtual machine with 4 cores and 24 GB of memory, all packages, the kernel, the image and the file checks passed. In `vm-test`, the case `live` failed at first: GNOME was not running, with two test machines at once. Repeated alone on the same image, with the longer limits, it passed, so the likely reason is a slow machine; that is not proven. The other cases passed, by the owner's report |
| The same with support package 1-10, the second image | All steps passed, `vm-test` included. By the owner's report |
| Building the kernel and support packages twice | Done on 2026-12-24, before installation was added. Every file is the same. Only the recorded build date differs. Same computer and compiler cache |
| `dtbs_check` (device tree schemas), OLED trees | On 2026-12-24. Our changes add no message. Omarchy's board tree already has about 60 |
| `checkpatch.pl` on our patches | No errors |
| `systemd-analyze verify` on our services | No message. In the virtual machine no service failed |
| `power-profiles-daemon`'s own tests | 207 passed on x86_64; one, for AMD graphics, needed a second try. On emulated ARM64, outside `proot`, 206 passed. The last, `test_vanishing_hold`, gives a program one second to start and hung; with 30 seconds it passed three times out of three. NOT RUN while the package is built: they need D-Bus, which does not accept the user that `proot` pretends |
| `iptsd`'s and the video driver's own tests | Passed while they were built, in emulation |
| Graphics driver, WebGPU, video, touch, pen, speakers in use | They need the tablet: see [COMPATIBILITY.md](COMPATIBILITY.md) for what the owner reports |
| LCD image | NOT RUN. The kernel package, with the LCD trees, is checked. No LCD image was built |
| `namcap`, `shfmt` | NOT RUN: not installed in the build container |
| Anything on a Surface Pro 12 | NOT RUN: not authorized yet |

The virtual machine starts the same kernel, but no Surface hardware and not its device tree. It says nothing about
whether the tablet starts.

## Release gates

| Gate | State |
|---|---|
| A Research | Done |
| B Build | Done for OLED |
| C Automated checks | Done for OLED |
| D Safety review | Done for OLED. No P0 or P1 in the [risk register](RISK-REGISTER.md) is open in software. R9 and R10 are the owner's preparations |
| E External boot candidate | Reached for OLED |
| F Tried on the tablet | From USB: works, two images, see [COMPATIBILITY.md](COMPATIBILITY.md) and [PHYSICAL-VALIDATION.md](PHYSICAL-VALIDATION.md). Not every step is done |
| G Installation | Installer done and tested in virtual machines, with both ways to install. On the tablet: not started, needs the owner's own decision |
