#!/usr/bin/env python3
"""Inspect built files. Nothing is started, mounted or changed.

usage: inspect-build.py kernel PACKAGE_DIR     an unpacked linux-surface-x2 package
       inspect-build.py image  OUT_DIR PANEL   the output of build-image.sh

Needs dtc (fdtget, fdtdump), modinfo, fsck.erofs, ukify and lsinitcpio's tools.
"""
import concurrent.futures
import glob
import hashlib
import os
import re
import subprocess
import sys
import tempfile

from common import SETTINGS_OFF, SETTINGS_ON

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.dont_write_bytecode = True
failed = []


def check(name, good, detail=""):
    print(("ok   " if good else "FAIL ") + name + (f": {detail}" if detail and not good else ""))
    if not good:
        failed.append(name)


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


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

    def cells(self, path, key):
        return [int(c, 0) for c in re.findall(r"0x[0-9a-f]+", self.nodes[path].get(key, ""))]

    def number(self, path, key):
        return (self.cells(path, key) or [None])[0]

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
    "shared-dma-pool", "operating-points-v2-adreno", "operating-points-v2-qcom-cpu", "qcom,oryon-2-1", "qcom,oryon-2-2",
    # Read by other drivers through their node, not driven themselves.
    "mmio-sram", "qcom,glymur-imem", "qcom,pil-reloc-info", "usb-c-connector",
    # Hardware tracing for debuggers.
    "arm,coresight-dummy-sink", "qcom,coresight-itnoc", "qcom,coresight-static-tpdm", "qcom,glymur-ctcu",
}


