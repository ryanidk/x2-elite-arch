# Kernel patches

| Directory | What | From |
|---|---|---|
| `omarchy/` | Omarchy's whole `linux-omarchy-aarch64` 7.3.8-37 series, unchanged, in `series` order | [omarchy-pkgs](https://github.com/omacom/omarchy-pkgs) `d0ed80179cc0f25f4a6169553d014b4a1fad2b80` |
| `omarchy-dts/` | The 17 `linux-omarchy-dtbs` patches this tablet's tree needs, unchanged | same commit |
| `surface/` | This project's own changes, and 9010, which is [omarchy-pkgs#6089](https://github.com/omacom/omarchy-pkgs/pull/6089) `c8ee1b86` | this repository |

`SHA256SUMS` covers all of them; the build stops if one differs. Each patch keeps
its author's header and the kernel's licence.
