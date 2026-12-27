#!/usr/bin/env python3
"""Manage the files on a live USB stick. Works on Linux, macOS and Windows.

usage: usb-files.py verify  STICK            check every file against its checksum
       usb-files.py update  NEW STICK        add the version in NEW, keep the old ones
       usb-files.py menu    STICK [VERSION]  rewrite the boot menu, VERSION first
                                             (without it, the default stays)
       usb-files.py remove  STICK VERSION    delete one version, never the last one

STICK is the folder where the stick is mounted (E:\\ on Windows), and NEW is the
usb-files folder of a build. Only files under STICK are written. This never
formats, partitions or writes to a disk directly.

An update is copied under a temporary name and read back before the menu changes,
so a stick pulled out half-way still starts the version it had.
"""
import hashlib
import os
import re
import shutil
import sys

VERSION = re.compile(r"\d{8}(\.\d+)?-(oled|lcd)")
FILES = ("boot.sha256", "cmdline", "linux.efi", "packages.txt", "root.erofs")
LOADER = ("EFI", "BOOT", "BOOTAA64.EFI")
MARKERS = ("EFI/BOOT/BOOTAA64.EFI", "surface-x2")

MENU = """\
# Written by usb-files.py. Changes are lost at the next update.
set timeout=10
set default=0

# The device tree fits one tablet only, so nothing starts on another computer.
set supported=
smbios --type 1 --get-string 4 --set vendor
smbios --type 1 --get-string 25 --set sku
if [ "$vendor" = "Microsoft Corporation" ]; then
  if [ "$sku" = "Surface_Pro_13in_12th_Ed_Snapdragon_2076" ]; then set supported=1; fi
  if [ "$sku" = "Surface_Pro_for_Business_13in_12th_Ed_Snapdragon_2085" ]; then set supported=1; fi
fi

if [ -n "$supported" ]; then
"""
ENTRY = """\
menuentry "{title}" {{
  echo "Checking the boot image..."
  set whole=
  if [ -s /surface-x2/{version}/boot.sha256 ]; then
    if hashsum --hash=sha256 --check=/surface-x2/{version}/boot.sha256 --prefix=/surface-x2/{version}; then set whole=1; fi
  fi
  if [ "$whole" = "1" ]; then
    linux /surface-x2/{version}/linux.efi {cmdline}
  else
    echo "The boot image is damaged and was not started. Copy the files to the stick again."
    sleep 10
  fi
}}
"""
MENU_END = """\
else
  set timeout=-1
  menuentry "Not a Surface Pro 13-inch, 12th Edition: nothing will be started" { true }
fi
menuentry "Restart" { reboot }
menuentry "Turn off" { halt }
"""
# Nothing else: the screen's driver waits for the USB4 and USB-C ones, and the
# picture UEFI leaves behind goes black on the tablet.
SAFE = "nvme"


class Error(Exception):
    pass


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def stick_dir(path):
    if not os.path.isdir(path):
        raise Error(f"{path} is not a folder. Give the folder where the stick is mounted.")
    for marker in MARKERS:
        if not os.path.exists(os.path.join(path, marker)):
            raise Error(f"{path} does not look like a live stick: {marker} is missing")
    base = os.path.join(path, "surface-x2")
    if os.path.islink(base) or os.path.islink(path):
        raise Error("the stick's folder must not be a link")
    return base


def age(version):
    """20261224.2-oled -> (20261224, 2)"""
    day, _, number = version.split("-")[0].partition(".")
    return int(day), int(number or 0)


def versions(base):
    """Complete versions, newest first."""
    names = [n for n in os.listdir(base) if VERSION.fullmatch(n) and
             all(os.path.isfile(os.path.join(base, n, f)) for f in FILES + ("SHA256SUMS",))]
    return sorted(names, key=age, reverse=True)