def trees(folder, builtin_aliases, module_aliases, declared, soundwire=()):
    names = sorted(os.path.basename(p)[:-4] for p in glob.glob(folder + "/*.dtb"))
    want = sorted(f"surface-pro-12-{p}{v}" for p in ("oled", "lcd") for v in ("", "-live"))
    check("device trees: the four expected ones", names == want, str(names))
    for name in names:
        t = Tree(f"{folder}/{name}.dtb")
        root = t.compatible("/")
        lcd = "microsoft,surface-pro-12th-edition-lcd" in root
        check(f"{name}: right board and panel",
              "qcom,mahua" in root and "microsoft,surface-pro-12th-edition" in root and lcd == ("lcd" in name), str(root))
        amps = t.find("sdw20217020400")
        links = [p for p in t.nodes if p.endswith("/wsa-dai-link") and t.enabled(p)]
        check(f"{name}: two speaker amplifiers and their link", len(amps) == 2 and len(links) == 1, str(amps + links))
        heap = [p for p in t.nodes if p.endswith("/adsp-rpc-remote-heap")]
        check(f"{name}: Linux keeps out of the audio processor's memory", len(heap) == 1 and "no-map" in t.nodes[heap[0]] and
              "reusable" not in t.nodes[heap[0]], str(heap))
        # PCIe: Wi-Fi, the two USB4 ports and the internal SSD.
        pcie = {p for p in t.nodes if re.search(r"[^e]/pcie@[0-9a-f]{4,}$|usb4@[0-9a-f]+/pcie@[0-9a-f]{4,}$", p) and t.enabled(p)}
        live = name.endswith("-live")
        def on(suffix):
            found = [p for p in t.nodes if p.endswith(suffix)]
            assert len(found) == 1, (name, suffix, found)
            return t.enabled(found[0])
        check(f"{name}: internal SSD present", on("/pcie@1b40000") and on("/phy@1b50000") and pcie == {
            "/soc@0/pcie@1bf0000", "/soc@0/usb4@15600000/pcie@1c28000", "/soc@0/usb4@15800000/pcie@1c20000", "/soc@0/pcie@1b40000"}, str(pcie))
        storage = {re.findall(r'"(.*)"', t.nodes[p]["qcom,glink-channels"])[0] for p in t.find("qcom,glymur-spss-nvm")}
        check(f"{name}: the TPM and its storage, as in Omarchy", on("/spss-glink@1885008") and storage == {
            "sec_nvm_sp_nvm", "sec_nvm_stpm_lite_msft", "sec_nvm_ksp_msft"}, str(storage))
        ports = [p for p in t.nodes if p.endswith(("/usb@a600000", "/usb@a800000")) and t.enabled(p)]
        check(f"{name}: both USB-C ports {'host only' if live else 'switchable'}", len(ports) == 2 and all(
            (t.nodes[p].get("dr_mode") == '"host"') == live and ("usb-role-switch" in t.nodes[p]) != live for p in ports), str(ports))
        check(f"{name}: unused multiport USB off", not on("/usb@a400000"))
        trips = [p for p in t.nodes if re.search(r"/thermal-zones/cpu[^/]*/trips/", p) and t.nodes[p].get("type") == '"passive"']
        maps = [p for p in t.nodes if re.search(r"/thermal-zones/cpu[^/]*/cooling-maps/", p)]
        cores = {t.number(p, "phandle"): p for p in t.nodes if re.fullmatch(r"/cpus/cpu@[0-9a-f]+", p)}
        good = 0
        for p in maps:
            zone = p.split("/cooling-maps/")[0]
            cells = t.cells(p, "cooling-device")
            trip = [q for q in trips if q.startswith(zone + "/") and t.number(q, "phandle") == t.number(p, "trip")]
            good += (len(trip) == 1 and t.number(trip[0], "temperature") == 95000 and len(cells) == 18 and
                     len(set(cells[::3])) == 6 and set(cells[::3]) <= set(cores) and set(cells[1::3] + cells[2::3]) == {0xffffffff})
        check(f"{name}: 24 CPU sensors slow six cores each from 95 °C", len(trips) == 24 and len(maps) == good == 24,
              f"{len(trips)}/{len(maps)}/{good}")
        crit = [p for p in t.nodes if p.count("/") == 2 and p.startswith("/thermal-zones/") and not any(
            t.nodes[q].get("type") in ('"critical"', '"hot"') for q in t.nodes if q.startswith(p + "/trips/"))]
        check(f"{name}: every sensor has a shutdown limit", not crit, str(crit))
        missing = {}
        for path in t.nodes:
            names_ = t.compatible(path)
            if not names_ or path == "/" or not t.enabled(path):
                continue
            # SoundWire devices match by ID: sdw<version><maker><part><class>.
            sdw = re.fullmatch(r"sdw2(....)(....)00", names_[0])
            if sdw and f"m{sdw[1].upper()}p{sdw[2].upper()}" in soundwire:
                continue
            if any(c in NO_DRIVER or f"C{c}" in module_aliases or f"C{c}" in builtin_aliases or c in declared for c in names_):
                continue
            missing[names_[0]] = path
        check(f"{name}: every enabled device has a driver", not missing, "; ".join(f"{c} ({p})" for c, p in sorted(missing.items())))


# Properties that name the devices a device needs, and how many cells follow.
CELLS = {"clocks": "clock", "resets": "reset", "phys": "phy", "power-domains": "power-domain", "interconnects": "interconnect",
         "iommus": "iommu", "dmas": "dma", "mboxes": "mbox", "interrupts-extended": "interrupt", "cooling-device": "cooling"}


def suppliers(t, by_handle, path):
    """The nodes that must work before the device at PATH does."""
    for key, value in t.nodes[path].items():
        if key in CELLS:
            count = f"#{CELLS[key]}-cells"
        elif key.endswith(("-gpios", "-gpio")) or key == "gpios":
            count = "#gpio-cells"
        elif re.fullmatch(r".*-supply|pinctrl-\d+|nvmem-cells|interrupt-parent|remote-endpoint|qcom,qmp|qcom,rpmh.*", key):
            count = None
        else:
            continue
        cells = [int(c, 0) for c in re.findall(r"0x[0-9a-f]+", value)]
        while cells:
            target = by_handle.get(cells.pop(0))
            if target is None:
                continue
            yield target
            if count:
                del cells[:int(re.search(r"0x\w+", t.nodes[target].get(count, "<0x00>"))[0], 0)]


