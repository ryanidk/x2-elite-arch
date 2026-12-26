#!/bin/bash
# Build packages inside an Arch Linux ARM system, with Arch's own compiler. On
# another architecture everything in it is emulated, which is slow but needs no
# special recipe: Omarchy's build unchanged.
#
# usage: build-arm.sh --sources DIR --out DIR --work DIR [--cache DIR]
#                     [--rootfs TARBALL] [--skip-tests NAME]... PACKAGE_FOLDER...
#
# --skip-tests: do not run this package's own tests, for those that use D-Bus.
# proot only pretends that they run as a normal user. D-Bus asks the kernel, sees
# root, and closes the connection, so each test waits until its time is up.
#
# Download the sources first (make fetch): makepkg checks their signatures
# there, and here their SHA-256. Needs root; use a container or a virtual
# machine. Every build gets a new directory under --work; old ones are left to you.
set -euo pipefail
me=build-arm
top=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=image/arm-root.sh
. "$top/image/arm-root.sh"

sources='' out='' work='' rootfs='' cache='' recipes=() skip=()
while (($#)); do
  case $1 in
    --sources | --out | --work | --rootfs | --cache)
      (($# >= 2)) || fail "$1 needs a value"
      printf -v "${1#--}" '%s' "$2"; shift 2 ;;
    --skip-tests) (($# >= 2)) || fail "$1 needs a value"; skip+=("$2"); shift 2 ;;
    -*) fail "unknown option $1" ;;
    *) recipes+=("$1"); shift ;;
  esac
done
((${#recipes[@]})) || fail 'name at least one package folder'
for recipe in "${recipes[@]}"; do [[ -f $recipe/PKGBUILD ]] || fail "$recipe has no PKGBUILD"; done
[[ -d $sources ]] || fail '--sources must be a directory; run "make fetch" first'
cache=${cache:-${work:+$work/cache}}
for dir in "$work" "$out" "$cache"; do check_folder "$dir"; done
check_computer git
find_proot
mkdir -p "$work" "$out" "$cache"
sources=$(realpath "$sources") out=$(realpath "$out") cache=$(realpath "$cache")
work=$(mktemp -d "$(realpath "$work")/arm.XXXXXX")

step 'Arch Linux ARM base system'
make_root
inside pacman -Rns --noconfirm linux-aarch64 >/dev/null
# Nothing here starts, so no package needs to set anything up.
mkdir -p "$root/etc/pacman.d/hooks"
for hook in "$root"/usr/share/libalpm/hooks/*.hook; do ln -sf /dev/null "$root/etc/pacman.d/hooks/${hook##*/}"; done
inside useradd -M -d /build builder
mkdir -p "$work/build"
cat >"$root/etc/makepkg.conf.d/surface-x2.conf" <<CONF
SRCDEST=/build/sources BUILDDIR=/build/work PKGDEST=/build/packages
PKGEXT=.pkg.tar.zst
MAKEFLAGS=-j${JOBS:-$(nproc)} NINJAFLAGS=-j${JOBS:-$(nproc)}
PACKAGER='surface-x2 local build'
OPTIONS+=(!debug)
CONF
# The git sources belong to whoever downloaded them, which git distrusts.
mkdir -p "$root/etc/makepkg.d"
printf '[safe]\n\tdirectory = *\n' >"$root/etc/makepkg.d/gitconfig"
binds=(-b "$work/build:/build")

step 'tools and libraries'
needed=(base-devel)
for recipe in "${recipes[@]}"; do
  name=$(basename "$(realpath "$recipe")")
  cp -r "$recipe" "$work/build/$name"
  mapfile -t -O "${#needed[@]}" needed < <(
    # shellcheck source=/dev/null
    . "$recipe/PKGBUILD"
    # Those made here are not in Arch's repositories.
    # shellcheck disable=SC2154
    printf '%s\n' "${depends[@]}" "${makedepends[@]}" "${checkdepends[@]}")
done
mkdir -p "$work/build/packages" "$work/build/work" "$work/build/sources"
inside pacman -Syu --noconfirm --needed "${needed[@]}" >"$work/pacman.log" 2>&1 ||
  { tail -20 "$work/pacman.log" >&2; fail 'could not install the build tools'; }

user=$(inside id -u builder)
chown -R "$user:$user" "$work/build"
for recipe in "${recipes[@]}"; do
  name=$(basename "$(realpath "$recipe")")
  step "$name"
  # makepkg refuses to run as root.
  binds=(-b "$work/build:/build" -b "$sources:/build/sources" -i "$user:$user")
  extra=(HOME=/build USER=builder)
  check=()
  if [[ " ${skip[*]} " == *" $name "* ]]; then check=(--nocheck); echo "tests of $name: NOT RUN (they need D-Bus)"; fi
  # --holdver: use the git sources as they were downloaded.
  # shellcheck disable=SC2016
  inside bash -c 'cd "/build/$1" && exec makepkg --noconfirm --skippgpcheck --holdver -d -f "${@:2}"' - "$name" "${check[@]}" ||
    fail "$name did not build; look in $work/build/work"
  cp --no-preserve=ownership "$work/build/packages/"*.pkg.tar.zst "$out/"
done
ls -l "$out"
