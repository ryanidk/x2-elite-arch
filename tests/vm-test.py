#!/usr/bin/env python3
"""Start the live system in a virtual ARM machine and try to misuse it.

usage: vm-test.py OUT_DIR [CASE...]

Uses the real loader, menu, initramfs and root image, and the kernel without the
Surface's device tree. It proves the start-up logic and the storage rules. It
says nothing about Surface hardware.

Each case gets copies of the disks, among them an "internal SSD" with a pretend
Windows on it. Every disk is hashed before and after, except where the case
installs to it: then Windows' partitions are.
"""
import base64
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
# systemd ends the desktop's session for good if GNOME Shell needs more than 90 seconds to start. A tablet is far faster,
# an emulated computer may not be. The machine's firmware hands systemd this setting, which it keeps in memory.
PATIENCE = "io.systemd.credential.binary:tmpfiles.extra=" + base64.b64encode(
    b"d /run/systemd/user.conf.d 0755 root root -\n"
    b"f+ /run/systemd/user.conf.d/90-test.conf 0644 root root - [Manager]\\nDefaultTimeoutStartSec=15min\n").decode()


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def make_ssd(tmp, size=256 << 20, windows=100 << 20):
    """An internal SSD with a pretend Windows: its EFI system partition, a data partition, free space, and a recovery partition."""
    ssd = f"{tmp}/ssd.img"
    with open(ssd, "wb") as f:
        f.truncate(size)
    subprocess.run(["sgdisk", "-n1:2048:+100M", "-t1:ef00", f"-n2:0:+{windows >> 20}M", "-t2:0700", "-n3:-20M:0", "-t3:2700", ssd],
                   check=True, capture_output=True)
    subprocess.run(["mformat", "-i", f"{ssd}@@1M", "-F", "-T", "204800", "-h", "64", "-s", "32", "::"], check=True)
    with open(f"{tmp}/windows.txt", "w") as f:
        f.write("Windows\n")
    subprocess.run(["mcopy", "-i", f"{ssd}@@1M", f"{tmp}/windows.txt", "::"], check=True)
    with open(ssd, "r+b") as f:
        for start in (101 << 20, size - (19 << 20)):
            f.seek(start)
            f.write(os.urandom(8 << 20))
    return ssd


def windows_state(ssd):
    """The entries and contents of the first three partitions."""
    out = []
    for n in "123":
        text = subprocess.run(["sgdisk", f"-i{n}", ssd], check=True, capture_output=True, text=True).stdout
        first, last = (int(re.search(rf"{w} sector: (\d+)", text)[1]) for w in ("First", "Last"))
        h, left = hashlib.sha256(), (last - first + 1) * 512
        with open(ssd, "rb") as f:
            f.seek(first * 512)
            while left:
                chunk = f.read(min(left, 1 << 20))
                h.update(chunk)
                left -= len(chunk)
        out.append((text, h.hexdigest()))
    return out


