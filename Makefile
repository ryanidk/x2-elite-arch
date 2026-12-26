# Targets for building and checking. Nothing here writes to a disk or a stick,
# and nothing here deletes files.
SHELL := /bin/bash
.SHELLFLAGS := -euo pipefail -c
.PHONY: doctor fetch fetch-key fetch-arm verify-sources packages kernel firmware support arm-packages test lint audit image verify-image vm-test sbom clean panel

B := $(CURDIR)/build
PKGDEST ?= $(B)/packages
PROOT ?= proot
MAKEPKG = env SRCDEST=$(B)/sources PKGDEST=$(PKGDEST) BUILDDIR=$(B)/makepkg GNUPGHOME=$(B)/gnupg \
  makepkg --config $(CURDIR)/packages/makepkg-cross.conf -d -f -C --noconfirm
TOOLS := 7z alsatplg bc bison bsdtar curl dtc flex fsck.erofs gawk git gpg grub-script-check hexdump m4 makepkg mcopy mformat mkfs.erofs \
  modinfo msiextract pahole python3 qemu-system-aarch64 sgdisk shellcheck xz zstd

doctor:
	@bad=0; for t in $(TOOLS); do command -v $$t >/dev/null || { echo "missing: $$t"; bad=1; }; done; \
	if [[ $$(uname -m) != aarch64 ]]; then for t in aarch64-linux-gnu-gcc qemu-aarch64-static; do \
	  command -v $$t >/dev/null || { echo "missing: $$t"; bad=1; }; done; fi; \
	$(PROOT) --help 2>/dev/null | grep -q -- --kill-on-exit || { echo "proot 5.5 or newer is missing; set PROOT"; bad=1; }; \
	[[ $$bad == 0 ]] && echo "all tools found"

# Greg Kroah-Hartman's key, as kernel.org publishes it. Only the one with the
# fingerprint below is accepted.
KERNEL_KEY := https://kernel.org/.well-known/openpgpkey/hu/e3n9xnm94c5apezqnj1pmrfuaoyfm8cf?l=gregkh

# Built inside an emulated Arch Linux ARM system.
ARM_PACKAGES := qcom-va-driver iptsd omarchy-power-profiles-daemon mesa-surface-x2

# Downloads and checks every source without building.
fetch: fetch-key fetch-arm
	for p in linux-surface-x2 surface-x2-firmware surface-x2-support; do (cd packages/$$p && $(MAKEPKG) --verifysource); done

fetch-key:
	mkdir -p $(B)/sources $(B)/packages $(B)/makepkg
	install -d -m700 $(B)/gnupg
	curl -fsSL --retry 3 '$(KERNEL_KEY)' | GNUPGHOME=$(B)/gnupg gpg --batch --import
	GNUPGHOME=$(B)/gnupg gpg --batch --list-keys 647F28654894E3BD457199BE38DBBDC86092693E
	GNUPGHOME=$(B)/gnupg gpg --batch --import packages/mesa-surface-x2/keys/pgp/*.asc

# Debian's makepkg computes the checksum of a git source differently from Arch's,
# so arm-packages checks those two.
fetch-arm: fetch-key
	for p in $(ARM_PACKAGES); do skip=; if [[ $$p == @(iptsd|omarchy-power-profiles-daemon) ]]; then skip=--skipchecksums; fi; \
	  (cd packages/$$p && $(MAKEPKG) --verifysource $$skip); done

verify-sources:
	cd packages/linux-surface-x2 && sha256sum -c --quiet SHA256SUMS
	@echo "kernel patches, trees and configuration match"

packages: kernel firmware support fetch-arm

kernel: verify-sources
	cd packages/linux-surface-x2 && $(MAKEPKG)

firmware:
	cd packages/surface-x2-firmware && $(MAKEPKG)

support:
	cd packages/surface-x2-support && $(MAKEPKG)

# Needs root, like the image.
arm-packages:
	PROOT=$(PROOT) tools/build-arm.sh --sources $(B)/sources --out $(PKGDEST) --work $(B)/arm --cache $(B)/cache --skip-tests omarchy-power-profiles-daemon $(ARM_PACKAGES:%=packages/%)

test:
	python3 -B -m unittest discover -b -s tests

lint:
	shellcheck -x image/build-image.sh image/arm-root.sh tools/build-arm.sh tools/build-all.sh packages/linux-surface-x2/sums.sh \
	  packages/surface-x2-support/bin/surface-x2-mkuki packages/surface-x2-support/bin/surface-x2-{update-boot,windows} packages/surface-x2-support/lib/{start-dsp,boot-good}
	shellcheck -s dash -e SC2034,SC3043,SC1008,SC2015 packages/surface-x2-support/initcpio/live.hook
	for f in packages/*/PKGBUILD packages/surface-x2-support/initcpio/live.install; do bash -n $$f; done

# The kernel package, unpacked into a new folder and inspected.
audit: verify-sources lint test
	mkdir -p $(B)
	dir=$$(mktemp -d $(B)/audit.XXXXXX); \
	bsdtar -xf $(PKGDEST)/linux-surface-x2-[0-9]*.pkg.tar.zst -C "$$dir"; \
	python3 -B tests/inspect-build.py kernel "$$dir"

panel:
	@[[ "$(PANEL)" == oled || "$(PANEL)" == lcd ]] || { echo "add PANEL=oled or PANEL=lcd"; exit 1; }

image: panel
	PROOT=$(PROOT) image/build-image.sh --panel $(PANEL) --packages $(PKGDEST) --work $(B)/work --out $(B)/out-$(PANEL) --cache $(B)/cache

verify-image: panel
	python3 -B tests/inspect-build.py image $(B)/out-$(PANEL) $(PANEL)

vm-test: panel
	python3 -B tests/vm-test.py $(B)/out-$(PANEL)

sbom: panel
	python3 -I tools/sbom.py $(B)/out-$(PANEL) >$(B)/out-$(PANEL)/sbom.spdx.json

clean:
	@echo "Everything built is under $(B). Look through it and delete what you no longer need."
