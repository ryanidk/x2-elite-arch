# Kernel patches

| Directory | What | From |
|---|---|---|
| `omarchy/` | Omarchy's whole `linux-omarchy-aarch64` 7.3.8-29 series, unchanged, in `series` order | [omarchy-pkgs](https://github.com/omacom/omarchy-pkgs) `a3080a17aea75b50a5a3856b7a0db4af810c9771` |
| `omarchy-dts/` | The 15 `linux-omarchy-dtbs` patches this tablet's tree needs, unchanged. 0134 (Pluton/TPM storage) is left out on purpose | same commit |
| `surface/` | This project's own changes, and 9010, which is [omarchy-pkgs#6089](https://github.com/omacom/omarchy-pkgs/pull/6089) `c8ee1b86` | this repository |

`SHA256SUMS` covers all of them; the build stops if one differs. Each patch keeps
its author's header and the kernel's licence.
