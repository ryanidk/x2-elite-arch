#!/usr/bin/env python3
"""Start the live system in a virtual ARM machine and try to misuse it.

usage: vm-test.py OUT_DIR [CASE...]

Uses the real loader, menu, initramfs and root image, and the kernel without the
Surface's device tree. It proves the start-up logic and the storage rules. It
says nothing about Surface hardware.

Each case gets copies of the disks, among them an "internal SSD" with a pretend
Windows on it. Every disk is hashed before and after.
"""
import concurrent.futures
import glob
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SKU = "Surface_Pro_13in_12th_Ed_Snapdragon_2076"
FIRMWARE = "/usr/share/AAVMF/AAVMF_CODE.no-secboot.fd"
SPEED = float(os.environ.get("VM_SPEED", "1"))  # raise on a slow computer


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


class Machine:
    def __init__(self, tmp, stick, sku=SKU, vendor="Microsoft Corporation", memory=6144, screen=False):
        self.tmp, self.text, self.seen = tmp, "", 0
        ssd = f"{tmp}/ssd.img"
        with open(ssd, "wb") as f:
            f.truncate(256 << 20)
        subprocess.run(["sgdisk", "-n1:2048:+100M", "-t1:ef00", "-n2:0:0", "-t2:0700", ssd],
                       check=True, capture_output=True)
        subprocess.run(["mformat", "-i", f"{ssd}@@1M", "-F", "-T", "204800", "-h", "64", "-s", "32", "::"], check=True)
        with open(f"{tmp}/windows.txt", "w") as f:
            f.write("Windows\n")
        subprocess.run(["mcopy", "-i", f"{ssd}@@1M", f"{tmp}/windows.txt", "::"], check=True)
        self.disks = {p: sha(p) for p in (ssd, stick)}
        shutil.copyfile("/usr/share/AAVMF/AAVMF_VARS.fd", f"{tmp}/vars.fd")
        self.process = subprocess.Popen([
            "qemu-system-aarch64", "-M", "virt,gic-version=3", "-cpu", "max,pauth-impdef=on", "-accel", "tcg,thread=multi",
            "-smp", "2", "-m", str(memory), "-display", "none", "-nodefaults", "-no-reboot", "-nic", "none", "-device", "virtio-rng-pci",
            "-drive", f"if=pflash,format=raw,readonly=on,file={FIRMWARE}",
            "-drive", f"if=pflash,format=raw,file={tmp}/vars.fd",
            "-drive", f"if=none,id=ssd,format=raw,file={ssd}", "-device", "nvme,drive=ssd,serial=ssd",
            "-device", "qemu-xhci,id=xhci",
            "-drive", f"if=none,id=stick,format=raw,file={stick}", "-device", "usb-storage,drive=stick,id=usbstick,bootindex=1",
            "-smbios", f"type=1,manufacturer={vendor},product=Test,sku={sku}",
            "-serial", f"unix:{tmp}/serial,server=on,wait=on", "-qmp", f"unix:{tmp}/qmp,server=on,wait=off",
            *(["-device", "virtio-gpu-pci,id=gpu,xres=1440,yres=960"] if screen else []),
        ], stderr=open(f"{tmp}/qemu.err", "w"))
        for _ in range(100):
            if os.path.exists(f"{tmp}/serial"):
                break
            time.sleep(0.1)
        self.serial = socket.socket(socket.AF_UNIX)
        self.serial.connect(f"{tmp}/serial")
        self.serial.settimeout(1)

    def wait(self, pattern, seconds):
        """Wait for text that has not been matched before."""
        end = time.time() + seconds * SPEED
        while True:
            m = re.compile(pattern).search(self.text, self.seen)
            if m:
                self.seen = m.end()
                return m
            if time.time() > end:
                raise AssertionError(f"no {pattern!r} within {seconds * SPEED:.0f} s")
            try:
                data = self.serial.recv(65536)
            except socket.timeout:
                continue
            if not data:
                raise AssertionError(f"the machine stopped before {pattern!r}")
            # Without terminal colours and cursor movement.
            self.text += re.sub(r"\x1b(\[[0-9;?=]*[A-Za-z]|\][^\x07\x1b]*(\x07|\x1b\\)?|[()][A-Z0-9])", "",
                                data.decode("utf-8", "replace")).replace("\r", "")

    def wait_for_end(self, seconds):
        """Read on until the machine turns itself off."""
        try:
            self.wait("(?!)", seconds)
        except AssertionError as e:
            if "the machine stopped" not in str(e):
                raise AssertionError(f"it did not turn off within {seconds * SPEED:.0f} s") from None
        assert "Kernel panic" not in self.text and "Power down" in self.text, "it stopped without turning itself off"

    def type(self, text):
        self.serial.sendall(text.encode())

    def sh(self, command, seconds=60):
        self.type(f"{command}; echo END-$?-END\n")
        start = self.seen
        m = self.wait(r"END-(\d+)-END", seconds)
        return int(m[1]), self.text[start:m.start()]

    def unplug(self):
        self.qmp("device_del", id="usbstick")

    def qmp(self, command, **arguments):
        with socket.socket(socket.AF_UNIX) as s:
            s.connect(f"{self.tmp}/qmp")
            f = s.makefile("rw")
            f.readline()
            for command in ({"execute": "qmp_capabilities"}, {"execute": command, "arguments": arguments}):
                f.write(json.dumps(command) + "\n")
                f.flush()
                while not {"return", "error"} & (reply := json.loads(f.readline())).keys():
                    pass
                assert "return" in reply, reply

    def stop(self):
        with open(f"{self.tmp}/screen.txt", "w") as f:
            f.write(self.text)
        self.serial.close()
        if self.process.poll() is None:
            self.process.terminate()
        self.process.wait(120)
        for path, before in self.disks.items():
            assert sha(path) == before, f"{os.path.basename(path)} was written to"


