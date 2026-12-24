#!/usr/bin/env python3
"""Copy the files named in firmware.list out of the unpacked vendor downloads.

usage: extract.py MSI_DIR ADRENO_DIR OUTPUT_DIR

Every file must match its pinned SHA-256. Anything missing, changed or
ambiguous stops the build. The downloads also hold UEFI, SSD, keyboard and
dock firmware updaters: those are never read.
"""
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MCU_MEMORY = 0x100000


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_list(path):
    for line in open(path):
        line = line.split("#", 1)[0].split()
        if not line:
            continue
        sha, target, source = line
        if len(sha) != 64 or target.startswith("/") or ".." in target.split("/"):
            sys.exit(f"bad firmware.list entry: {target}")
        yield sha, target, source


def is_load_image(data, start, size):
    """True if the range is a run of (address, word count, words) records that
    begins at address 0, the format of the USB4 router's firmware."""
    pos, end, loaded = start, start + size, 0
    while pos < end:
        if end - pos < 8:
            return False
        address, count = struct.unpack_from("<II", data, pos)
        if (pos == start and address) or not count or address % 4:
            return False
        if address < loaded or address + 4 * count > MCU_MEMORY:
            return False
        loaded = address + 4 * count
        pos += 8 + 4 * count
    return pos == end


def carve(data, size, sha):
    for start in range(0, len(data) - size + 1, 4):
        if data[start:start + 4] == b"\0\0\0\0" and is_load_image(data, start, size):
            if digest(data[start:start + size]) == sha:
                return data[start:start + size]
    return None


def find(directory, name):
    hits = [os.path.join(d, f) for d, _, files in os.walk(directory)
            for f in files if f.replace("\\", "/").rsplit("/", 1)[-1] == name]
    if len(hits) != 1:
        sys.exit(f"expected one {name} in {directory}, found {len(hits)}")
    return hits[0]


def main(msi, adreno, out):
    for sha, target, source in read_list(os.path.join(HERE, "firmware.list")):
        kind, arg = source.split(":", 1)
        if kind == "msi":
            data = open(os.path.join(msi, "SurfaceUpdate", arg), "rb").read()
        elif kind == "adreno":
            data = open(find(adreno, arg), "rb").read()
        elif kind == "usb4":
            driver = open(os.path.join(msi, "SurfaceUpdate/qcusb4filter8480/QcUsb4Filter8480.sys"), "rb").read()
            data = carve(driver, int(arg), sha)
            if data is None:
                sys.exit(f"{target}: tested image not found in the USB4 driver")
        else:
            sys.exit(f"unknown source {source}")
        if digest(data) != sha:
            sys.exit(f"{target}: SHA-256 differs from the pinned one")
        path = os.path.join(out, target)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        print(f"ok {target}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
