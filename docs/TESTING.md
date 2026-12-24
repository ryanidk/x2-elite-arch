# Testing

| Command | What it shows | What it cannot show |
|---|---|---|
| `make test` | Detection, health check, boot image and stick tools on made-up data, including failures | Real hardware |
| `make audit` | The above, plus the built kernel: settings, safety patches, drivers for every device, values in all six trees | That a driver works |
| `make verify-image` | Contents of the image: drivers, firmware, users, services, tools that must be absent, all start-up drivers | That it starts |
| `make vm-test` | The real loader, menu, start-up image and system in a virtual ARM machine with a pretend Windows SSD | Anything about Surface hardware. The kernel is the same, the device tree is not used |
| [PHYSICAL-VALIDATION.md](PHYSICAL-VALIDATION.md) | The tablet itself | |

## Results

| Check | Result |
|---|---|
| Unit tests | 86 run, 85 passed, 1 skipped (it needs a normal user; CI runs it) |
| ShellCheck | Clean |
| Device tree inspection, six trees | Passed |
| Kernel package inspection | NOT RUN: the kernel is being built |
| Image inspection | NOT RUN: needs the kernel |
| Virtual machine, nine cases | NOT RUN: needs the image |
| `dtbs_check` (device tree schemas), OLED trees | Our changes add no message. Omarchy's board tree already has about 60 |
| Anything on a Surface Pro 12 | NOT RUN: not authorized yet |