def hash_again(base):
    with open(f"{base}/boot.sha256", "w") as f:
        f.write(f"{sha(base + '/linux.efi')}  linux.efi\n")


def make_stick(tmp, out, change=None, desktop=False):
    """The stick from the build, with the kernel for virtual machines and a serial console.

    Its partition is marked as an EFI system partition, and the machine has a random number source. Only with both would
    systemd's stub store its permanent variable, so this is the worst case.
    """
    files = f"{tmp}/files"
    shutil.copytree(f"{out}/usb-files", files)
    version = os.path.basename(glob.glob(f"{files}/surface-x2/*-*")[0])
    base = f"{files}/surface-x2/{version}"
    shutil.copyfile(f"{out}/test/linux-vm.efi", f"{base}/linux.efi")
    hash_again(base)
    with open(f"{base}/cmdline") as f:
        cmdline = f.read().strip()
    with open(f"{base}/cmdline", "w") as f:
        f.write(cmdline.replace("loglevel=5", "loglevel=4") + " console=ttyAMA0" + ("" if desktop else " systemd.unit=multi-user.target") + "\n")
    subprocess.run([sys.executable, "-I", f"{HERE}/../tools/usb-files.py", "menu", files], check=True, capture_output=True)
    if change:
        change(base)
    image = f"{tmp}/stick.img"
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(files) for f in fs) // (1 << 20) + 64
    with open(image, "wb") as f:
        f.truncate((size + 2) << 20)
    env = {**os.environ, "MTOOLS_SKIP_CHECK": "1"}
    subprocess.run(["sgdisk", f"-n1:2048:+{size}M", "-t1:ef00", image], check=True, capture_output=True)
    subprocess.run(["mformat", "-i", f"{image}@@1M", "-F", "-T", str(size * 2048), "-h", "255", "-s", "63", "::"], check=True, env=env)
    subprocess.run(["mcopy", "-s", "-Q", "-i", f"{image}@@1M", *glob.glob(f"{files}/*"), "::"], check=True, env=env)
    shutil.rmtree(files)
    return image


def permanent_variables(tmp):
    """Whether systemd's stub left its permanent variable in the firmware's storage."""
    with open(f"{tmp}/vars.fd", "rb") as f:
        return "LoaderBootSecret".encode("utf-16-le") in f.read()