def early_drivers(t, module_of, paths=None):
    """{compatible: ({modules}, device)} for all that the USB ports, the cover's keyboard and the screen, or PATHS, depend on."""
    by_handle = {int(re.search(r"0x\w+", p["phandle"])[0], 0): n for n, p in t.nodes.items() if "phandle" in p}
    todo = [p for p in t.nodes if t.enabled(p) and paths and re.search(paths, p)] or [p for p in t.nodes if t.enabled(p) and any(
        re.fullmatch(r"qcom,[a-z0-9]+-dwc3(-mp)?|qcom,[a-z0-9]+-mdss|microsoft,surface-sam|hid-over-i2c|edp-panel|qcom,oryon.*", c)
        for c in t.compatible(p))]
    roots, seen, found = list(todo), set(), {}
    while todo:
        path = todo.pop()
        if path in seen or not t.enabled(path):
            continue
        seen.add(path)
        for name in t.compatible(path):
            if name in module_of:
                found[name] = (module_of[name], path)
        todo += suppliers(t, by_handle, path)
        if path.count("/") > 1:
            todo.append(path.rsplit("/", 1)[0])
    return roots, found


def late_power(t, module_of, early):
    """The drivers that switch the power of some device and are not in EARLY. Linux waits for them only shortly."""
    by_handle = {int(re.search(r"0x\w+", p["phandle"])[0], 0): n for n, p in t.nodes.items() if "phandle" in p}
    late = {}
    for path in t.nodes:
        if not t.enabled(path) or "power-domains" not in t.nodes[path]:
            continue
        cells = [int(c, 0) for c in re.findall(r"0x[0-9a-f]+", t.nodes[path]["power-domains"])]
        while cells:
            target = by_handle.get(cells.pop(0))
            if target is None:
                continue
            del cells[:int(re.search(r"0x\w+", t.nodes[target].get("#power-domain-cells", "<0x00>"))[0], 0)]
            for name in t.compatible(target):
                if name in module_of and not {m.replace("-", "_") for m in module_of[name]} & early:
                    late.setdefault(name, path)
    return late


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
    r = subprocess.run([sys.executable, "-I", f"{REPO}/packages/linux-surface-x2/make-config.py", "--check",
                        f"{REPO}/packages/linux-surface-x2/config.omarchy", base + "/config"],
                       capture_output=True, text=True)
    check("kernel: configuration policy", r.returncode == 0, r.stdout + r.stderr)
    on = [o for o in SETTINGS_OFF if re.search(rf"^CONFIG_{o}=", config, re.M)]
    check("kernel: every setting that must be off is off", not on, str(on))
    wrong = {o: v for o, v in SETTINGS_ON.items() if f"CONFIG_{o}={v}\n" not in config}
    check("kernel: TPM, UEFI variables, SSD, Btrfs and encryption are on", not wrong, str(wrong))
    # Text that only our patches add shows that they are in the built files.
    for module, text in {"snd-soc-x1e80100": b"cannot limit '%s'", "snd-soc-lpass-wsa-macro": b"microsoft,surface-pro-12th-edition"}.items():
        found = glob.glob(f"{base}/kernel/**/{module}.ko*", recursive=True)
        data = subprocess.run(["zstd", "-dcq", *found], capture_output=True).stdout if found else b""
        check(f"kernel: speaker limit is in {module}", text in data)
    check("kernel: no Omarchy module key", b"Omarchy" not in image)
    modules = [m for m in glob.glob(base + "/**/*.ko*", recursive=True)]
    with concurrent.futures.ThreadPoolExecutor() as pool:
        ends = pool.map(lambda m: subprocess.run(["zstd", "-dcq", m], capture_output=True).stdout[-28:], modules)
        unsigned = [m for m, end in zip(modules, ends) if end != b"~Module signature appended~\n"]
    check("kernel: every driver is signed", modules and not unsigned, f"{len(unsigned)}, {unsigned[:3]}")
    keys = [os.path.join(d, n) for d, _, ns in os.walk(package) for n in ns if n.endswith((".pem", ".key"))]
    check("kernel: the signing key is not in the package", not keys, str(keys))
    with open(base + "/vmlinuz.efi", "rb") as f:
        packed = f.read(64)
    check("kernel: compressed copy, as in Omarchy", packed[:2] == b"MZ" and packed[4:8] == b"zimg", str(packed[:16]))
    off = [o for o in ("DEBUG_INFO_BTF", "DEBUG_INFO_BTF_MODULES", "SCHED_CLASS_EXT", "MODULE_SIG", "SECURITY_LOCKDOWN_LSM") if f"CONFIG_{o}=y\n" not in config]
    check("kernel: type information, other schedulers, signatures", not off, str(off))
    check("kernel: Xbox controllers", any("/hid-xpadneo.ko" in m for m in modules) and bool(glob.glob(package + "/usr/lib/udev/rules.d/*xpadneo*")))
    names = {os.path.basename(m).split(".ko")[0].replace("-", "_") for m in modules}
    print(f"     {len(modules)} modules")
    aliases, soundwire = set(), set()
    for line in run("modinfo", "-F", "alias", *modules).splitlines():
        m = re.match(r"sdw:(m[0-9A-F]{4}p[0-9A-F]{4})", line)
        if m:
            soundwire.add(m[1])
        m = re.fullmatch(r"of:N\*T\*C([^*]+?)(C\*)?", line)
        if m:
            aliases.add("C" + m[1])
    builtin = set()
    with open(base + "/modules.builtin.modinfo", "rb") as f:
        for item in f.read().split(b"\0"):
            m = re.search(rb"\.alias=of:N\*T\*C([^*]+?)(C\*)?$", item)
            if m:
                builtin.add("C" + m[1].decode())
    # Early drivers (clocks, interrupt controllers) have no alias, but their
    # compatible strings are in the kernel image.
    strings = {s.decode() for s in re.findall(rb"[a-z0-9][a-z0-9.+_-]*,[a-zA-Z0-9.,+_-]{2,}", image)}
    trees(base + "/dtb", builtin, aliases, strings, soundwire)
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
        ["EFI/BOOT/BOOTAA64.EFI", "surface-x2/grub.cfg", "surface-x2/loader.sha256"] +
        [f"surface-x2/{versions[0]}/{f}" for f in ("SHA256SUMS", "boot.sha256", "cmdline", "linux.efi", "packages.txt", "root.erofs")]), str(top))
    with open(stick + "/EFI/BOOT/BOOTAA64.EFI", "rb") as f:
        check("image: loader is arm64", b"\x64\xaa" in f.read(512))

    # The disk image must hold the same files. mcopy reads it as a plain file.
    disk, = glob.glob(f"{out}/surface-x2-{versions[0]}.img")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["mcopy", "-s", "-n", "-Q", "-i", disk + "@@1M", "::", tmp], capture_output=True,
                       env={**os.environ, "MTOOLS_SKIP_CHECK": "1"})
        same = all(os.path.isfile(f"{tmp}/{f}") and digest(f"{tmp}/{f}") == digest(f"{stick}/{f}") for f in top)
        check("image: the disk image holds the same files", same)

    uki = pe_sections(files + "/linux.efi")
    check("image: boot image is arm64", uki["machine"] == b"\x64\xaa")
    cmdline = uki[".cmdline"].rstrip(b"\0\n ").decode()
    with open(files + "/cmdline") as f:
        check("image: menu uses the built-in command line", f.read().strip() == cmdline, cmdline)
    for want in ("systemd.gpt_auto=0", "clk_ignore_unused", "pd_ignore_unused"):
        check(f"image: command line has {want}", want in cmdline.split())
    with tempfile.TemporaryDirectory() as tmp:
        with open(tmp + "/tree.dtb", "wb") as f:
            f.write(uki[".dtb"])
        root = tmp + "/root"
        r = subprocess.run(["fsck.erofs", f"--extract={root}", files + "/root.erofs"], capture_output=True, text=True)
        count = sum(len(fs) for _, _, fs in os.walk(root))
        check("image: root image unpacks completely", r.returncode == 0 and count > 10000, f"{count} files, {r.stderr[-200:]}")
        release = os.listdir(root + "/usr/lib/modules")
        check("image: one kernel", len(release) == 1, str(release))
        check("image: boot image and root have the same kernel", uki[".uname"].rstrip(b"\0").decode() == release[0])
        with open(f"{root}/usr/lib/modules/{release[0]}/dtb/surface-pro-12-{panel}-live.dtb", "rb") as f:
            check(f"image: device tree is {panel}-live from the same build", uki[".dtb"].rstrip(b"\0") == f.read().rstrip(b"\0"))
        with open(f"{root}/usr/lib/modules/{release[0]}/vmlinuz", "rb") as f:
            check("image: kernel is from the same build", uki[".linux"].rstrip(b"\0") == f.read().rstrip(b"\0"))
        have = set(os.listdir(root + "/usr/bin"))
        for tool in ("arch-chroot", "bootctl", "btrfs", "cryptsetup", "efibootmgr", "gnome-disks", "mkfs.btrfs", "mkfs.fat", "sfdisk", "surface-x2-install"):
            check(f"image: has {tool}", tool in have)
        # The live system's own files lie apart and are laid over the rest at the start.
        live = root + "/usr/lib/surface-x2/live"
        for part, base, want in (("installed", root, []), ("live", live, ["live"])):
            users = {l.split(":")[0]: l.split(":")[1] for l in open(base + "/etc/shadow")}
            check(f"image: {part} system: no alarm user, root is locked", "alarm" not in users and users["root"].startswith("!"))
            check(f"image: {part} system: who can log in", [u for u, p in users.items() if not p.startswith(("!", "*"))] == want, str(want))
            check(f"image: {part} system: users and groups fit together", all(
                bool(re.search("^live:", open(f"{base}/etc/{f}").read(), re.M)) == bool(want) for f in ("passwd", "shadow", "group", "gshadow")))
        leaks = [f for f in ("home/live", "etc/sudoers.d/live", "etc/systemd/journald.conf.d/volatile.conf",
                             "etc/systemd/system/getty@tty1.service.d", "usr/share/applications/surface-x2-install.desktop")
                 if os.path.exists(f"{root}/{f}") or not os.path.exists(f"{live}/{f}")]
        check("image: live-only files are only in the live part", not leaks, str(leaks))
        check("image: no automatic login once installed", "live" not in open(root + "/etc/gdm/custom.conf").read())
        check("image: no disks in fstab", not open(root + "/etc/fstab").read().strip())
        check("image: no machine ID, SSH or package signing keys", not open(root + "/etc/machine-id").read() and
              not glob.glob(root + "/etc/ssh/ssh_host_*") and not os.path.exists(root + "/etc/pacman.d/gnupg"))
        units = {os.path.basename(p) for p in glob.glob(root + "/etc/systemd/system/*.wants/*")}
        check("image: processor, network and Bluetooth services on", {
            "surface-x2-dsp.service", "surface-x2-power.service", "power-profiles-daemon.service", "NetworkManager.service", "bluetooth.service"} <= units, str(units))
        check("image: printing, name lookup, firewall", {"cups.socket", "cups.path", "avahi-daemon.service", "systemd-resolved.service", "ufw.service",
                                                         "omarchy-shutdown-ramfs.timer"} <= units, str(units))
        lost = [f for d, _, ns in os.walk(f"{REPO}/packages/surface-x2-support/omarchy") for n in ns
                if not os.path.lexists(f"{root}/{(f := os.path.relpath(os.path.join(d, n), REPO + '/packages/surface-x2-support/omarchy'))}")
                and n != "README.md"]
        check("image: Omarchy's general settings", not lost, str(lost))
        check("image: sleeps only when asked to", os.path.getsize(root + "/usr/share/glib-2.0/schemas/90_surface-x2-power.gschema.override") > 0 and
              os.path.exists(root + "/usr/share/glib-2.0/schemas/gschemas.compiled"))
        check("image: only root can read the sudo rules", all(os.stat(p).st_mode & 0o7777 == 0o440 for p in glob.glob(root + "/etc/sudoers.d/*")))
        wanted = {l.strip() for l in open(REPO + "/image/packages.list") if l.strip() and not l.startswith("#")}
        got = {l.split()[0] for l in open(files + "/packages.txt")}
        check("image: every package of the list", wanted <= got, str(wanted - got))
        check("image: no SSH server is started", not units & {"sshd.service", "sshd.socket"})
        check("image: the desktop starts", os.path.basename(os.readlink(f"{root}/etc/systemd/system/display-manager.service")) == "gdm.service")
        for lib in ("libvulkan_freedreno.so", "libgallium-*.so"):
            found = glob.glob(f"{root}/usr/lib/{lib}")
            check(f"image: {lib} knows the Adreno X2-45", len(found) == 1 and b"Adreno (TM) X2-45" in open(found[0], "rb").read(), str(found))
        check("image: touch and pen daemon", os.path.exists(root + "/usr/bin/iptsd") and bool(glob.glob(root + "/usr/lib/udev/rules.d/50-iptsd.rules")))
        check("image: hardware video for VA-API", os.path.exists(root + "/usr/lib/dri/msm_drv_video.so"))
        # Without its limiters the speaker chain does not load.
        chain = open(root + "/usr/share/pipewire/pipewire.conf.d/50-surface-pro-12th-edition-speakers.conf").read()
        plugins = "".join(open(p).read() for p in glob.glob(root + "/usr/lib/lv2/lsp-plugins.lv2/*.ttl"))
        wanted = set(re.findall(r'plugin = "([^"]+)"', chain))
        check("image: the speaker limiters are installed", len(wanted) == 2 and all(
            u in plugins or u.rsplit("/", 1)[1] in plugins for u in wanted) and
            os.path.exists(root + "/usr/lib/spa-0.2/filter-graph/libspa-filter-graph-plugin-lv2.so"), str(wanted))
        check("image: the unprotected speaker output is hidden", "Audio/Sink/Internal" in open(
            root + "/usr/share/wireplumber/wireplumber.conf.d/51-surface-pro-12th-edition-speakers.conf").read())
        level = subprocess.run(["modprobe", "-C", root + "/usr/lib/modprobe.d", "--showconfig"], capture_output=True, text=True).stdout
        check("image: the speakers have Omarchy's level", "options snd_soc_x1e80100 surface_full_volume=1" in level)
        quiet = [u for u in ("pipewire.service", "pipewire.socket", "pipewire-pulse.service", "pipewire-pulse.socket", "wireplumber.service")
                 if not os.path.exists(f"{root}/usr/lib/systemd/user/{u}.d/10-surface-x2-no-login-screen.conf")]
        check("image: the login screen cannot open the speakers", not quiet, str(quiet))
        check("image: scrolling has Omarchy's speed", os.path.exists(root + "/usr/lib/libinput/plugins/50-surface-x2-scroll-speed.lua"))
        flags = open(root + "/etc/chromium-flags.conf").read()
        check("image: Chromium scrolls like other programs", re.search("^--enable-features=.*WaylandUnscaledTouchpadScrolling", flags, re.M))
        missing = [f for f in ("usr/lib/systemd/logind.conf.d/40-surface-x2-lid.conf", "usr/lib/environment.d/50-surface-x2-session.conf",
                               "usr/lib/chromium/initial_preferences", "usr/share/fontconfig/conf.avail/50-surface-x2-letters.conf") if not os.path.exists(f"{root}/{f}")]
        check("image: settings from Omarchy's desktop", not missing, str(missing))
        check("image: Chromium with WebGPU switched on", "chromium" in have and re.search("^--enable-features=.*ForceEnableWebGpuInterop", flags, re.M))
        fw = root + "/usr/lib/firmware/"
        t = Tree(tmp + "/tree.dtb")
        named = {f for p in t.nodes if t.enabled(p) for f in re.findall(r'[^"\\]+', t.nodes[p].get("firmware-name", "").replace("\\0", '"')) if "/" in f}
        gone = sorted(f for f in named if not glob.glob(fw + f + "*") and "soccp" not in f)
        check("image: every firmware file the tree names", not gone, str(gone))
        for f in ("ath12k/WCN7850/hw2.0/board.bin", "ath12k/WCN7850/hw2.0/amss.bin", "ath12k/WCN7850/hw2.0/m3.bin",
                  "qcom/gen80100_sqe.fw", "qcom/gen80100_gmu.bin", "qcom/glymur/GLYMUR-Microsoft-Surface-Laptop-8-tplg.bin"):
            check(f"image: {f}", bool(glob.glob(fw + f + "*")))
        check("image: firmware for graphics cards, as in Omarchy", all(os.path.isdir(fw + d) for d in ("amdgpu", "nvidia", "i915")))
        check("image: Bluetooth firmware", bool(glob.glob(fw + "qca/hmt*")))
        for f in ("rtw88/rtw8822c_fw.bin", "rtw89/rtw8922a_fw*.bin", "rtl_nic/rtl8156b-2.fw", "mediatek/mt7925/WIFI_RAM_CODE*", "mediatek/mt7601u.bin", "rt2870.bin",
                  "brcm/brcmfmac43569.bin"):
            check(f"image: USB network adapters: {f}", bool(glob.glob(fw + f + "*")))
        with open(tmp + "/initrd", "wb") as f:
            f.write(uki[".initrd"])
        # Compressed modules come first, in an archive of their own; then the rest.
        start = uki[".initrd"].index(b"\x28\xb5\x2f\xfd", uki[".initrd"].index(b"TRAILER!!!"))
        with open(tmp + "/main.zst", "wb") as f:
            f.write(uki[".initrd"][start:])
        listing = run("bsdtar", "-tf", tmp + "/initrd") + run("bsdtar", "-tf", tmp + "/main.zst")
        for want in ("etc/surface-x2-live", "hooks/surface-x2-live", "usb-storage.ko", "dwc3-qcom.ko", "surface_hid.ko",
                     "qcom_tsens.ko", "msm.ko", "gen80100_sqe.fw", "usb4-router-legacy.bin"):
            check(f"image: initramfs has {want}", want in listing)
        check("image: initramfs leaves the audio processor alone", "qcadsp8480" not in listing)
        module_of = {}
        with open(f"{root}/usr/lib/modules/{release[0]}/modules.alias") as f:
            for line in f:
                m = re.fullmatch(r"alias of:N\*T\*C([^*]+?)(?:C\*)? (\S+)\n", line)
                if m:
                    module_of.setdefault(m[1], set()).add(m[2])
        roots, needed = early_drivers(t, module_of)
        check("image: found the USB ports, the cover and the screen in the tree", len(roots) >= 5 and len(needed) >= 15,
              f"{roots} {sorted(needed)}")
        early = {os.path.basename(l.strip()).split(".ko")[0].replace("-", "_") for l in listing.splitlines() if ".ko" in l}
        lacking = {c: p for c, (modules, p) in needed.items() if not {m.replace("-", "_") for m in modules} & early}
        check(f"image: initramfs has all {len(needed)} drivers they depend on", not lacking, str(lacking))
        # The installed system's start-up image uses the same list of drivers, plus the SSD's own.
        _, needed = early_drivers(t, module_of, "/pcie@1b40000$")
        lacking = {c: p for c, (modules, p) in needed.items() if not {m.replace("-", "_") for m in modules} & early}
        check(f"image: the list has all {len(needed)} drivers the internal SSD depends on", len(needed) >= 5 and not lacking, str(lacking))
        late = late_power(t, module_of, early)
        check("image: initramfs has every driver that switches the power of a device", not late, str(late))
        with open(stick + "/surface-x2/grub.cfg") as f:
            menu = f.read()
        check("image: the menu never uses chainloader", "\n    linux " in menu and "chainloader" not in menu)
        r = subprocess.run(["grub-script-check", stick + "/surface-x2/grub.cfg"], capture_output=True, text=True)
        check("image: GRUB understands the menu", r.returncode == 0, r.stderr)
        check("image: the menu checks every boot image first", menu.count('if [ "$whole" = "1" ]; then\n    linux ') == menu.count("    linux ") >= 3)
        check("image: the live start-up image has no SSD driver", "nvme" not in listing.replace("nvmem", ""))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "kernel":
        kernel(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "image":
        image(sys.argv[2].rstrip("/"), sys.argv[3])
    else:
        sys.exit(__doc__)
    print(f"{len(failed)} failed")
    sys.exit(bool(failed))
