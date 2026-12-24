#!/usr/bin/env python3
"""Inspect built files. Nothing is started, mounted or changed.

usage: inspect-build.py kernel PACKAGE_DIR     an unpacked linux-surface-x2 package
       inspect-build.py image  OUT_DIR PANEL   the output of build-image.sh

Needs dtc (fdtget, fdtdump), modinfo, fsck.erofs, ukify and lsinitcpio's tools.
"""
import glob
import hashlib
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.dont_write_bytecode = True
failed = []


def check(name, good, detail=""):
    print(("ok   " if good else "FAIL ") + name + (f": {detail}" if detail and not good else ""))
    if not good:
        failed.append(name)


def run(*args, **kw):
    return subprocess.run(args, capture_output=True, text=True, errors="replace", **kw).stdout


class Tree:
    """A device tree as {path: {property: raw text}}, read through dtc."""

    def __init__(self, path):
        text = run("dtc", "-q", "-s", "-I", "dtb", "-O", "dts", path)
        self.nodes, stack = {}, []
        for line in text.splitlines():
            line = line.strip()
            if line.endswith("{"):
                stack.append(line[:-1].strip().rsplit(": ", 1)[-1])
                self.nodes["/" + "/".join(stack[1:])] = {}
            elif line == "};":
                stack.pop()
            elif stack and line.endswith(";"):
                key, _, value = line[:-1].partition(" = ")
                self.nodes["/" + "/".join(stack[1:])][key] = value
        assert self.nodes, path

    def enabled(self, path):
        while path:
            if self.nodes[path].get("status", '"okay"') not in ('"okay"', '"ok"'):
                return False
            path = path.rsplit("/", 1)[0]
        return True

    def compatible(self, path):
        return re.findall(r'"([^"]*)"', self.nodes[path].get("compatible", "").replace("\\0", '", "'))

    def find(self, compatible, on=True):
        return [p for p in self.nodes if compatible in self.compatible(p) and self.enabled(p) == on]


# Enabled devices without a driver in this kernel, and why that is fine.
NO_DRIVER = {
    "simple-bus", "simple-mfd", "arm,armv8", "arm,psci-1.0", "arm,armv8-timer", "arm,cortex-a", "fixed-clock",
    "qcom,oryon-2-3", "cache", "arm,idle-state", "domain-idle-state", "operating-points-v2", "qcom,cmd-db",
    "shared-dma-pool", "operating-points-v2-adreno", "operating-points-v2-qcom-cpu",
}


def trees(folder, builtin_aliases, module_aliases, declared):
    names = sorted(os.path.basename(p)[:-4] for p in glob.glob(folder + "/*.dtb"))
    want = sorted(f"surface-pro-12-{p}{v}" for p in ("oled", "lcd") for v in ("", "-live", "-speakers"))
    check("device trees: the six expected ones", names == want, str(names))
    for name in names:
        t = Tree(f"{folder}/{name}.dtb")
        root = t.compatible("/")
        lcd = "microsoft,surface-pro-12th-edition-lcd" in root
        check(f"{name}: right board and panel",
              "qcom,mahua" in root and "microsoft,surface-pro-12th-edition" in root and lcd == ("lcd" in name), str(root))
        speakers = name.endswith("-speakers")
        amps = t.find("sdw20217020400")
        check(f"{name}: speaker amplifiers {'on' if speakers else 'off'}", bool(amps) == speakers, str(amps))
        links = [p for p in t.nodes if p.endswith("/wsa-dai-link") and t.enabled(p)]
        check(f"{name}: speaker link {'on' if speakers else 'off'}", bool(links) == speakers)
        ssd = [p for p in t.nodes if re.search(r"/pci(e)?@[0-9a-f]+$", p) and t.enabled(p)]
        live = name.endswith("-live")
        nvme = [p for p in ssd if p.endswith("pci@1b40000")] or [p for p in ssd if "1b40000" in p]
        check(f"{name}: internal SSD {'hidden' if live else 'present'}", bool(nvme) != live, str(ssd))
        check(f"{name}: no TPM or secure storage path", not any(
            t.enabled(p) and re.search(r"spss|ftpm|tpm", p + " ".join(t.compatible(p))) for p in t.nodes))
        trips = [p for p in t.nodes if re.search(r"/thermal-zones/cpu[^/]*/trips/", p) and t.nodes[p].get("type") == '"passive"']
        maps = [p for p in t.nodes if re.search(r"/thermal-zones/cpu[^/]*/cooling-maps/", p)]
        check(f"{name}: 24 CPU sensors slow the CPU down", len(trips) == 24 and len(maps) == 24, f"{len(trips)}/{len(maps)}")
        crit = [p for p in t.nodes if p.count("/") == 2 and p.startswith("/thermal-zones/") and not any(
            t.nodes[q].get("type") in ('"critical"', '"hot"') for q in t.nodes if q.startswith(p + "/trips/"))]
        check(f"{name}: every sensor has a shutdown limit", not crit, str(crit))
        missing = {}
        for path in t.nodes:
            names_ = t.compatible(path)
            if not names_ or path == "/" or not t.enabled(path):
                continue
            if any(c in NO_DRIVER or f"C{c}" in module_aliases or f"C{c}" in builtin_aliases or c in declared for c in names_):
                continue
            missing[names_[0]] = path
        check(f"{name}: every enabled device has a driver", not missing, "; ".join(f"{c} ({p})" for c, p in sorted(missing.items())))


