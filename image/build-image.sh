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
me=build-image
# shellcheck source=image/arm-root.sh
. "$here/arm-root.sh"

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
for dir in "$work" "$out" "$cache"; do check_folder "$dir"; done
check_computer mkfs.erofs mformat mcopy sgdisk
mkdir -p "$work" "$out"
[[ -z $(ls -A "$out") ]] || fail "$out is not empty"
out=$(realpath "$out") packages=$(realpath "$packages")
mkdir -p "$cache"; cache=$(realpath "$cache")
work=$(mktemp -d "$(realpath "$work")/build.XXXXXX")

mapfile -t local < <(find "$packages" -maxdepth 1 -name '*.pkg.tar.zst' ! -name '*-headers-*' | sort)
for name in linux-surface-x2 surface-x2-support mesa-surface-x2 omarchy-power-profiles-daemon qcom-va-driver iptsd; do
  count=$(printf '%s\n' "${local[@]}" | grep -cE "/$name-[0-9][^/]*\.pkg" || :)
  ((count == 1)) || fail "expected one $name package in $packages, found $count"
done
printf '%s\n' "${local[@]}" | grep -q /surface-x2-firmware- ||
  echo 'build-image: no surface-x2-firmware: sound, battery details and USB4 will not work' >&2

find_proot
binds=(-b "$packages:/packages")
epoch=${SOURCE_DATE_EPOCH:-$(date +%s)}
# BUILD_NUMBER tells builds of one day apart.
version=$(date -u -d "@$epoch" +%Y%m%d)${BUILD_NUMBER:+.$BUILD_NUMBER}-$panel

step 'Arch Linux ARM base system'
make_root

step 'packages'
list() { grep -vE '^\s*(#|$)' "$here/$1"; }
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
# First, or pacman would pick another package that provides JACK.
inside pacman -Syu --noconfirm --needed pipewire-jack
# Built here a moment ago, so unsigned. Before the rest, which would otherwise
# bring Arch's own graphics driver and power profiles.
inside pacman -U --noconfirm "${local[@]/#"$packages"//packages}"
inside pacman -S --noconfirm --needed "${add[@]}"
inside pacman -Q | sort >"$work/packages.txt"
kernel=$(basename "$(dirname "$root"/usr/lib/modules/*/surface-x2)")
[[ $(ls "$root/usr/lib/modules") == "$kernel" ]] || fail 'the image has more than one kernel'

step 'settings'
# The base system comes with a known user and known passwords.
inside userdel -r alarm 2>/dev/null || :
inside passwd -l root >/dev/null
echo surface-x2 >"$root/etc/hostname"
echo 'LANG=C.UTF-8' >"$root/etc/locale.conf"
: >"$root/etc/fstab"
: >"$root/etc/machine-id"
install -Dm644 "$here/pacman-keys.service" -t "$root/etc/systemd/system"
unit() { inside systemctl --root=/ "$@"; }
# The base system switches sshd on, and GNOME brings it back.
unit disable sshd.service systemd-networkd.service systemd-networkd.socket systemd-networkd-wait-online.service
unit enable NetworkManager.service bluetooth.service surface-x2-dsp.service surface-x2-power.service power-profiles-daemon.service pacman-keys.service gdm.service \
  systemd-oomd.service linux-modules-cleanup.service ufw.service systemd-resolved.service avahi-daemon.service cups.socket cups.path \
  omarchy-shutdown-ramfs.timer
unit mask NetworkManager-wait-online.service
# As in Omarchy: programs reach out, nothing reaches in.
sed -i "s/^ENABLED=no$/ENABLED=yes/" "$root/etc/ufw/ufw.conf"
grep -qx "ENABLED=yes" "$root/etc/ufw/ufw.conf"

# Also as in Omarchy, in files of other packages: ten tries before a login is
# locked for two minutes, and names of printers and computers nearby.
sed -i -E 's/^(auth\s+required\s+pam_faillock.so)\s+preauth.*/\1 preauth silent deny=10 unlock_time=120/
  s/^(auth\s+\[default=die\]\s+pam_faillock.so)\s+authfail.*/\1 authfail deny=10 unlock_time=120/' "$root/etc/pam.d/system-auth"
(($(grep -c 'deny=10 unlock_time=120' "$root/etc/pam.d/system-auth") == 2)) || fail 'the settings for failed logins changed'
echo 'deny = 10' >>"$root/etc/security/faillock.conf"
sed -i 's/^hosts:.*/hosts: mymachines mdns_minimal [NOTFOUND=return] resolve [!UNAVAIL=return] files myhostname dns/' "$root/etc/nsswitch.conf"
grep -q '^hosts:.*mdns_minimal' "$root/etc/nsswitch.conf"

step 'live settings'
# They go to a folder of their own, which the start-up image lays over the
# system. surface-x2-install leaves that folder out.
live=$root/usr/lib/surface-x2/live
mkdir -p "$live/etc" "$live/usr/share/glib-2.0/schemas" "$live/home" "$work/before"
accounts=(passwd shadow group gshadow subuid subgid)
for name in "${accounts[@]}"; do
  [[ ! -f $root/etc/$name ]] || cp -a "$root/etc/$name" "$work/before/"
done
inside useradd -m -G wheel,video,audio,input,render -s /bin/bash live
inside passwd -d live >/dev/null
mv "$root/home/live" "$live/home/"
for name in "${accounts[@]}"; do
  [[ ! -f $root/etc/$name ]] || mv "$root/etc/$name" "$live/etc/"
  [[ ! -f $work/before/$name ]] || cp -a "$work/before/$name" "$root/etc/"
  rm -f "${root:?}/etc/$name-"
done
cp -rT --no-preserve=ownership "$here/overlay" "$live"
chmod 440 "$live/etc/sudoers.d/live"
mkdir "$work/boot/schemas"
find "$root/usr/share/glib-2.0/schemas" "$live/usr/share/glib-2.0/schemas" '(' -name '*.xml' -o -name '*.override' ')' \
  -exec cp -t "$work/boot/schemas" {} +
inside glib-compile-schemas --strict --targetdir=/usr/lib/surface-x2/live/usr/share/glib-2.0/schemas /boot/schemas
# Trying the live system must not set up the TPM, ask questions at the start or
# write a RAM disk when it is turned off.
for name in systemd-firstboot systemd-tpm2-setup systemd-tpm2-setup-early mkinitcpio-generate-shutdown-ramfs; do
  ln -s /dev/null "$live/etc/systemd/system/$name.service"
done
ln -s /dev/null "$live/etc/systemd/system/omarchy-shutdown-ramfs.timer"

step 'clean up'
# Build leftovers, the signing key made above, and Qualcomm firmware for other
# devices (over 500 MB).
cp "$work/pacman.conf" "$root/etc/pacman.conf"
rm -rf "${root:?}/etc/pacman.d/gnupg" "${root:?}/etc/pacman.d/hooks" "${root:?}/packages"
find "${root:?}/var/log" "${root:?}/var/lib/pacman/sync" -type f -delete
# The base system's own kernel files. Boot images are kept elsewhere.
find "${root:?}/boot" -mindepth 1 -delete
qcom=${root:?}/usr/lib/firmware/qcom
find "$qcom" -mindepth 1 ! -path "$qcom/gen80100*" ! -path "$qcom/vpu*" ! -path "$qcom/glymur" \
  ! -path "$qcom/glymur/microsoft*" ! -path "$qcom/glymur/surface-pro-12th-edition*" \
  ! -path "$qcom/glymur/GLYMUR-Microsoft-Surface*" -delete 2>/dev/null || :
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