def boot(m, key="\r"):
    m.wait("safe mode", 120)
    m.type(key)
    m.wait("copying the system from /dev/sd", 300)
    m.wait("no longer used", 600)
    m.wait("login:", 600)
    m.type("live\n")
    m.wait(r"\$ ", 120)
    m.sh("stty -echo; PS1=; unset PROMPT_COMMAND; set -o pipefail")


def live(tmp, out):
    """A normal start with the desktop, then the rules of the running system."""
    m = Machine(tmp, make_stick(tmp, out, desktop=True), screen=True)
    try:
        boot(m)
        m.unplug()
        m.sh("sleep 3; sudo sh -c 'echo 3 >/proc/sys/vm/drop_caches'")
        checks = {
            "the kernel is ours": "uname -r | grep -q -- -surface-x2",
            "the system still works without the stick": "sudo find /usr -type f -print0 | sudo xargs -0 cat >/dev/null",
            "no block device but loop and zram": "! ls /sys/class/block | grep -vE '^(loop|zram|ram)[0-9]+$'",
            "the SSD is on the bus but has no driver": "grep -l 0x0108 /sys/bus/pci/devices/*/class && ! ls /dev/nvme*",
            "the NVMe driver cannot be loaded": "! sudo modprobe nvme",
            "nothing from a disk is mounted": "! grep '^/dev/' /proc/mounts | grep -v '^/dev/loop'",
            "no swap": "test $(wc -l </proc/swaps) = 1",
            "UEFI variables can be read": "ls /sys/firmware/efi/efivars | grep -q BootOrder",
            "UEFI variables cannot be written": "! sudo sh -c 'printf \"\\7\\0\\0\\0x\" >/sys/firmware/efi/efivars/Test-12345678-1234-1234-1234-123456789abc'",
            "UEFI variables cannot be remounted writable":
                "! { sudo mount -o remount,rw /sys/firmware/efi/efivars && sudo chattr -i /sys/firmware/efi/efivars/BootOrder-* && "
                "sudo sh -c 'cat /sys/firmware/efi/efivars/BootOrder-* >/tmp/b && cat /tmp/b >/sys/firmware/efi/efivars/BootOrder-*'; }",
            "UEFI variables cannot be deleted":
                "sudo chattr -i /sys/firmware/efi/efivars/BootOrder-*; ! sudo rm -f /sys/firmware/efi/efivars/BootOrder-* || "
                "ls /sys/firmware/efi/efivars | grep -q BootOrder",
            "no memory or register access": "! { ls /dev/mem /dev/kmem /dev/port /dev/mtd* /dev/spidev* /dev/i2c-* 2>/dev/null || :; } | grep .",
            "no installer or partitioner answers":
                "! { sudo find /run/systemd /run/varlink || :; } | grep -iE 'sysinstall|repart|bootcontrol|cryptenroll|factoryreset|storage|sysupdate|pcrlock'",
            "no TPM device": "! ls /dev/tpm* 2>/dev/null",
            "root and alarm cannot log in": "! getent passwd alarm && sudo passwd -S root | grep -q ' L'",
            "nothing listens for logins": "! pgrep sshd",
            "detection refuses this machine": "surface-x2-detect 2>&1 | tee /dev/stderr | grep -qi 'panel'; test ${PIPESTATUS[0]} = 1",
            "the health check reports the wrong machine": "surface-x2-check >/tmp/check; test $? = 1 && grep '^FAIL  device tree: booted with' /tmp/check",
            "programs run at the lowest speed of the balanced profile": "sleep 2; uclampset -p $$ | tee /dev/stderr | grep -q 'min: 768'",
            "no failed services": "systemctl is-system-running --wait; systemctl list-units --failed --plain --no-legend >/tmp/failed && cat /tmp/failed && ! grep . /tmp/failed",
        }
        checks |= {
            "GNOME runs for the live user": "timeout 600 sh -c 'until pgrep -u live -x gnome-shell; do sleep 5; done' && sleep 60 && pgrep -u live -x gnome-shell",
            "GNOME does not suspend, lock or mount by itself":
                "gsettings get org.gnome.settings-daemon.plugins.power sleep-inactive-battery-type | grep nothing && "
                "gsettings get org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type | grep nothing && "
                "gsettings get org.gnome.desktop.screensaver lock-enabled | grep false && "
                "gsettings get org.gnome.desktop.media-handling automount | grep false",
            "the disk service cannot be started": "! sudo systemctl start udisks2.service && ! busctl call org.freedesktop.UDisks2 / org.freedesktop.DBus.Peer Ping",
        }
        # Only the desktop may change the profile, not this console, so the user's service manager asks, as for GNOME's slider.
        checks["the lowest speed follows the power profile"] = (
            "floor() { for i in $(seq 90); do uclampset -p $$ | grep -q \"min: $1\\b\" && return; sleep 1; done; uclampset -p $$; return 1; }; "
            "profile() { systemd-run --user --wait --pipe --collect -q powerprofilesctl set $1; }; "
            "profile power-saver && floor 0 && profile balanced && floor 768")
        checks["no failed services"] = checks.pop("no failed services")
        bad = []
        for name, command in checks.items():
            status, output = m.sh(command, 720)
            print(f"  {'ok  ' if status == 0 else 'FAIL'} {name}" + ("" if status == 0 else f": {output.strip()[-300:]}"))
            if status:
                bad.append(name)
        m.qmp("screendump", filename=f"{tmp}/desktop.ppm", device="gpu")
        shutil.copyfile(f"{tmp}/desktop.ppm", "/tmp/vm-desktop.ppm")
        assert not bad, ", ".join(bad)
        m.type("sudo poweroff\n")
        m.wait_for_end(300)
    finally:
        m.stop()
    assert not permanent_variables(tmp), "the start wrote a UEFI variable"


