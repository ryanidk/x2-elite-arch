#!/bin/bash
# Build the live USB files for the Surface Pro 12th Edition.
#
# usage: build-image.sh --panel oled|lcd --packages DIR --work DIR --out DIR
#                       [--rootfs TARBALL] [--cache DIR]
#
# Needs root for file ownership inside the image; use a container or a virtual
# machine. Works on files and directories only: no block device, loop device,
# mount or EFI variable is used, and none is passed on to the packages' scripts.
# Every build gets a new directory under --work; old ones are left to you.
#
# The result holds Microsoft's and Qualcomm's firmware when surface-x2-firmware
# is among the packages. Do not publish it.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
fail() { echo "build-image: $*" >&2; exit 1; }
step() { echo "== $*"; }

panel='' packages='' work='' out='' rootfs='' cache=''
while (($#)); do
  case $1 in
    --panel | --packages | --work | --out | --rootfs | --cache)
      (($# >= 2)) || fail "$1 needs a value"
      printf -v "${1#--}" '%s' "$2"; shift 2 ;;
    *) fail "unknown option $1" ;;
  esac
done
[[ $panel == oled || $panel == lcd ]] || fail '--panel must be oled or lcd'
[[ -d $packages ]] || fail '--packages must be a directory'
cache=${cache:-${work:+$work/cache}}
for dir in "$work" "$out" "$cache"; do
  case $(realpath -m -- "${dir:-/}") in
    / | /dev* | /boot* | /efi* | /proc* | /sys* | /etc* | /usr*) fail "unusable directory '$dir'" ;;
  esac
done
((EUID == 0)) || fail 'run this as root inside a container or virtual machine'
# Package scripts run as root under proot, which redirects paths but is no
# security boundary.
[[ -n ${X2_ALLOW_HOST:-} ]] || systemd-detect-virt -q 2>/dev/null || [[ -e /.dockerenv || -e /run/.containerenv ]] ||
  fail 'this looks like a real computer; use a container or virtual machine'
[[ ! -d /sys/firmware/efi/efivars || -z $(ls -A /sys/firmware/efi/efivars) ]] ||
  fail 'EFI variables are visible here; use a container that hides them'
for tool in bsdtar curl gpg mkfs.erofs mformat mcopy sgdisk sha256sum; do
  command -v "$tool" >/dev/null || fail "$tool is not installed"
done
mkdir -p "$work" "$out"
[[ -z $(ls -A "$out") ]] || fail "$out is not empty"
out=$(realpath "$out") packages=$(realpath "$packages")
mkdir -p "$cache"; cache=$(realpath "$cache")
work=$(mktemp -d "$(realpath "$work")/build.XXXXXX")

mapfile -t local < <(find "$packages" -maxdepth 1 -name '*.pkg.tar.zst' | sort)
for name in linux-surface-x2 surface-x2-support; do
  count=$(printf '%s\n' "${local[@]}" | grep -cE "/$name-[0-9][^/]*\.pkg" || :)
  ((count == 1)) || fail "expected one $name package in $packages, found $count"
done
printf '%s\n' "${local[@]}" | grep -q /surface-x2-firmware- ||
  echo 'build-image: no surface-x2-firmware: sound, battery details and USB4 will not work' >&2

# Version 5.1, which Debian and Ubuntu ship, does not translate statx: programs
# of the image then look up files on this computer instead.
proot=${PROOT:-$(command -v proot)} || fail 'proot is not installed'
"$proot" --help | grep -q -- --kill-on-exit || fail "$proot is too old; version 5.5 or newer is needed"
emulate=()
if [[ $(uname -m) != aarch64 ]]; then
  command -v qemu-aarch64-static >/dev/null || fail 'qemu-aarch64-static is needed'
  emulate=(-q qemu-aarch64-static)
fi
root=$work/root
epoch=${SOURCE_DATE_EPOCH:-$(date +%s)}
# BUILD_NUMBER tells builds of one day apart.
version=$(date -u -d "@$epoch" +%Y%m%d)${BUILD_NUMBER:+.$BUILD_NUMBER}-$panel
extra=()
# Run a program of the image. It gets a clean environment and a /dev without disks.
inside() {
  env -i PATH=/usr/bin HOME=/root LANG=C.UTF-8 TERM=dumb SOURCE_DATE_EPOCH="$epoch" "${extra[@]}" \
    "$proot" --kill-on-exit "${emulate[@]}" -r "$root" -b /proc -b "$work/dev:/dev" -b "$work/boot:/boot" \
    -b "$cache:/var/cache/pacman/pkg" -b "$packages:/packages" -b "$work/resolv.conf:/etc/resolv.conf" -w / "$@"
}

step 'Arch Linux ARM base system'
if [[ -z $rootfs ]]; then
  rootfs=$cache/ArchLinuxARM-aarch64-latest.tar.gz
  for f in "$rootfs" "$rootfs.sig"; do
    [[ -s $f ]] && continue
    curl -fsSL -o "$f.part" "https://os.archlinuxarm.org/os/${f##*/}"
    mv "$f.part" "$f"
  done
fi
export GNUPGHOME=$work/gnupg
mkdir -m700 "$GNUPGHOME"
gpg --batch -q --import "$here/archlinuxarm.asc"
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

step 'packages'
list() { grep -vE '^\s*(#|$)' "$here/$1"; }
cp "$root/etc/pacman.conf" "$work/pacman.conf"
sed -i 's/^CheckSpace/#CheckSpace/; s/^\[options\]/[options]\nDisableSandbox/' "$root/etc/pacman.conf"
inside bash -c 'pacman-key --init && pacman-key --populate archlinuxarm' >"$work/keys.log" 2>&1 ||
  { cat "$work/keys.log" >&2; fail 'could not set up the package signing keys'; }
mapfile -t remove < <(list remove.list)
for name in "${remove[@]}"; do
  if inside pacman -Qq "$name" >/dev/null 2>&1; then
    inside pacman -Rns --noconfirm "$name"
  fi
done
# The initramfs is built once, at the end.
mkdir -p "$root/etc/pacman.d/hooks"
ln -sf /dev/null "$root/etc/pacman.d/hooks/90-mkinitcpio-install.hook"
mapfile -t add < <(list packages.list)
inside pacman -Syu --noconfirm --needed "${add[@]}"
# Built here a moment ago, so unsigned.
inside pacman -U --noconfirm "${local[@]/#"$packages"//packages}"
inside pacman -Q | sort >"$work/packages.txt"
kernel=$(basename "$(dirname "$root"/usr/lib/modules/*/surface-x2)")
[[ $(ls "$root/usr/lib/modules") == "$kernel" ]] || fail 'the image has more than one kernel'

step 'live settings'
cp -rT --no-preserve=ownership "$here/overlay" "$root"
chmod 440 "$root/etc/sudoers.d/live"
# The base system comes with a known user and known passwords.
inside userdel -r alarm 2>/dev/null || :
inside passwd -l root >/dev/null
inside useradd -m -G wheel,video,audio,input,render -s /bin/bash live
inside passwd -d live >/dev/null
echo surface-x2 >"$root/etc/hostname"
echo 'LANG=C.UTF-8' >"$root/etc/locale.conf"
: >"$root/etc/fstab"
: >"$root/etc/machine-id"
inside glib-compile-schemas --strict /usr/share/glib-2.0/schemas
unit() { inside systemctl --root=/ "$@"; }
unit disable systemd-networkd.service systemd-networkd.socket systemd-networkd-wait-online.service
unit enable NetworkManager.service bluetooth.service surface-x2-dsp.service surface-x2-power.service pacman-keys.service gdm.service
# Nothing may repair, grow, encrypt or register anything on this computer.
unit mask systemd-boot-random-seed.service systemd-boot-update.service systemd-bless-boot.service \
  systemd-firstboot.service systemd-growfs-root.service systemd-repart.service systemd-homed.service \
  systemd-tpm2-setup.service systemd-tpm2-setup-early.service systemd-pcrphase.service \
  systemd-pcrphase-sysinit.service systemd-pcrmachine.service hibernate.target hybrid-sleep.target \
  suspend-then-hibernate.target
# systemd's own installer, partitioner, boot loader writer and the like, which
# any program could start through a socket. The first one below only makes
# turning off slower: there is no root disk to let go of.
unit mask system-install.target factory-reset.target storage-target-mode.target \
  mkinitcpio-generate-shutdown-ramfs.service systemd-sysinstall.service systemd-storagetm.service systemd-sysupdated.service systemd-sysupdate.service systemd-sysupdate.timer \
  systemd-{repart,sysinstall,bootctl,cryptenroll,factory-reset,storage-block,storage-fs,sysupdate,pcrlock}{.socket,@.service}
rm -f "${root:?}/usr/bin/systemd-sysinstall"
# GNOME depends on these but starts without them: partitioning, mounting and
# RAID tools, and an SSH server.
unit mask udisks2.service sshd.service sshdgenkeys.service mdmonitor.service
while read -r file; do
  [[ -f $root$file ]] || fail "remove-files.list names $file, which is not there; look for its new name"
  rm "${root:?}$file"
done < <(list remove-files.list)
# Build leftovers, the signing key made above, and Qualcomm firmware for other
# devices (over 500 MB).
cp "$work/pacman.conf" "$root/etc/pacman.conf"
rm -rf "${root:?}/etc/pacman.d/gnupg" "${root:?}/etc/pacman.d/hooks" "${root:?}/packages"
find "${root:?}/var/log" "${root:?}/var/lib/pacman/sync" -type f -delete
find "${root:?}"/usr/share/{doc,gtk-doc,info,man} "${root:?}/usr/include" -mindepth 1 -delete 2>/dev/null || :
qcom=${root:?}/usr/lib/firmware/qcom
find "$qcom" -mindepth 1 ! -path "$qcom/gen80100*" ! -path "$qcom/vpu*" ! -path "$qcom/glymur" \
  ! -path "$qcom/glymur/microsoft*" ! -path "$qcom/glymur/surface-pro-12th-edition*" \
  ! -path "$qcom/glymur/GLYMUR-Microsoft-Surface*" -delete 2>/dev/null || :
# The device tree and the command line already hide the internal SSD. Without a
# driver nothing in the live system can bring it back.
nvme=('(' -name 'nvme.ko*' -o -name 'nvme[-_t]*.ko*' ')') # not nvmem, small on-chip memories
find "${root:?}/usr/lib/modules" "${nvme[@]}" -delete
inside depmod "$kernel"
if find "$root/usr/lib/modules" "${nvme[@]}" | grep -q .; then
  fail 'the image still has an NVMe driver'
fi
if find "$root/etc" -lname '/dev/disk/*' | grep -q . || [[ -s $root/etc/fstab ]]; then
  fail 'the image refers to a disk'
fi

step 'root image'
stick=$out/usb-files
files=$stick/surface-x2/$version
mkdir -p "$files" "$stick/EFI/BOOT" "$out/test"
# Debian and Ubuntu build mkfs.erofs without zstd.
compress=lz4hc,9
if mkfs.erofs --help 2>&1 | grep -qw zstd; then compress=zstd,9; fi
mkfs.erofs -z"$compress" -C65536 -Efragments -T"$epoch" -U00000000-0000-0000-0000-000000000000 --quiet \
  "$files/root.erofs" "$root"
sum=$(sha256sum "$files/root.erofs"); sum=${sum%% *}

step 'boot files'
cmdline=$(grep -v '^#' "$here/cmdline.live" | tr '\n' ' '); cmdline=${cmdline% }
extra=("SURFACE_X2_LIVE=$version $(stat -c %s "$files/root.erofs") $sum")
cp "$here/mkinitcpio-live.conf" "$here/grub-early.cfg" "$work/boot/"
inside surface-x2-mkuki --panel "$panel" --live --config /boot/mkinitcpio-live.conf --cmdline "$cmdline" --output /boot/linux.efi
# The same boot image without a device tree, for the virtual machine test.
inside surface-x2-mkuki --panel none --config /boot/mkinitcpio-live.conf --cmdline "$cmdline" --output /boot/linux-vm.efi
inside grub-mkstandalone -O arm64-efi -o /boot/bootaa64.efi --locales= --fonts= --themes= \
  --modules='part_gpt part_msdos fat regexp smbios linux chain configfile normal echo test read reboot halt sleep hashsum gcry_sha256' \
  boot/grub/grub.cfg=/boot/grub-early.cfg
cp "$work/boot/linux.efi" "$files/linux.efi"
cp "$work/boot/linux-vm.efi" "$out/test/"
cp "$work/boot/bootaa64.efi" "$stick/EFI/BOOT/BOOTAA64.EFI"
echo "$cmdline" >"$files/cmdline"
cp "$work/packages.txt" "$files/packages.txt"
(cd "$files" && sha256sum -- linux.efi >boot.sha256)
(cd "$files" && sha256sum -- boot.sha256 cmdline linux.efi packages.txt root.erofs >SHA256SUMS)
(cd "$stick" && sha256sum -- EFI/BOOT/BOOTAA64.EFI >surface-x2/loader.sha256)
python3 -I "$here/../tools/usb-files.py" menu "$stick"

step 'disk image'
# The same files as a disk image, for people who write images. Plain file I/O.
size=$(($(du -sm "$stick" | cut -f1) + 64))
image=$out/surface-x2-$version.img
truncate -s $((size + 2))M "$image"
sgdisk -n1:2048:+${size}M -t1:0700 -c1:SURFACEX2 "$image" >/dev/null
export MTOOLS_SKIP_CHECK=1
mformat -i "$image@@1M" -F -v SURFACEX2 -T $((size * 2048)) -h 255 -s 63 ::
mcopy -s -Q -i "$image@@1M" "$stick"/* ::
(cd "$out" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum >"$work/SHA256SUMS")
cp "$work/SHA256SUMS" "$out/"
echo "== done: $version, kernel $kernel"
du -sh "$stick" "$image"
