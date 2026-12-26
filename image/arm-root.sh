# shellcheck shell=bash disable=SC2154
# An Arch Linux ARM system in a folder, for image/build-image.sh and
# tools/build-arm.sh, which read this file. Works on files and directories only:
# no block device, loop device, mount or EFI variable is used, and none is
# passed on to the programs inside.
#
# They set: me, work (a new folder), cache, and maybe rootfs and epoch.
fail() { echo "$me: $*" >&2; exit 1; }
step() { echo "== $*"; }

check_folder() {
  case $(realpath -m -- "${1:-/}") in
    / | /dev* | /boot* | /efi* | /proc* | /sys* | /etc* | /usr*) fail "unusable directory '$1'" ;;
  esac
}

check_computer() {
  local tool
  ((EUID == 0)) || fail 'run this as root inside a container or virtual machine'
  # Package scripts run as root under proot, which redirects paths but is no
  # security boundary.
  [[ -n ${X2_ALLOW_HOST:-} ]] || systemd-detect-virt -q 2>/dev/null || [[ -e /.dockerenv || -e /run/.containerenv ]] ||
    fail 'this looks like a real computer; use a container or virtual machine'
  [[ ! -d /sys/firmware/efi/efivars || -z $(ls -A /sys/firmware/efi/efivars) ]] ||
    fail 'EFI variables are visible here; use a container that hides them'
  for tool in bsdtar curl gpg sha256sum "$@"; do
    command -v "$tool" >/dev/null || fail "$tool is not installed"
  done
}

find_proot() {
  # Version 5.1, which Debian and Ubuntu ship, does not translate statx: programs
  # of the image then look up files on this computer instead.
  proot=${PROOT:-$(command -v proot)} || fail 'proot is not installed'
  "$proot" --help | grep -q -- --kill-on-exit || fail "$proot is too old; version 5.5 or newer is needed"
  emulate=()
  if [[ $(uname -m) != aarch64 ]]; then
    command -v qemu-aarch64-static >/dev/null || fail 'qemu-aarch64-static is needed'
    emulate=(-q qemu-aarch64-static)
  fi
}

# Run a program of the ARM system. It gets a clean environment and a /dev
# without disks. "extra" adds variables, "binds" adds proot options.
extra=() binds=()
inside() {
  env -i PATH=/usr/bin HOME=/root LANG=C.UTF-8 TERM=dumb SOURCE_DATE_EPOCH="$epoch" "${extra[@]}" \
    "$proot" --kill-on-exit "${emulate[@]}" -r "$root" -b /proc -b "$work/dev:/dev" -b "$work/boot:/boot" \
    -b "$cache:/var/cache/pacman/pkg" -b "$work/resolv.conf:/etc/resolv.conf" "${binds[@]}" -w / "$@"
}

# Unpack the signed base system into $work/root.
make_root() {
  local f dev n
  root=$work/root epoch=${epoch:-$(date +%s)}
  if [[ -z ${rootfs:-} ]]; then
    rootfs=$cache/ArchLinuxARM-aarch64-latest.tar.gz
    for f in "$rootfs" "$rootfs.sig"; do
      [[ -s $f ]] && continue
      # Its certificate does not cover this name. The signature is what counts.
      curl -fsSL --retry 3 -o "$f.part" "http://os.archlinuxarm.org/os/${f##*/}"
      mv "$f.part" "$f"
    done
  fi
  export GNUPGHOME=$work/gnupg
  mkdir -m700 "$GNUPGHOME"
  gpg --batch -q --import "$(dirname "${BASH_SOURCE[0]}")/archlinuxarm.asc"
  gpg --batch --status-fd 1 --verify "$rootfs.sig" "$rootfs" 2>/dev/null |
    grep -q '^\[GNUPG:\] VALIDSIG 68B3537F39A313B3E574D06777193F152BDBE6A6 ' || fail "$rootfs has no valid signature; delete it to download it again"
  mkdir -p "$root" "$work/dev/shm" "$work/boot"
  bsdtar -xpf "$rootfs" -C "$root"
  for dev in 'null 3' 'zero 5' 'full 7' 'random 8' 'urandom 9'; do
    mknod -m666 "$work/dev/${dev% *}" c 1 "${dev#* }"
  done
  ln -s /proc/self/fd "$work/dev/fd"
  for n in 0:stdin 1:stdout 2:stderr; do ln -s "/proc/self/fd/${n%:*}" "$work/dev/${n#*:}"; done
  cp -L /etc/resolv.conf "$work/resolv.conf"
  cp "$root/etc/pacman.conf" "$work/pacman.conf"
  sed -i 's/^CheckSpace/#CheckSpace/; s/^\[options\]/[options]\nDisableSandbox/' "$root/etc/pacman.conf"
  # A proot that misses a system call looks for such files on this computer.
  inside bash -c '[[ -r /etc/arch-release ]]' || fail "$proot looks up files outside the Arch system; build it with tools/proot-arm64.patch"
  inside bash -c 'pacman-key --init && pacman-key --populate archlinuxarm' >"$work/keys.log" 2>&1 ||
    { cat "$work/keys.log" >&2; fail 'could not set up the package signing keys'; }
}