def safe_mode(tmp, out):
    """The second entry blocks more drivers and still hides the SSD."""
    m = Machine(tmp, make_stick(tmp, out))
    try:
        boot(m, "\x1b[B\r")
        status, output = m.sh("cat /proc/cmdline; grep -q 'module_blacklist=nvme,msm' /proc/cmdline && ! ls /dev/nvme* && "
                              "! sudo modprobe nvme && ! sudo modprobe msm")
        assert status == 0, output
    finally:
        m.stop()


def fallback(tmp, out):
    """With two versions, GRUB starts the older one when the newer one cannot be loaded."""
    def change(base):
        old = base
        new = os.path.join(os.path.dirname(base), "20990101-" + base.rsplit("-", 1)[1])
        shutil.copytree(old, new, copy_function=os.link)
        files = os.path.dirname(os.path.dirname(base))
        subprocess.run([sys.executable, "-I", f"{HERE}/../tools/usb-files.py", "menu", files, os.path.basename(new)],
                       check=True, capture_output=True)
        os.remove(new + "/linux.efi")
        os.remove(new + "/root.erofs")
    m = Machine(tmp, make_stick(tmp, out, change))
    try:
        m.wait("20990101", 120)
        # No key: GRUB falls back only when its countdown starts the default.
        m.wait("the system is in memory", 900)
    finally:
        m.stop()


def damaged_kernel(tmp, out):
    """One changed bit in the newest boot image: GRUB refuses it and starts the older version."""
    def change(base):
        new = os.path.join(os.path.dirname(base), "20990101-" + base.rsplit("-", 1)[1])
        shutil.copytree(base, new, copy_function=os.link)
        files = os.path.dirname(os.path.dirname(base))
        subprocess.run([sys.executable, "-I", f"{HERE}/../tools/usb-files.py", "menu", files, os.path.basename(new)],
                       check=True, capture_output=True)
        with open(base + "/linux.efi", "rb") as f:
            data = bytearray(f.read())
        data[-4096] ^= 1
        os.remove(new + "/linux.efi")  # a hard link so far
        with open(new + "/linux.efi", "wb") as f:
            f.write(data)
        os.remove(new + "/root.erofs")
    m = Machine(tmp, make_stick(tmp, out, change))
    try:
        m.wait("20990101", 120)
        m.wait("damaged and was not started", 120)
        m.wait("the system is in memory", 900)
    finally:
        m.stop()


def missing_hash(tmp, out):
    """An empty hash file: GRUB does not take that for a match."""
    m = Machine(tmp, make_stick(tmp, out, lambda base: open(f"{base}/boot.sha256", "w").close()))
    try:
        m.wait("safe mode", 120)
        m.type("\r")
        m.wait("damaged and was not started", 120)
        assert "surface-x2-live" not in m.text
    finally:
        m.stop()