def kernel(package):
    base = glob.glob(package + "/usr/lib/modules/*")
    check("kernel: one release", len(base) == 1, str(base))
    base = base[0]
    with open(base + "/vmlinuz", "rb") as f:
        image = f.read()
    check("kernel: arm64 image", image[56:60] == b"ARM\x64")
    check("kernel: starts from UEFI", image[:2] == b"MZ")
    with open(base + "/config") as f:
        config = f.read()
    r = subprocess.run([sys.executable, "-I", f"{REPO}/packages/linux-surface-x2/make-config.py", "--check", base + "/config"],
                       capture_output=True, text=True)
    check("kernel: configuration policy", r.returncode == 0, r.stdout + r.stderr)
    check("kernel: no Omarchy module key", b"Omarchy" not in image)
    modules = [m for m in glob.glob(base + "/kernel/**/*.ko*", recursive=True)]
    names = {os.path.basename(m).split(".ko")[0].replace("-", "_") for m in modules}
    print(f"     {len(modules)} modules")
    for bad in ("spss_nvm", "qcom_spss_nvm", "tpm_qcom_spss", "tpm_qcom_ftpm", "surface_aggregator_cdev", "spidev", "mtd", "efi_pstore"):
        check(f"kernel: no {bad}", bad not in names)
    aliases = set()
    for m in modules:
        for line in run("modinfo", "-F", "alias", m).splitlines():
            if line.startswith("of:"):
                aliases.add("C" + line.split("C", 1)[1].rstrip("*").split("C")[0])
    builtin = set()
    with open(base + "/modules.builtin.modinfo", "rb") as f:
        for item in f.read().split(b"\0"):
            m = re.search(rb"\.alias=of:N\*T\*C([^*]+)", item)
            if m:
                builtin.add("C" + m[1].decode().split("C")[0])
    # Early drivers (clocks, interrupt controllers) have no alias, but their
    # compatible strings are in the kernel image.
    strings = {s.decode() for s in re.findall(rb"[a-z0-9][a-z0-9.+_-]*,[a-zA-Z0-9.,+_-]{2,}", image)}
    trees(base + "/dtb", builtin, aliases, strings)
    check("kernel: EROFS, overlay, FAT and loop are built in", all(
        f"CONFIG_{o}=y\n" in config for o in ("EROFS_FS", "OVERLAY_FS", "VFAT_FS", "BLK_DEV_LOOP")))


def pe_sections(path):
    with open(path, "rb") as f:
        data = f.read()
    at = int.from_bytes(data[60:64], "little")
    count, size = int.from_bytes(data[at + 6:at + 8], "little"), int.from_bytes(data[at + 20:at + 22], "little")
    out = {"machine": data[at + 4:at + 6]}
    for i in range(count):
        s = data[at + 24 + size + 40 * i:][:40]
        length, offset = int.from_bytes(s[8:12], "little"), int.from_bytes(s[20:24], "little")
        out[s[:8].rstrip(b"\0").decode()] = data[offset:offset + length]
    return out


