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
| Unit tests | 93 run, 92 passed, 1 skipped (it needs a normal user; CI runs it) |
| ShellCheck | Clean |
| Kernel package, image, virtual machine | NOT RUN on the current code. An earlier build passed the first two; see the review log |
| `dtbs_check` (device tree schemas), OLED trees | Our changes add no message. Omarchy's board tree already has about 60 |
| `checkpatch.pl` on our patches | No errors |
| `systemd-analyze verify` on our services | No message |
| `namcap`, `shfmt` | NOT RUN: not installed in the build container |
| Anything on a Surface Pro 12 | NOT RUN: not authorized yet |
