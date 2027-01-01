# Sources

Retrieved 2026-12-24 (UTC), Omarchy 2027-01-01. Machine-readable pins are in `manifests/sources.json`.

| Source | Pin | Licence | Use |
|---|---|---|---|
| omacom/omarchy, branch `quattro` | 655b135fd15ff7cdd7dca7e68aae21f6b127df46 | MIT | Setup logic, reference |
| omacom/omarchy-pkgs, branch `master` | 43f4bda31e112e55a0436bee7418528a5218a1f9 | MIT (packaging) | Kernel patches, DTBs, support files |
| omacom/omarchy-iso | 117898e3957d74c66b1bd25064ff198246e0faad | MIT | Live-boot reference |
| systemd v262.2 | 63511d7283d7d0e2a2fc28075481afaf1a7be8f5 | LGPL-2.1-or-later | Device tree selection semantics |
| Linux 7.3.8 | kernel.org tarball | GPL-2.0-only | Kernel base |
| Mesa 26.3.3 | 36d5dd6f96244ceb3ab27e93cd20da63c8c57800151d032955d4d7adc81df025, signature 71C4B75620BC75708B4BDB254C95FAAB3EB073EC | MIT and others | Graphics driver |
| Mesa merge requests !46961, !45928, Omarchy's fix for shared screens | patches in `packages/mesa-surface-x2` | MIT | Adreno X2-45, shader compile time, a crash of Chromium's graphics process. !46901 and !47011, which WebGPU also needs, are already in 26.3.3 |
| power-profiles-daemon 0.30 | pinned by Omarchy's recipe | GPL-3.0-only | Power slider |
| radxa-pkg/qcom-va-driver | f71edf3e38431fc23644f52c6f9db9772535cbe6 | MIT | Hardware video |
| linux-surface/iptsd 3.1.2 | 9bdc77d9a633080ed3dc8d491c2ab1c7bc33272a | GPL-2.0-only | Touch and pen, with Omarchy's recipe. It starts only for a digitizer it knows |
| Arch Linux ARM base system | signature 68B3537F39A313B3E574D06777193F152BDBE6A6 | various | Live image |
| linux-msm/audioreach-topology | b4c1510fe6686ab8053715a02c34bec875ca5c6c | BSD-3-Clause | Audio topology |
| linux-firmware | tag 20261124 | see its WHENCE | Wi-Fi board data |
| Microsoft SurfacePro12withSnapdragon_Win11_28000_26.091.14453.0.msi | a35da2faa0af7c05b701ac9b451b70c335d8795b025427da082739b665d2a51a | proprietary | Audio, compute, USB4 firmware |
| Qualcomm_Adreno_Driver-v2026.10.1.zip | da37fef398373ffd797a3c15235324896fdd93224d4252e330cf302fa6399910 | proprietary | Video firmware |
| proot | v5.5.0, 25dc6a3134891f98a79f57ce1c2c1b23ff15cad1, with `tools/proot-arm64.patch` | GPL-2.0-or-later | Build tool only |
| Hardware reports PR 69, 87, 89, 95 | see manifest | see repository | Identification |

## Pull requests

| PR | Status | Relevance |
|---|---|---|
| omarchy #21559 | Merged 2026-12-03 as cb15b75c4 | Board setup. Evidence was a mock-root run |
| omarchy #23585 | **Open**, 8520e232 | LCD override persistence. Reproduced here |
| omarchy #22618 | **Closed, not merged** | Backport; Surface Pro 12 and ARM64 Secure Boot deferred to 4.7.0 |
| omarchy #23850 | **Open**, 8d0305f8 | SSD power and PHY modules missing from the initramfs |
| omarchy-pkgs #4660, #4661, #4663 | Merged 2026-12-03 | LCD tree, support package, USB4 firmware |
| omarchy-pkgs #5114, #5120 | Merged 2026-12-07/08 | Panel, GPU, Iris, Wi-Fi ASPM, **SPSS TPM** |
| omarchy-pkgs #5179, #5182 | Merged 2026-12-08 | Speaker profile, ceiling and limiter |
| omarchy-pkgs #6009 | **Open**, c8e90d74 | SDC423A OLED panel ID |
| omarchy-pkgs #6089 | **Open**, c8ee1b86 | Unused USB controller wakes the tablet |
| omarchy-pkgs #6388 | **Open**, 24c8f178 | USB PHY clocks; no hardware test |
| omarchy-pkgs #5510 | **Open**, f766973c | eDP signal setting, tested on a Surface Laptop 8 only |

## Disagreements between sources

- **Panel ID.** The board notes give `SDC4241` for OLED. Both X2 Elite reports give `SDC423A`. We accept both as OLED
  because the DSDT-derived and measured values are separate evidence.
- **"X2 Elite" SoC.** Some X2 Elite laptops are Glymur. This tablet's X2E-78-100 is Mahua, per the board tree.
- **EDID case.** Reports use both `LGD07CF` and `LGD07cf`. The hardware ID hash depends on the case; systemd uses
  lowercase. Report 18e69f34 has uppercase IDs that match no LCD entry.

## Not inspected

- Attachments that GitHub serves only when signed in, such as the photo in report issue 88.
- Full contents of all 790 kernel patches. Those naming this board or Mahua were located and the safety-relevant ones
  read. The rest were checked only by hash, by applying cleanly, and by compiling.
- lore.kernel.org threads. Mainline and linux-next trees were checked instead.
