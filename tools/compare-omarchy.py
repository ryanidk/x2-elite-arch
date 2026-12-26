#!/usr/bin/env python3
"""Check manifests/omarchy.tsv against Omarchy's source: nothing may be missing from it.

usage: compare-omarchy.py OMARCHY_CLONE [REVISION]

Without REVISION: the one the list was made from. With a newer one, it prints
what Omarchy added, changed or removed since, as work for an update. Only reads.
"""
import hashlib
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDERS = ("bin", "config", "etc", "install/config", "install/hardware", "install/login", "install/post-install", "install/user",
           *(f"default/{d}" for d in ("alsa audio boot camera chromium environment.d firefox fontconfig gpg initcpio "
                                          "libalpm limine pacman polkit snapper systemd udev v4l2-relayd wireplumber xdg-terminal-exec").split()))
PACKAGES = ("omarchy-base", "omarchy-aarch64", "omarchy-aarch64-qualcomm")


def read_list():
    """(revision, [(what, hash, name, note)])"""
    with open(f"{REPO}/manifests/omarchy.tsv") as f:
        lines = f.read().splitlines()
    return re.search(r"Omarchy (\w+)", lines[0])[1], [tuple(l.split("\t")) for l in lines if not l.startswith("#")]


def main():
    clone, (revision, rows) = sys.argv[1], read_list()
    revision = sys.argv[2] if len(sys.argv) > 2 else revision

    def git(*args):
        return subprocess.run(("git", "-C", clone, *args), check=True, capture_output=True).stdout
    known = {name: digest for _, digest, name, _ in rows if digest != "-"}
    there = {}
    for path in git("ls-tree", "-r", "--name-only", revision, "--", *FOLDERS).decode().splitlines():
        there[path] = hashlib.sha256(git("show", f"{revision}:{path}")).hexdigest()[:16]
    listed = {name for _, digest, name, _ in rows if digest == "-"}
    packages = {l.strip() for p in PACKAGES for l in git("show", f"{revision}:install/{p}.packages").decode().splitlines()
                if l.strip() and not l.startswith("#")}
    out = [f"new: {p}" for p in sorted(there.keys() - known.keys())] + [f"gone: {p}" for p in sorted(known.keys() - there.keys())] + \
          [f"changed: {p}" for p in sorted(p for p in there.keys() & known.keys() if there[p] != known[p])] + \
          [f"new package: {p}" for p in sorted(packages - listed)]
    print("\n".join(out) or f"every one of {len(there)} files and {len(packages)} packages of {revision} is in the list")
    sys.exit(bool(out))


if __name__ == "__main__":
    main()