def verify(folder):
    sums = {}
    with open(os.path.join(folder, "SHA256SUMS"), encoding="ascii") as f:
        for line in f:
            match = re.fullmatch(r"([0-9a-f]{64}) [ *]([a-z0-9.]+)\s*", line)
            if not match:
                raise Error(f"{folder}: SHA256SUMS is damaged")
            sums[match[2]] = match[1]
    if sorted(sums) != sorted(FILES):
        raise Error(f"{folder}: SHA256SUMS lists the wrong files")
    for name, want in sums.items():
        path = os.path.join(folder, name)
        if os.path.islink(path) or not os.path.isfile(path):
            raise Error(f"{path} is missing or not a file")
        if digest(path) != want:
            raise Error(f"{path} is damaged")
    # The menu checks the boot image with this file before it starts it.
    with open(os.path.join(folder, "boot.sha256"), encoding="ascii") as f:
        if f.read() != f"{sums['linux.efi']}  linux.efi\n":
            raise Error(f"{folder}: boot.sha256 does not match linux.efi")


def flush(path):
    """Push a file to the stick, and forget it so that the next read is a real one."""
    if os.path.isdir(path):
        if os.name == "posix":
            fd = os.open(path, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        return
    with open(path, "r+b") as f:
        os.fsync(f.fileno())
        if hasattr(os, "posix_fadvise"):
            os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)


def entries(base, version, newest):
    with open(os.path.join(base, version, "cmdline"), encoding="ascii") as f:
        cmdline = f.read().strip()
    if not re.fullmatch(r"[A-Za-z0-9 ._=,/-]+", cmdline):
        raise Error(f"{version}: unexpected characters in its command line")
    # Safe mode is the normal start without GNOME, and the internal SSD stays hidden.
    safe = " ".join([w for w in cmdline.split() if not w.startswith("module_blacklist=")] +
                    ["module_blacklist=" + SAFE, "systemd.unit=multi-user.target"])
    out = ENTRY.format(title=f"Arch Linux ARM {version}", version=version, cmdline=cmdline)
    out += ENTRY.format(title=f"Arch Linux ARM {version}, safe mode (text login, SSD hidden)", version=version, cmdline=safe)
    if newest:
        words = [w for w in safe.split() if not w.startswith(("loglevel=", "panic="))]
        words += ["ignore_loglevel", "earlycon=efifb"]
        out += ENTRY.format(title=f"Arch Linux ARM {version}, show every boot message", version=version,
                            cmdline=" ".join(words))
    return out


def current_default(base):
    try:
        with open(os.path.join(base, "grub.cfg"), encoding="ascii", errors="replace") as f:
            match = re.search(r"/surface-x2/(" + VERSION.pattern + r")/linux\.efi", f.read())
    except OSError:
        return None
    return match and match[1]


def menu_text(base, names):
    # If the default cannot be loaded, GRUB goes on to the next version.
    fallback = "set fallback=3\n" if len(names) > 1 else ""
    return MENU + fallback + "".join(entries(base, n, i == 0) for i, n in enumerate(names)) + MENU_END


def verify_start(stick, base):
    """The loader and the menu, which belong to no version."""
    try:
        with open(os.path.join(base, "loader.sha256"), encoding="ascii") as f:
            want = f.read().split()[0]
    except (OSError, ValueError, IndexError):
        raise Error("loader.sha256 is missing or damaged; copy the files again")
    if digest(os.path.join(stick, *LOADER)) != want:
        raise Error("BOOTAA64.EFI is damaged; copy the files again")
    names, first = versions(base), current_default(base)
    if first in names:
        names.remove(first)
        names.insert(0, first)
    with open(os.path.join(base, "grub.cfg"), encoding="ascii", errors="replace", newline="") as f:
        if f.read() != menu_text(base, names):
            raise Error("the menu does not match the versions on the stick; run the 'menu' command")


def write_menu(base, first=None, without=None):
    names = [n for n in versions(base) if n != without]
    if not first and current_default(base) in names:
        first = current_default(base)
    if first:
        if first not in names:
            raise Error(f"{first} is not a complete version on this stick")
        names.remove(first)
        names.insert(0, first)
    if not names:
        raise Error("the stick has no complete version")
    text = menu_text(base, names)
    new = os.path.join(base, "grub.cfg.new")
    if os.path.lexists(new):
        os.remove(new)  # left from an interrupted run
    with open(new, "x", encoding="ascii", newline="\n") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(new, os.path.join(base, "grub.cfg"))
    flush(base)
    print("menu: " + ", ".join(names))


