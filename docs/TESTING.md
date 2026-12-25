# Testing

| Command | What it shows | What it cannot show |
|---|---|---|
| `make test` | Detection, health check, boot image and stick tools on made-up data, including failures | Real hardware |
| `make audit` | The above, plus the built kernel: settings, safety patches, drivers for every device, values in all four trees | That a driver works |
| `make verify-image` | Contents of the image: drivers, firmware, users, services, the installer's tools, all start-up drivers | That it starts |
| `make vm-test` | The real loader, menu, start-up image and system in a virtual ARM machine with a pretend Windows SSD. Installs beside it and over it, and starts the result | Anything about Surface hardware. The kernel is the same, the device tree is not used |
| [PHYSICAL-VALIDATION.md](PHYSICAL-VALIDATION.md) | The tablet itself | |

## Results

**These are for the version before installation and disk writing were added. The kernel, the image and all
checks but the unit tests are still to be repeated for the current sources.**

Run on 2026-12-24, on the OLED build with GNOME, the speakers, the new graphics driver and WebGPU.

| Check | Result |
|---|---|
| Unit tests | 98 run, 97 passed, 1 skipped (it needs a normal user; CI runs it) |
| ShellCheck | Clean |
| `make audit`, kernel package | 66 checks, 0 failed |
| `make verify-image`, OLED image | 70 checks, 0 failed |
| `make vm-test`, OLED image | 11 of 11 cases passed. One of them checks 24 rules in the running system, GNOME among them. That one failed at first because the test changed the power profile from a console, which has no permission for it. It passed on the same image after the test was corrected |
| `make sbom` | 637 entries |
| Building the kernel and support packages twice | Done before the latest changes. Every file is the same. Only the recorded build date differs. Same computer and compiler cache |
| `dtbs_check` (device tree schemas), OLED trees | Our changes add no message. Omarchy's board tree already has about 60 |
| `checkpatch.pl` on our patches | No errors |
| `systemd-analyze verify` on our services | No message |
| `power-profiles-daemon`'s own tests | 207 passed on x86_64. In emulation NOT RUN: they get stuck there. One, for AMD graphics, needed a second try |
| `iptsd`'s and the video driver's own tests | Passed while they were built, in emulation |
| Graphics driver, WebGPU, video, touch, pen, speakers in use | NOT RUN: they need the tablet. The files are checked, not what they do |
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
| E External boot candidate | Reached for the version before. To be repeated |
| F Tried on the tablet | Not started. Needs the owner's explicit go-ahead |
| G Installation | Installer written, checks due. On the tablet: not started, needs the owner's own decision |