def image(out, panel):
    stick = out + "/usb-files"
    versions = [os.path.basename(p) for p in glob.glob(stick + "/surface-x2/*-*")]
    check("image: one version", len(versions) == 1, str(versions))
    files = f"{stick}/surface-x2/{versions[0]}"
    r = subprocess.run([sys.executable, "-I", f"{REPO}/tools/usb-files.py", "verify", stick], capture_output=True, text=True)
    check("image: checksums", r.returncode == 0, r.stderr)
    top = sorted(os.path.relpath(os.path.join(d, f), stick) for d, _, fs in os.walk(stick) for f in fs)
    check("image: only the expected files on the stick", top == sorted(
        ["EFI/BOOT/BOOTAA64.EFI", "surface-x2/grub.cfg"] +
        [f"surface-x2/{versions[0]}/{f}" for f in ("SHA256SUMS", "cmdline", "linux.efi", "packages.txt", "root.erofs")]), str(top))
    with open(stick + "/EFI/BOOT/BOOTAA64.EFI", "rb") as f:
        check("image: loader is arm64", b"\x64\xaa" in f.read(512))

    uki = pe_sections(files + "/linux.efi")
    check("image: boot image is arm64", uki["machine"] == b"\x64\xaa")
    cmdline = uki[".cmdline"].rstrip(b"\0\n ").decode()
    with open(files + "/cmdline") as f:
        check("image: menu uses the built-in command line", f.read().strip() == cmdline, cmdline)
    for want in ("module_blacklist=nvme", "qcom_scm.qseecom=roefivars", "systemd.gpt_auto=0", "clk_ignore_unused", "pd_ignore_unused"):
        check(f"image: command line has {want}", want in cmdline.split())
    with tempfile.TemporaryDirectory() as tmp:
        with open(tmp + "/tree.dtb", "wb") as f:
            f.write(uki[".dtb"])
        root = tmp + "/root"
        run("fsck.erofs", f"--extract={root}", files + "/root.erofs")
        release = os.listdir(root + "/usr/lib/modules")
        check("image: one kernel", len(release) == 1, str(release))
        check("image: boot image and root have the same kernel", uki[".uname"].rstrip(b"\0").decode() == release[0])
        with open(f"{root}/usr/lib/modules/{release[0]}/dtb/surface-pro-12-{panel}-live.dtb", "rb") as f:
            check(f"image: device tree is {panel}-live from the same build", uki[".dtb"].rstrip(b"\0") == f.read().rstrip(b"\0"))
        with open(f"{root}/usr/lib/modules/{release[0]}/vmlinuz", "rb") as f:
            check("image: kernel is from the same build", uki[".linux"].rstrip(b"\0") == f.read().rstrip(b"\0"))
        nvme = [p for p in glob.glob(root + "/usr/lib/modules/**/nvme*.ko*", recursive=True)]
        check("image: no NVMe driver", not nvme, str(nvme))
        have = set(os.listdir(root + "/usr/bin"))
        for tool in ("efibootmgr", "fwupdmgr", "sshd", "arch-chroot", "ntfsresize", "parted", "tpm2_clear", "udisksctl", "cryptsetup"):
            check(f"image: no {tool}", tool not in have)
        shadow = open(root + "/etc/shadow").read()
        users = {l.split(":")[0]: l.split(":")[1] for l in shadow.splitlines()}
        check("image: no alarm user", "alarm" not in users)
        check("image: root is locked", users["root"].startswith("!"))
        check("image: only 'live' can log in", [u for u, p in users.items() if not p.startswith(("!", "*"))] == ["live"])
        check("image: no disks in fstab", not open(root + "/etc/fstab").read().strip())
        check("image: no machine ID, SSH or package signing keys", not open(root + "/etc/machine-id").read() and
              not glob.glob(root + "/etc/ssh/ssh_host_*") and not os.path.exists(root + "/etc/pacman.d/gnupg"))
        units = {os.path.basename(p) for p in glob.glob(root + "/etc/systemd/system/*.wants/*")}
        check("image: processor, network and Bluetooth services on", {
            "surface-x2-dsp.service", "NetworkManager.service", "bluetooth.service"} <= units, str(units))
        fw = root + "/usr/lib/firmware/"
        t = Tree(tmp + "/tree.dtb")
        named = {f for p in t.nodes if t.enabled(p) for f in re.findall(r'[^"\\]+', t.nodes[p].get("firmware-name", "").replace("\\0", '"')) if "/" in f}
        gone = sorted(f for f in named if not glob.glob(fw + f + "*") and "soccp" not in f)
        check("image: every firmware file the tree names", not gone, str(gone))
        for f in ("ath12k/WCN7850/hw2.0/board.bin", "ath12k/WCN7850/hw2.0/amss.bin", "ath12k/WCN7850/hw2.0/m3.bin",
                  "qcom/gen80100_sqe.fw", "qcom/gen80100_gmu.bin", "qcom/glymur/GLYMUR-Microsoft-Surface-Laptop-8-tplg.bin"):
            check(f"image: {f}", bool(glob.glob(fw + f + "*")))
        check("image: Bluetooth firmware", bool(glob.glob(fw + "qca/hmt*")))
        with open(tmp + "/initrd", "wb") as f:
            f.write(uki[".initrd"])
        listing = run("lsinitcpio", tmp + "/initrd") if not os.system("command -v lsinitcpio >/dev/null") else \
            run("sh", "-c", f"bsdtar -tf {tmp}/initrd")
        for want in ("etc/surface-x2-live", "hooks/surface-x2-live", "usb-storage.ko", "dwc3-qcom.ko", "surface_hid.ko",
                     "qcom_tsens.ko", "msm.ko", "gen80100_sqe.fw", "usb4-router-legacy.bin"):
            check(f"image: initramfs has {want}", want in listing)
        check("image: initramfs has no NVMe driver", "nvme" not in listing.replace("nvmem", ""))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "kernel":
        kernel(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "image":
        image(sys.argv[2].rstrip("/"), sys.argv[3])
    else:
        sys.exit(__doc__)
    print(f"{len(failed)} failed")
    sys.exit(bool(failed))
