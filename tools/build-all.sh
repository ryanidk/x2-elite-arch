#!/bin/bash
# Every build step and every check of BUILD.md, on an Ubuntu 24.04 virtual
# machine. Everything is written under build/. Finished steps are skipped when
# this runs again, so an interrupted build goes on at the step it was in.
#
# usage: sudo tools/build-all.sh
#
# makepkg refuses to run as root, so its steps run as the user who called sudo.
# Settings, after sudo: PANEL (oled or lcd), JOBS (compiler processes), VM_JOBS
# (test machines at once, 7 GB of memory each), VM_SPEED (raise it if they time out).
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
W=$PWD/build P=${PANEL:-oled} user=${SUDO_USER:-}
stop() { echo "build-all: $*" >&2; exit 1; }
[[ $EUID == 0 && -n $user && $user != root ]] || stop 'run this with sudo, as a normal user'
systemd-detect-virt -q || stop 'this looks like a real computer; use a virtual machine'
[[ $P == oled || $P == lcd ]] || stop 'PANEL must be oled or lcd'
[[ $(getconf PAGESIZE) == 4096 ]] || stop 'this kernel has large memory pages, on which the ARM programs may not run; use the generic kernel'
# The steps that run as root refuse to work where UEFI variables can be reached.
# This hides the virtual machine's own from this script and what it starts.
if [[ -d /sys/firmware/efi/efivars && -n $(ls -A /sys/firmware/efi/efivars) ]]; then
  [[ -z ${X2_HIDDEN:-} ]] || stop 'could not hide the UEFI variables'
  # shellcheck disable=SC2016
  X2_HIDDEN=1 exec unshare --mount --propagation private bash -c \
    'mount -t tmpfs -o ro none /sys/firmware/efi/efivars && exec "$@"' - "$PWD/tools/build-all.sh"
fi

memory=$(awk '/^MemTotal/ {print int($2 / 1048576)}' /proc/meminfo)
# About 1 GB of memory for each compiler process.
jobs=$(nproc); ((jobs <= memory)) || jobs=$memory
export JOBS=${JOBS:-$jobs} VM_SPEED=${VM_SPEED:-3} TMPDIR=$W/tmp PACKAGER='surface-x2 local build'
# A test machine takes up to 7 GB. With too little left, it freezes or Linux stops it, and its test fails.
export VM_JOBS=${VM_JOBS:-$((memory >= 16 ? 2 : 1))}
mkdir -p "$W"/{logs,done,tmp} && chmod 1777 "$W/tmp" || exit 1
chown "$user:" "$W"
free=$(df -BG --output=avail "$W" | tail -1 | tr -dc 0-9)
echo "computer: $(uname -m), $(nproc) cores, $memory GB of memory, $free GB of disk free"
swap=$(awk '/^SwapTotal/ {print int($2 / 1048576 + 0.5)}' /proc/meminfo)
((memory >= 7 && memory + swap >= 9)) || stop 'at least 10 GB of memory are needed, or 8 GB and a swap file of 2 GB'
((free >= 60)) || [[ -e $W/done/kernel ]] || stop 'at least 60 GB of free disk are needed'

# sudo leaves root's home folder in the environment.
as_user=(runuser -u "$user" -- env HOME="$(getent passwd "$user" | cut -d: -f6)")
# Ubuntu's proot is too old. The commit is the one of the tag v5.5.0. Built again when the patch is new.
export PROOT=$W/proot/src/proot
if [[ ! -x $PROOT ]] || ! cmp -s tools/proot-arm64.patch "$W/proot/patched"; then
  # shellcheck disable=SC2016
  "${as_user[@]}" bash -c 'set -e
    [[ -d $1 ]] || git clone -q --depth 1 --branch v5.5.0 https://github.com/proot-me/proot.git "$1"
    [[ $(git -C "$1" rev-parse HEAD) == 25dc6a3134891f98a79f57ce1c2c1b23ff15cad1 ]] || { echo "unexpected proot"; exit 1; }
    git -C "$1" checkout -q -- src
    git -C "$1" apply "$2"
    make -C "$1/src" clean proot
    cp "$2" "$1/patched"' - "$W/proot" "$PWD/tools/proot-arm64.patch" >"$W/logs/proot.log" 2>&1 || { tail -20 "$W/logs/proot.log"; stop 'proot did not build'; }
fi

failed=()
# run TARGET: a make target, once
run() {
  local start=$SECONDS as=("${as_user[@]}")
  [[ -e $W/done/$1 ]] && { echo "done before: $1"; return 0; }
  case $1 in arm-packages | image | verify-image | vm-test | sbom) as=() ;; esac
  echo "$(date +%H:%M) $1 ..."
  if "${as[@]}" make PANEL="$P" "$1" >"$W/logs/$1.log" 2>&1 </dev/null; then
    touch "$W/done/$1"
    echo "passed: $1 ($(((SECONDS - start) / 60)) min)"
  else
    failed+=("$1")
    echo "FAILED: $1 ($(((SECONDS - start) / 60)) min). The end of its log:"
    grep -E '^(FAIL|ERROR)' "$W/logs/$1.log" | cut -c1-400 | head -20
    tail -n 25 "$W/logs/$1.log" | cut -c1-400
    return 1
  fi
}

all() {
  local target
  # Each needs one before it. The kernel takes longest, so what could fail sooner
  # comes first.
  for target in doctor fetch-key firmware support fetch-arm arm-packages kernel image; do run "$target" || return; done
  # These are checks: one that fails does not stop the others.
  for target in audit verify-image vm-test sbom; do run "$target"; done
}
all
echo
if ((${#failed[@]})); then echo "FAILED: ${failed[*]}. Do not use the image."; exit 1; fi
sha256sum "$W/packages/"*.pkg.tar.zst "$W/out-$P/"*.img | sed "s|$W/||"
echo "Everything passed. The files for the stick are in $W/out-$P/usb-files."
