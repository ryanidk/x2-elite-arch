#!/usr/bin/env python3
"""Derive our kernel config from Omarchy's config.aarch64.

usage: make-config.py INPUT_CONFIG OUTPUT_CONFIG
       make-config.py --check INPUT_CONFIG FINAL_CONFIG

Omarchy's file is used whole, with only the settings in config.policy changed.
The caller must run `make olddefconfig` and then --check, which fails if a policy
setting did not take or if anything else that Omarchy has on was lost.
"""
import os
import re
import sys

POLICY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.policy")
# These say what the compiler and the other build tools can do, not what the kernel does.
TOOLS = re.compile(r"CONFIG_(GCC_VERSION|(CC|RUSTC|AS|LD|TOOLS|OPENSSL)_|RUST_IS_|PAHOLE_)")


def read_policy():
    """({setting: value}, {settings that may be lost})"""
    want, may_go = {}, set()
    for n, line in enumerate(open(POLICY), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("may-go "):
            may_go.update("CONFIG_" + s for s in line.split()[1:])
            continue
        m = re.fullmatch(r"(CONFIG_\w+)=(.+)", line)
        if not m or m[1] in want:
            sys.exit(f"config.policy:{n}: bad or duplicate entry")
        want[m[1]] = m[2]
    return want, may_go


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


def main():
    policy, may_go = read_policy()
    if sys.argv[1] == "--check":
        theirs, got = read_config(sys.argv[2]), read_config(sys.argv[3])
        bad = [f"{k}: want {v}, got {got.get(k, 'n')}" for k, v in policy.items() if got.get(k, "n") != v]
        bad += [f"{k}: Omarchy has {v}, got {got.get(k, 'n')}" for k, v in theirs.items()
                if got.get(k, "n") != v and v != "n" and (v, got.get(k)) != ("m", "y")
                and k not in policy and k not in may_go and not TOOLS.match(k)]
        if bad:
            sys.exit("config policy violated:\n  " + "\n  ".join(bad))
        print(f"config policy holds ({len(policy)} settings), nothing else of Omarchy's is missing")
        return
    src, dst = sys.argv[1:]
    values = read_config(src)
    values.update(policy)
    with open(dst, "w") as out:
        for sym, val in values.items():
            out.write(f"# {sym} is not set\n" if val == "n" else f"{sym}={val}\n")
    print(f"changed {len(policy)} settings")


main()
