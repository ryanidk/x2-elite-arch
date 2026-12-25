#!/usr/bin/env python3
"""Derive our kernel config from Omarchy's config.aarch64.

usage: make-config.py KERNEL_TREE INPUT_CONFIG OUTPUT_CONFIG

Drops drivers for hardware this tablet cannot have (by the Kconfig file that
defines them), then applies the explicit settings in config.policy. The caller
must run `make olddefconfig` and then `make-config.py --check CONFIG`.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
POLICY = os.path.join(HERE, "config.policy")
TRIM = os.path.join(HERE, "config.trim")


def read_policy():
    want = {}
    for n, line in enumerate(open(POLICY), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        m = re.fullmatch(r"(CONFIG_\w+)=(.+)", line)
        if not m or m[1] in want:
            sys.exit(f"config.policy:{n}: bad or duplicate entry")
        want[m[1]] = m[2]
    return want


def read_trim():
    drop, keep = [], set()
    for line in open(TRIM):
        line = line.split("#", 1)[0].strip()
        if line.startswith("keep "):
            for s in line.split()[1:]:
                keep.add(s if s.endswith("/") else "CONFIG_" + s)
        elif line:
            drop.append(line)
    return drop, keep


def read_config(path):
    values = {}
    for line in open(path):
        m = re.match(r"(CONFIG_\w+)=(.*)", line)
        if m:
            values[m[1]] = m[2]
        m = re.match(r"# (CONFIG_\w+) is not set", line)
        if m:
            values[m[1]] = "n"
    return values


def defining_dirs(tree):
    where = {}
    for root, dirs, files in os.walk(tree):
        if root == tree:
            dirs[:] = [d for d in dirs if d not in ("Documentation", "tools", "scripts")]
        if os.path.basename(root) == "arch":
            dirs[:] = ["arm64"]
        for f in files:
            if not f.startswith("Kconfig") or f.endswith((".orig", ".rej")):
                continue
            path = os.path.join(root, f)
            rel = os.path.relpath(path, tree)
            for line in open(path, errors="replace"):
                m = re.match(r"\s*(?:menu)?config\s+(\w+)\s*$", line)
                if m:
                    where.setdefault("CONFIG_" + m[1], set()).add(rel)
    return where


def main():
    policy = read_policy()
    if sys.argv[1] == "--check":
        got = read_config(sys.argv[2])
        bad = [f"{k}: want {v}, got {got.get(k, 'n')}" for k, v in policy.items() if got.get(k, "n") != v]
        if bad:
            sys.exit("config policy violated:\n  " + "\n  ".join(bad))
        print(f"config policy holds ({len(policy)} settings)")
        return
    tree, src, dst = sys.argv[1:4]
    drop, keep = read_trim()
    keep_dirs = tuple(k for k in keep if k.endswith("/"))
    where = defining_dirs(tree)
    values = read_config(src)
    dropped = 0
    for sym, val in list(values.items()):
        if val not in ("y", "m") or sym in keep or sym in policy:
            continue
        files = where.get(sym, ())
        if any(f.startswith(keep_dirs) for f in files):
            continue
        if files and all(any(f.startswith(d) for d in drop) for f in files):
            values[sym] = "n"
            dropped += 1
    values.update(policy)
    with open(dst, "w") as out:
        for sym, val in values.items():
            out.write(f"# {sym} is not set\n" if val == "n" else f"{sym}={val}\n")
    print(f"dropped {dropped} symbols, set {len(policy)}")


main()