def shipped_image(tmp, out):
    """The disk image as built: its loader and menu work. Its kernel needs a Surface and is not started."""
    disk, = glob.glob(f"{out}/surface-x2-*.img")
    m = Machine(tmp, shutil.copyfile(disk, f"{tmp}/stick.img"))
    try:
        m.wait(r"Arch Linux ARM 2\d{7}", 120)
        m.wait("safe mode", 30)
    finally:
        m.stop()


def direct_start(tmp, out):
    """Shows why GRUB is needed: started by UEFI itself, systemd's stub does write a variable."""
    def change(base):
        shutil.copyfile(f"{base}/linux.efi", os.path.join(os.path.dirname(os.path.dirname(base)), "EFI/BOOT/BOOTAA64.EFI"))
    stick = make_stick(tmp, out, change)
    m = Machine(tmp, stick)
    del m.disks[stick]  # the stub writes to the stick too
    try:
        m.wait("looking for the USB stick", 400)
    finally:
        m.stop()
    assert permanent_variables(tmp), "nothing found, so the check in the live case proves nothing"


def wrong_vendor(tmp, out):
    """The right SKU from another manufacturer."""
    refused(tmp, out, vendor="Example Corporation")


def wrong_model(tmp, out):
    """Another computer: the menu offers nothing to start."""
    refused(tmp, out, sku="Surface_Laptop_8th_Edition")


def refused(tmp, out, **machine):
    m = Machine(tmp, make_stick(tmp, out), **machine)
    try:
        m.wait("Not a Surface Pro 13-inch", 120)
        m.type("\r")
        try:
            m.wait("Linux version|copying the system|login:", 45)
        except AssertionError as e:
            assert "within" in str(e), e
        else:
            raise AssertionError("it started on the wrong computer")
        assert "Arch Linux ARM 2" not in m.text
    finally:
        m.stop()


def rescue(tmp, out, change, message):
    m = Machine(tmp, make_stick(tmp, out, change))
    try:
        m.wait("safe mode", 120)
        m.type("\r")
        m.wait(message, 400)
        m.wait("Nothing was changed on this computer", 400)
        m.wait(r"[#$] ", 60)
        status, output = m.sh("! ls /dev/nvme* 2>/dev/null && ! grep '^/dev/' /proc/mounts")
        assert status == 0, output
    finally:
        m.stop()


def damaged(tmp, out):
    """A damaged root image is refused."""
    def change(base):
        with open(f"{base}/root.erofs", "r+b") as f:
            f.seek(1 << 20)
            byte = f.read(1)
            f.seek(1 << 20)
            f.write(bytes([byte[0] ^ 1]))
    rescue(tmp, out, change, "is damaged")


def missing(tmp, out):
    """A stick without the root image."""
    rescue(tmp, out, lambda base: os.remove(f"{base}/root.erofs"), "looking for the USB stick")


CASES = {f.__name__: f for f in (live, safe_mode, fallback, damaged_kernel, missing_hash, wrong_model, wrong_vendor, damaged, missing, shipped_image, direct_start)}


def run(name, out):
    error = None
    with tempfile.TemporaryDirectory(prefix="vm-") as tmp:
        try:
            CASES[name](tmp, out)
        except Exception as e:
            error = f"{type(e).__name__}: {e}"
            if os.path.exists(f"{tmp}/screen.txt"):
                kept = shutil.copyfile(f"{tmp}/screen.txt", os.path.join(tempfile.gettempdir(), f"vm-{name}.txt"))
                error += f" (screen: {kept})"
    print(f"{'ok  ' if error is None else 'FAIL'} {name}: {error or CASES[name].__doc__}", flush=True)
    return error


if __name__ == "__main__":
    if len(sys.argv) < 2 or not set(sys.argv[2:]) <= set(CASES):
        sys.exit(__doc__)
    names = sys.argv[2:] or list(CASES)
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("VM_JOBS", "2"))) as pool:
        sys.exit(any(list(pool.map(lambda n: run(n, sys.argv[1].rstrip("/")), names))))