class Machine:
    def __init__(self, tmp, stick, sku=SKU, vendor="Microsoft Corporation", memory=6144, screen=False, ssd=None):
        self.tmp, self.text, self.seen = tmp, "", 0
        # An SSD that is handed in may be written to, and the firmware keeps its variables between starts.
        self.disks = {p: sha(p) for p in ([] if ssd else [make_ssd(tmp)]) + [stick] * bool(stick)}
        ssd = ssd or f"{tmp}/ssd.img"
        for name in ("serial", "qmp"):
            if os.path.exists(f"{tmp}/{name}"):
                os.remove(f"{tmp}/{name}")
        if not os.path.exists(f"{tmp}/vars.fd"):
            shutil.copyfile("/usr/share/AAVMF/AAVMF_VARS.fd", f"{tmp}/vars.fd")
        self.process = subprocess.Popen([
            "qemu-system-aarch64", "-M", "virt,gic-version=3", "-cpu", "max,pauth-impdef=on", "-accel", "tcg,thread=multi,tb-size=512",
            "-smp", "2", "-m", str(memory), "-display", "none", "-nodefaults", "-no-reboot", "-nic", "none", "-device", "virtio-rng-pci",
            "-drive", f"if=pflash,format=raw,readonly=on,file={FIRMWARE}",
            "-drive", f"if=pflash,format=raw,file={tmp}/vars.fd",
            "-drive", f"if=none,id=ssd,format=raw,file={ssd}", "-device", "nvme,drive=ssd,serial=ssd",
            "-device", "qemu-xhci,id=xhci",
            *(["-drive", f"if=none,id=stick,format=raw,file={stick}", "-device", "usb-storage,drive=stick,id=usbstick,bootindex=1"] if stick else []),
            "-smbios", f"type=1,manufacturer={vendor},product=Test,sku={sku}",
            "-serial", f"unix:{tmp}/serial,server=on,wait=on", "-qmp", f"unix:{tmp}/qmp,server=on,wait=off",
            *(["-device", "virtio-gpu-pci,id=gpu,xres=1440,yres=960", "-smbios", f"type=11,value={PATIENCE}"] if screen else []),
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

    def prompt(self):
        """Wait for the shell. When sudo ends it throws away what was typed ahead."""
        for _ in range(12):
            self.type("echo READY-$((40+2))\n")
            try:
                self.wait("READY-42", 10)
                return
            except AssertionError:
                pass
        raise AssertionError("the shell does not answer")

    def sh(self, command, seconds=60):
        # Limits inside the machine follow its speed too.
        command = re.sub(r"\btimeout (\d+) ", lambda t: f"timeout {int(int(t[1]) * SPEED)} ", command)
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

    def picture(self, name):
        """Keep what the screen shows."""
        self.qmp("screendump", filename=f"{self.tmp}/screen.png", device="gpu", format="png")
        shutil.copyfile(f"{self.tmp}/screen.png", os.path.join(tempfile.gettempdir(), f"vm-{name}.png"))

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
            "the SSD is there": "lsblk -p /dev/nvme0n1p3",
            "nothing from a disk is mounted": "! grep '^/dev/' /proc/mounts | grep -v '^/dev/loop'",
            "swap only in memory": "grep -q ^/dev/zram0 /proc/swaps && test $(wc -l </proc/swaps) = 2",
            "UEFI variables can be read": "ls /sys/firmware/efi/efivars | grep -q BootOrder",
            "UEFI variables can be written": "sudo efibootmgr --create --disk /dev/nvme0n1 --part 1 --label Test --loader '\\\\x.efi' && "
                "n=$(efibootmgr | sed -nE 's/^Boot(....)\\*? Test.*/\\1/p') && sudo efibootmgr -b $n -B && ! efibootmgr | grep Test",
            "the clock is read": f"test $(($(date +%s) - {int(time.time())})) -ge 0 && test $(($(date +%s) - {int(time.time())})) -lt 7200",
            "Windows' clock is left alone": "timedatectl show -p LocalRTC | grep yes",
            "root and alarm cannot log in": "! getent passwd alarm && sudo passwd -S root | grep -q ' L'",
            "nothing listens for logins": "! pgrep sshd",
            "detection refuses this machine": "surface-x2-detect 2>&1 | tee /dev/stderr | grep -qi 'panel'; test ${PIPESTATUS[0]} = 1",
            "the health check reports the wrong machine": "surface-x2-check >/tmp/check; test $? = 1 && grep '^FAIL  device tree: booted with' /tmp/check",
            "the firewall is on": "sudo ufw status verbose | tee /dev/stderr | grep 'deny (incoming)'",
            "Wi-Fi power saving is off": "NetworkManager --print-config | grep -x 'wifi.powersave=2'",
            "memory is compressed once, large pages on request": "grep N /sys/module/zswap/parameters/enabled && "
                "grep '\\[madvise\\]' /sys/kernel/mm/transparent_hugepage/enabled",
            "programs run at the lowest speed of the balanced profile": "sleep 2; uclampset -p $$ | tee /dev/stderr | grep -q 'min: 768'",
            "no failed services": "systemctl is-system-running --wait; systemctl list-units --failed --plain --no-legend >/tmp/failed && cat /tmp/failed && ! grep . /tmp/failed",
        }
        checks |= {
            "GNOME runs for the live user": "timeout 600 sh -c 'until pgrep -u live -x gnome-shell; do sleep 5; done' && sleep 60 && pgrep -u live -x gnome-shell || "
                "{ sudo journalctl -b --no-pager -p warning | tail -60; sudo journalctl -b --no-pager -u gdm | tail -30; sudo coredumpctl list --no-pager; ps -eo etimes,time,user,comm | grep -E 'gdm|gnome|Xwayland'; "
                "loginctl list-sessions --no-pager; free -m; echo \"up $(cut -d. -f1 /proc/uptime) s, load $(cat /proc/loadavg), gdm $(systemctl is-active gdm), crashes $(sudo coredumpctl list --no-legend 2>/dev/null | wc -l)\"; false; }",
            "GNOME takes the plug-in for the scrolling speed": "ls /usr/lib/libinput/plugins/50-surface-x2-scroll-speed.lua && ! sudo journalctl -b --no-pager | grep 'plugin bug:'",
            "keys repeat as in Omarchy, and the cover locks on the charger":
                "gsettings get org.gnome.desktop.peripherals.keyboard delay | grep -w 250 && "
                "busctl get-property org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager HandleLidSwitchExternalPower | grep lock",
            "English has a Latin font": "fc-match sans-serif:lang=en family | grep -vE 'Arabic|CJK|Urdu'",
            "GNOME does not suspend, lock or mount by itself":
                "gsettings get org.gnome.settings-daemon.plugins.power sleep-inactive-battery-type | grep nothing && "
                "gsettings get org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type | grep nothing && "
                "gsettings get org.gnome.desktop.screensaver lock-enabled | grep false && "
                "gsettings get org.gnome.desktop.media-handling automount | grep false",
            "the installer stops without a yes": "{ ! echo no | sudo surface-x2-install 2>&1; } | tee /dev/stderr | grep 'nothing was changed'",
        }
        # Only the desktop may change the profile, not this console, so the user's service manager asks, as for GNOME's slider.
        checks["the lowest speed follows the power profile"] = (
            "floor() { for i in $(seq 90); do uclampset -p $$ | grep -q \"min: $1\\b\" && return; sleep 1; done; uclampset -p $$; return 1; }; "
            "profile() { systemd-run --user --wait --pipe --collect -q powerprofilesctl set $1; }; "
            "profile power-saver && floor 0 && profile balanced && floor 768")
        checks["no failed services"] = checks.pop("no failed services")
        bad = []
        for name, command in checks.items():
            status, output = m.sh(command, 900)
            print(f"  {'ok  ' if status == 0 else 'FAIL'} {name}" + ("" if status == 0 else f": {output.strip()[-300:]}"), flush=True)
            if status:
                bad.append(name)
        m.picture("live")
        assert not bad, ", ".join(bad)
        m.type("sudo poweroff\n")
        m.wait_for_end(300)
    finally:
        m.stop()
    assert not permanent_variables(tmp), "the start wrote systemd's variable"


def install_beside(tmp, out):
    """Install into free space beside Windows, encrypted, and start the result. Windows stays as it is."""
    installed(tmp, out, "beside", "open sesame")


def install_erase(tmp, out):
    """Erase the disk, install without encryption, and start the result."""
    installed(tmp, out, "erase", None)


def installed(tmp, out, way, passphrase):
    ssd = make_ssd(tmp, 40 << 30)
    before = windows_state(ssd)
    m = Machine(tmp, make_stick(tmp, out), ssd=ssd)
    try:
        boot(m)
        answers = [
            ("All three", "yes"), ("How", way), ("user name", "alex"), ("Password", "secret1"), ("Again", "secret1"),
            ("computer", "testbox"), ("Time zone", "America/Vancouver"), ("Language", ""), ("Keyboard", ""), ("Encrypt", "yes" if passphrase else "no"),
            *([("Passphrase", passphrase), ("Again", passphrase)] if passphrase else []),
            ("Type \"[^\"]*\" to start", "install" if way == "beside" else "erase nvme0n1")]
        for stop in [True, False] if way == "beside" else [False]:
            m.type("sudo surface-x2-install\n")
            for question, answer in answers:
                m.wait(question + ".*: ", 120)
                m.type(answer + "\n")
            if stop:
                # Interrupted twice while it copies: the new partitions go, and nothing else.
                m.wait("4/6", 900)
                time.sleep(5)
                m.type("\x03")
                m.wait("Cleaning up", 120)
                m.type("\x03")
                m.wait("were removed again", 300)
                m.wait("Stopped", 60)
                m.prompt()
                status, output = m.sh("sync; test $(lsblk -nro NAME /dev/nvme0n1 | wc -l) = 4 && ! findmnt /run/surface-x2-target && test ! -e /dev/mapper/root")
                assert status == 0, output
        m.wait("6/6", 1800)
        m.wait("Installed\\. Unplug|surface-x2-install: .*", 1200)
        assert "Installed. Unplug" in m.text, m.text[-1500:]
        m.prompt()
        m.type("sudo poweroff\n")
        m.wait_for_end(300)
    finally:
        m.stop()
    if way == "beside":
        assert windows_state(ssd) == before, "Windows' partitions changed"
    # Now without the stick. The firmware must find the new entry by itself.
    m = Machine(tmp, None, ssd=ssd, screen=True)
    try:
        if passphrase:
            for answer in ("wrong", passphrase):
                m.wait("Enter passphrase", 600)
                time.sleep(5)  # cryptsetup throws away what is typed before it has turned the echo off
                m.type(answer + "\n")
        m.wait("testbox login:", 900)
        m.type("live\n")
        m.wait("Password:", 120)
        m.type("\n")
        m.wait("incorrect", 120)
        m.wait("login:", 120)
        m.type("alex\n")
        m.wait("Password:", 120)
        m.type("secret1\n")
        m.wait(r"\$ ", 180)
        m.sh("stty -echo; PS1=; unset PROMPT_COMMAND; set -o pipefail")
        bad = []
        for name, command in {
            "sudo asks for the password": "! sudo -n true 2>/dev/null && "
                # Asked once: the checks take longer than sudo remembers.
                "echo secret1 | sudo -S sh -c 'echo Defaults timestamp_timeout=-1 >/etc/sudoers.d/test' && echo secret1 | sudo -S -v",
            "it runs from the SSD": f"findmnt -no SOURCE / | grep '{'mapper/root' if passphrase else 'nvme0n1p2'}' && findmnt -no FSTYPE / | grep btrfs && "
                "findmnt /home && findmnt -no FSTYPE /boot | grep vfat",
            "nothing of the live system is left": "! getent passwd live && ! sudo ls /etc/sudoers.d/live /usr/lib/surface-x2/live 2>/dev/null && ! ls -d /home/live",
            "name, time zone, language, Wi-Fi country": "uname -n | grep -x testbox && readlink /etc/localtime | grep Vancouver && locale | grep LANG=en_US.UTF-8 && "
                "locale -a | grep en_US && grep CA /etc/conf.d/wireless-regdom",
            "our entry is first in the firmware's boot order": "efibootmgr | tee /dev/stderr | grep \"^Boot$(efibootmgr | sed -nE 's/BootOrder: (....).*/\\1/p').* Arch Linux ARM\"",
            "the GNOME login screen is up": "timeout 900 sh -c 'until pgrep -x gnome-shell; do sleep 5; done' && systemctl is-active gdm",
            "the login screen does not open the speakers, and its user may": "u=$(ps -o user:32= -C gnome-shell | head -1) && test \"$u\" != alex && sudo test -d /run/gdm/home/$u && "
                "! pgrep -u $u 'pipewire|wireplumber' && systemctl --user is-active pipewire.socket pipewire-pulse.socket",
            "the image that started was kept": "timeout 900 sh -c 'until sudo test -e /boot/EFI/Linux/arch-surface-x2.efi.good; do sleep 5; done' && sudo cmp /boot/EFI/Linux/arch-surface-x2.efi /boot/EFI/Linux/arch-surface-x2.efi.good",
            "the clock follows Windows only beside it": f"timedatectl show -p LocalRTC | grep {'yes' if way == 'beside' else 'no'}",
            "the boot image can be built again": "sudo surface-x2-update-boot >/tmp/log 2>&1 || { tail -5 /tmp/log; false; }",
            "the boot image has the audio processor's firmware": "sudo lsinitcpio -l /boot/EFI/Linux/arch-surface-x2.efi | grep surface-pro-12th-edition/qcadsp8480.mbn",
            "the image that worked is in the start menu": "sudo bootctl list 2>/dev/null | tee /dev/stderr | grep 'last boot image that worked'",
            "printing, names of nearby computers, name lookup": "systemctl is-active cups.socket avahi-daemon systemd-resolved && grep mdns_minimal /etc/nsswitch.conf && lpstat -r",
            "the power profile follows the charger": "systemctl is-enabled snapper-cleanup.timer && ls /usr/lib/systemd/user/gnome-session@gnome.target.wants/surface-x2-power-source.service",
            "Omarchy's settings hold": "test $(ulimit -n -H) -ge 524288 && systemctl show -p DefaultTimeoutStopUSec | grep =5s && "
                "ls /dev/ntsync && systemctl show -p UserTasksMax user-$(id -u).slice && grep -c 'deny=10' /etc/pam.d/system-auth | grep 2",
            "the folders lie on subvolumes of their own": "findmnt -no FSROOT /var/log | grep -x /@log && findmnt -no FSROOT /var/cache/pacman/pkg | grep -x /@pkg && findmnt -no FSROOT /.snapshots | grep -x /.snapshots",
            "temporary files are on the disk, for everyone, and go at each start": "findmnt -no FSROOT,OPTIONS /tmp | tee /dev/stderr | grep '^/@tmp .*nosuid,nodev' && test $(stat -c %a /tmp) = 1777 && "
                "systemd-tmpfiles --cat-config | grep -Fx 'R! /tmp/*'",
            "no service failed to keep it": "systemctl show -p Result surface-x2-boot-good | grep success",
            "the firewall is on": "sudo ufw status verbose | tee /dev/stderr | grep 'deny (incoming)'",
            "Wi-Fi power saving is off": "NetworkManager --print-config | grep -x 'wifi.powersave=2'",
            "memory is compressed once, large pages on request": "grep N /sys/module/zswap/parameters/enabled && "
                "grep '\\[madvise\\]' /sys/kernel/mm/transparent_hugepage/enabled",
            "encryption is set up for an SSD": "sudo cryptsetup status root | tee /tmp/crypt; ! grep -q LUKS /tmp/crypt || { grep -E 'sector size: +4096' /tmp/crypt && grep no_read_workqueue /tmp/crypt && grep no_write_workqueue /tmp/crypt; }",
            "it sleeps only when asked to": "awake() { for s in sleep-inactive-ac-type sleep-inactive-battery-type; do gsettings get org.gnome.settings-daemon.plugins.power $s | grep nothing || return; done; } && awake && "
                "gsettings get org.gnome.settings-daemon.plugins.power power-button-action | grep interactive",
            "memory settings follow the size of the memory": "sysctl -n vm.swappiness | grep -x 100 && grep '\\[zstd\\]' /sys/block/zram0/comp_algorithm",
            "the file system is healthy": "sudo btrfs device stats --check /",
            "no failed services": "systemctl is-system-running --wait; systemctl list-units --failed --plain --no-legend >/tmp/failed && cat /tmp/failed && ! grep . /tmp/failed",
        }.items():
            status, output = m.sh(command, 1200)
            print(f"  {'ok  ' if status == 0 else 'FAIL'} {way}: {name}" + ("" if status == 0 else f": {output.strip()[-400:]}"), flush=True)
            bad += [name] * (status != 0)
        m.picture(way)
        assert not bad, ", ".join(bad)
        if way == "erase":
            # A broken update: the copy that worked starts instead, and can repair it.
            status, output = m.sh("sudo sha256sum /boot/EFI/Linux/arch-surface-x2.efi.good | cut -c1-64 >~/good && sudo truncate -s 100000 /boot/EFI/Linux/arch-surface-x2.efi && "
                                  "sudo bootctl set-oneshot previous.conf && sync")
            assert status == 0, output
            m.type("sudo poweroff\n")
            m.wait_for_end(300)
            m.stop()
            m = Machine(tmp, None, ssd=ssd, screen=True)
            log_in(m)
            status, output = m.sh("sudo bootctl status 2>/dev/null | grep -A3 'Current Boot Loader Entry\\|Current Entry' ; "
                                  "timeout 900 sh -c 'while systemctl is-active -q surface-x2-boot-good || systemctl list-jobs | grep -q boot-good; do sleep 5; done'; "
                                  "sudo surface-x2-update-boot && test $(sudo stat -c %s /boot/EFI/Linux/arch-surface-x2.efi) -gt 9999999 && "
                                  "sudo sha256sum /boot/EFI/Linux/arch-surface-x2.efi.good | cut -c1-64 | cmp - ~/good", 1200)
            print(f"  {'ok  ' if status == 0 else 'FAIL'} {way}: the copy that worked starts and repairs a broken boot image", flush=True)
            assert status == 0, output
            m = snapshots(tmp, m, ssd)
        m.type("sudo poweroff\n")
        m.wait_for_end(300)
    finally:
        m.stop()
    if way == "beside":
        assert windows_state(ssd) == before, "Windows' partitions changed"


def log_in(m):
    m.wait("testbox login:", 900)
    m.type("alex\n")
    m.wait("Password:", 120)
    m.type("secret1\n")
    m.wait(r"\$ ", 180)
    m.sh("stty -echo; PS1=; unset PROMPT_COMMAND; set -o pipefail; echo secret1 | sudo -S sh -c 'echo Defaults timestamp_timeout=-1 >/etc/sudoers.d/test'; echo secret1 | sudo -S -v")


def snapshots(tmp, m, ssd):
    """Make one, change the system, start the snapshot, put it back. Returns the last machine."""
    healthy = "systemctl is-system-running --wait; systemctl list-units --failed --plain --no-legend | tee /tmp/failed; ! grep -q . /tmp/failed"

    def step(name, command):
        status, output = m.sh(command, 1200)
        print(f"  {'ok  ' if status == 0 else 'FAIL'} snapshots: {name}" + ("" if status == 0 else f": {output.strip()[-600:]}"), flush=True)
        assert status == 0, name

    def restart():
        m.type("sudo poweroff\n")
        m.wait_for_end(300)
        m.stop()
        new = Machine(tmp, None, ssd=ssd, screen=True)
        log_in(new)
        return new
    step("one is made and is in the start menu",
         "echo before | sudo tee /etc/x2-test >~/mine && sudo touch /var/lib/pacman/db.lck && sudo surface-x2-snapshot create a test; sudo rm /var/lib/pacman/db.lck; "
         "sudo surface-x2-snapshot list && sudo grep -r . /boot/loader/entries/ && "
         "n=$(sudo ls /boot/loader/entries | sed -n 's/^snapshot-\\(.*\\).conf/\\1/p' | sort -n | tail -1) && test -n \"$n\" && echo $n >~/n && "
         "sudo bootctl list 2>/dev/null | grep \"snapshot $n of\"")
    # Also with unsigned drivers refused, as with Secure Boot on.
    step("the system changes afterwards", "echo after | sudo tee /etc/x2-test && echo mine >~/mine && "
         "sudo sed -i '/^options/s/$/ module.sig_enforce=1/' /boot/loader/entries/snapshot-$(cat ~/n).conf && "
         "sudo bootctl set-oneshot snapshot-$(cat ~/n).conf && sync")
    m = restart()
    step("the snapshot starts, in memory", "grep before /etc/x2-test && grep mine ~/mine && findmnt -no FSTYPE / | grep overlay && sudo touch /etc/x2-gone")
    step("it runs with signed drivers only", "grep Y /sys/module/module/parameters/sig_enforce && lsmod | grep -c . && ! sudo dmesg | grep 'Loading of unsigned'")
    step("it runs without failed services", healthy)
    step("it leaves the boot image alone", "! sudo surface-x2-update-boot && ! sudo surface-x2-snapshot create")
    step("it becomes the system", "printf 'restore\\n' | sudo surface-x2-snapshot restore")
    m = restart()
    step("the restored system starts", "grep before /etc/x2-test && grep mine ~/mine && findmnt -no FSROOT / | grep -x /@ && ! ls /etc/x2-gone /var/lib/pacman/db.lck 2>/dev/null && "
         "sudo touch /usr/x2-writable && sudo journalctl --list-boots | tail -n +2 | grep -c .")
    step("it has no failed services", healthy)
    step("it can make the next one", "sudo surface-x2-snapshot create again && for i in 1 2 3 4; do sudo surface-x2-snapshot create more >/dev/null || exit 1; done; "
         "test $(sudo ls /boot/loader/entries | grep -c '^snapshot-') -le 5 && sudo surface-x2-update-boot >/dev/null 2>&1")
    return m


def safe_mode(tmp, out):
    """The second entry ends in a text login and hides the SSD."""
    m = Machine(tmp, make_stick(tmp, out))
    try:
        boot(m, "\x1b[B\r")
        status, output = m.sh("cat /proc/cmdline; grep -qw 'module_blacklist=nvme' /proc/cmdline && ! ls /dev/nvme* && "
                              "! sudo modprobe nvme && ! systemctl is-active gdm")
        assert status == 0, output
        status, output = m.sh("printf 'yes\\n' | sudo surface-x2-install")
        assert status == 1 and "no internal disk is free" in output, output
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
        status, output = m.sh("! grep '^/dev/' /proc/mounts")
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


CASES = {f.__name__: f for f in (live, install_beside, install_erase, safe_mode, fallback, damaged_kernel, missing_hash, wrong_model, wrong_vendor, damaged, missing, shipped_image, direct_start)}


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
