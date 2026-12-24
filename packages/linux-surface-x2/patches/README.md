# Kernel patches

| Directory | What | From |
|---|---|---|
| `omarchy/` | Omarchy's whole `linux-omarchy-aarch64` 7.3.8-32 series, unchanged, in `series` order | [omarchy-pkgs](https://github.com/omacom/omarchy-pkgs) `a66ab2e87a21d53ab90b972958cb7221a71d2e9a` |
| `omarchy-dts/` | The 16 `linux-omarchy-dtbs` patches this tablet's tree needs, unchanged. 0134 (Pluton/TPM storage) is left out on purpose | same commit |
| `surface/` | This project's own changes, and 9010, which is [omarchy-pkgs#6089](https://github.com/omacom/omarchy-pkgs/pull/6089) `c8ee1b86` | this repository |

`SHA256SUMS` covers all of them; the build stops if one differs. Each patch keeps
its author's header and the kernel's licence.