def update(source, stick):
    base, new = stick_dir(stick), stick_dir(source)
    if os.path.realpath(base) == os.path.realpath(new):
        raise Error("NEW and STICK are the same folder")
    names = versions(new)
    if len(names) != 1:
        raise Error(f"{source} should hold one version, found {len(names)}")
    version = names[0]
    print(f"checking {version}")
    verify(os.path.join(new, version))
    target = os.path.join(base, version)
    if os.path.exists(target):
        raise Error(f"{version} is already on the stick; remove it first to copy it again")
    old = versions(base)
    if old and old[0].split("-")[1] != version.split("-")[1]:
        raise Error(f"the stick has {old[0]}, for another panel than {version}")
    if old and age(version) < max(map(age, old)):
        raise Error(f"{version} is older than {max(old, key=age)} on the stick. Are the two folders swapped? NEW comes first")
    need = sum(os.path.getsize(os.path.join(new, version, f)) for f in FILES) + (32 << 20)
    if shutil.disk_usage(base).free < need:
        raise Error(f"not enough space on the stick: {need >> 20} MiB needed")
    partial = target + ".partial"
    if os.path.lexists(partial):
        raise Error(f"{partial} is left from an interrupted update; delete that folder and run this again")
    os.mkdir(partial)
    try:
        for name in FILES + ("SHA256SUMS",):
            print(f"copying {name}")
            shutil.copyfile(os.path.join(new, version, name), os.path.join(partial, name))
            flush(os.path.join(partial, name))
        verify(partial)
    except BaseException:
        for name in FILES + ("SHA256SUMS",):
            if os.path.exists(os.path.join(partial, name)):
                os.remove(os.path.join(partial, name))
        os.rmdir(partial)
        raise
    os.rename(partial, target)
    try:
        write_menu(base, version)
    except (Error, OSError) as e:
        raise Error(f"{version} is on the stick, but the menu still starts the old one ({e}). "
                    f"Run: usb-files.py menu STICK {version}")
    if digest(os.path.join(source, *LOADER)) != digest(os.path.join(stick, *LOADER)):
        print("Note: the stick keeps its own EFI/BOOT/BOOTAA64.EFI; the new files have another one. To replace it too,\n"
              "copy EFI/BOOT/BOOTAA64.EFI and surface-x2/loader.sha256 by hand, then run 'verify'.")
    print(f"{version} starts by default. Older versions stay in the menu.")
    print("Eject the stick, plug it in again and run 'verify' before you rely on it.")


def remove(stick, version):
    base = stick_dir(stick)
    names = versions(base)
    if version not in names:
        raise Error(f"{version} is not on the stick")
    if len(names) == 1:
        raise Error(f"{version} is the only version; the stick could not start without it")
    folder = os.path.join(base, version)
    extra = set(os.listdir(folder)) - set(FILES) - {"SHA256SUMS"}
    if extra or os.path.islink(folder):
        raise Error(f"{folder} holds other files: {', '.join(sorted(extra))}")
    names.remove(version)
    for name in names:
        try:
            verify(os.path.join(base, name))
            break
        except (Error, OSError) as e:
            print(e, file=sys.stderr)
    else:
        raise Error(f"no other version on the stick is intact; {version} stays")
    # The menu first: it must never point at files that are gone.
    write_menu(base, name if current_default(base) == version else None, without=version)
    os.rename(folder, folder + ".partial")
    for name in FILES + ("SHA256SUMS",):
        os.remove(os.path.join(folder + ".partial", name))
    os.rmdir(folder + ".partial")


def main(argv):
    try:
        if len(argv) == 2 and argv[0] == "verify":
            base = stick_dir(argv[1])
            names = versions(base)
            if not names:
                raise Error("the stick has no complete version")
            for name in names:
                verify(os.path.join(base, name))
                print(f"ok {name}")
            verify_start(argv[1], base)
            print("ok loader and menu")
        elif len(argv) == 3 and argv[0] == "update":
            update(argv[1], argv[2])
        elif len(argv) in (2, 3) and argv[0] == "menu":
            write_menu(stick_dir(argv[1]), *argv[2:])
        elif len(argv) == 3 and argv[0] == "remove":
            remove(argv[1], argv[2])
        else:
            sys.exit(__doc__)
    except (Error, OSError) as e:
        sys.exit(f"usb-files: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
