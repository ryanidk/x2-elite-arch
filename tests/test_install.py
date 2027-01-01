"""The installer's plans. The virtual machine test runs the whole thing."""
import importlib.machinery
import importlib.util
import os
import re
import signal
import subprocess
import tempfile
import time
import unittest
from unittest import mock

from common import SUPPORT, Case

loader = importlib.machinery.SourceFileLoader("install", os.path.join(SUPPORT, "bin/surface-x2-install"))
install = importlib.util.module_from_spec(importlib.util.spec_from_loader("install", loader))
loader.exec_module(install)
GIB = 1 << 30
IDS = ("AAAA", "BBBB")


def table(*parts, size=512 * GIB, sector=512):
    """A GPT as sfdisk -J prints it, from (first byte, bytes)."""
    return {"label": "gpt", "sectorsize": sector, "firstlba": 34, "lastlba": size // sector - 34, "partitions": [
        {"node": f"/dev/nvme0n1p{n}", "start": a // sector, "size": b // sector, "type": "T", "uuid": f"U{n}", "name": "x"}
        for n, (a, b) in enumerate(parts, 1)]}


def parse(lines, sector=512):
    out = []
    for line in lines.splitlines():
        fields = dict(f.strip().split("=", 1) for f in line.split(","))
        out.append((int(fields["start"]) * sector, int(fields["size"]) * sector, fields["type"]))
    return out


class Plan(Case):
    # Windows' own layout: ESP, reserved, system, and recovery at the end.
    WINDOWS = ((1 << 20, 260 << 20), (261 << 20, 16 << 20), (277 << 20, 300 * GIB), (510 * GIB, GIB))

    def test_space_between_windows_and_its_recovery(self):
        for sector in (512, 4096):
            t = table(*self.WINDOWS, sector=sector)
            start, size = install.free_space(t)
            self.assertEqual((start, start + size), ((277 << 20) + 300 * GIB, 510 * GIB))
            new = parse(install.new_partitions(start, size, sector, IDS), sector)
            self.assertEqual([k for *_, k in new], [install.ESP_TYPE, install.LINUX_TYPE])
            every = sorted([(a, a + b) for a, b in self.WINDOWS] + [(a, a + b) for a, b, _ in new])
            for (_, end), (begin, _) in zip(every, every[1:]):
                self.assertLessEqual(end, begin, "two partitions overlap")
            self.assertEqual(new[-1][0] + new[-1][1], 510 * GIB)

    def test_partitions_that_are_not_in_order_or_not_aligned(self):
        t = table((300 * GIB, 100 * GIB), (34 * 512, 100 * GIB + 512))
        start, size = install.free_space(t)
        self.assertEqual(start % (1 << 20), 0)
        self.assertGreaterEqual(start, 34 * 512 + 100 * GIB + 512)
        self.assertEqual(start + size, 300 * GIB)

    def test_empty_disk(self):
        start, size = install.free_space(table())
        self.assertEqual(start, 1 << 20)
        self.assertLessEqual(start + size, 512 * GIB - 33 * 512)

    def test_full_disk(self):
        start, size = install.free_space(table((1 << 20, 511 * GIB)))
        self.assertLess(size, install.SMALLEST)
        with self.assertRaises(install.Stop):
            install.new_partitions(start, size, 512, IDS)

    def test_changed_partitions_are_noticed(self):
        before = table(*self.WINDOWS)
        after = table(*self.WINDOWS, (400 * GIB, GIB))
        self.assertTrue(install.same_partitions(before, after))
        for key, value in (("start", 1), ("size", 1), ("type", "other"), ("uuid", "other"), ("node", "/dev/nvme0n1p9")):
            changed = table(*self.WINDOWS)
            changed["partitions"][2][key] = value
            self.assertFalse(install.same_partitions(before, changed), key)
        self.assertFalse(install.same_partitions(before, table(*self.WINDOWS[:3])))

    def test_which_disks_are_offered(self):
        def disk(name, **more):
            return {"name": name, "type": "disk", "size": 512 * GIB, "ro": False, "tran": "nvme", "mountpoints": [None], **more}
        part = {"name": "p", "type": "part", "mountpoints": [None]}
        disks = {"blockdevices": [
            disk("/dev/nvme0n1", children=[part]),
            disk("/dev/sda", tran="usb"),
            disk("/dev/nvme1n1", children=[{**part, "mountpoints": ["/run/media/live/Windows"]}]),
            disk("/dev/nvme2n1", children=[{**part, "children": [{"name": "root", "type": "crypt", "mountpoints": [None]}]}]),
            disk("/dev/nvme3n1", size=GIB),
            disk("/dev/nvme4n1", ro=True),
            disk("/dev/zram0", tran=None, mountpoints=["[SWAP]"])]}
        self.assertEqual([d["name"] for d in install.usable_disks(disks)], ["/dev/nvme0n1"])


class Conversation(Case):
    """Nothing may be written before the confirmation."""

    def talk(self, *answers):
        ran = []
        with mock.patch.object(install, "run", side_effect=lambda *a, **k: ran.append(a) or ""), \
                mock.patch("builtins.input", side_effect=answers), mock.patch("builtins.print"), \
                mock.patch.object(install.os, "geteuid", return_value=0), \
                mock.patch.object(install.os.path, "exists", return_value=True), mock.patch.object(install.os.path, "isdir", return_value=True), \
                mock.patch.object(install, "find_panel", return_value="oled"), mock.patch.object(install, "check_battery"), \
                mock.patch.object(install, "choose_disk", return_value={"name": "/dev/nvme0n1", "size": 512 * GIB, "model": "SSD"}), \
                mock.patch.object(install, "read_table", return_value=table(*Plan.WINDOWS)), \
                mock.patch.object(install, "questions", return_value={"user": "a", "passphrase": None}), \
                mock.patch.object(install, "install") as did, mock.patch.object(install.sys, "argv", ["surface-x2-install"]):
            ran_blkid = install.run
            ran_blkid.side_effect = lambda *a, **k: ran.append(a) or ("gpt\n" if a[0] == "blkid" else "")
            try:
                install.main()
            except install.Stop as e:
                return str(e), did, ran
            return None, did, ran

    def test_stops_without_the_exact_words(self):
        for answers in (("no",), ("yes", "quit"), ("yes", "erase", "yes"), ("yes", "erase", "install"), ("yes", "erase", "erase"),
                        ("yes", "beside", "erase nvme0n1"), ("yes", "beside", "")):
            reason, did, ran = self.talk(*answers)
            self.assertIn("nothing was changed", reason, answers)
            did.assert_not_called()
            self.assertLessEqual({a[0] for a in ran}, {"lsblk", "blkid"})

    def test_goes_on_with_them(self):
        for way, words in (("beside", "install"), ("erase", "erase nvme0n1")):
            reason, did, _ = self.talk("yes", way, words)
            self.assertIsNone(reason)
            self.assertEqual(did.call_args[0][:2], ("/dev/nvme0n1", way))

    def test_refuses_outside_the_live_system(self):
        r = subprocess.run(["python3", "-B", os.path.join(SUPPORT, "bin/surface-x2-install")], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, 1)
        self.assertRegex(r.stderr, "run it with sudo|not the live system")


class Partitioning(Case):
    def test_beside_changes_nothing_if_the_disk_is_not_as_it_was(self):
        before, now = table(*Plan.WINDOWS), table(*Plan.WINDOWS, (400 * GIB, GIB))
        with mock.patch.object(install, "read_table", return_value=now), mock.patch.object(install, "run") as run:
            with self.assertRaises(install.Stop):
                install.partition("/dev/nvme0n1", "beside", before, *install.free_space(before), IDS)
            run.assert_not_called()

    def test_beside_never_writes_a_new_table(self):
        t = table(*Plan.WINDOWS)
        with mock.patch.object(install, "read_table", return_value=t), mock.patch.object(install, "run") as run:
            install.partition("/dev/nvme0n1", "beside", t, *install.free_space(t), IDS)
        self.assertEqual(run.call_count, 1)
        self.assertIn("--append", run.call_args[0])
        self.assertNotIn("label", run.call_args[1]["text"])

    def test_clean_up_removes_only_our_partitions(self):
        t = table(*Plan.WINDOWS, (400 * GIB, GIB), (401 * GIB, 40 * GIB))
        t["partitions"][4]["uuid"], t["partitions"][5]["uuid"] = IDS

        def run(*args, **kw):
            self.assertEqual(args[:3], ("sfdisk", "--delete", "/dev/nvme0n1"))
            t["partitions"] = [p for p in t["partitions"] if p["node"] != f"/dev/nvme0n1p{args[3]}"]
        with mock.patch.object(install, "read_table", return_value=t), mock.patch.object(install, "run", side_effect=run), mock.patch("builtins.print"):
            install.remove_ours("/dev/nvme0n1", IDS)
        self.assertEqual([p["uuid"] for p in t["partitions"]], ["U1", "U2", "U3", "U4"])


class CleanUp(Case):
    """What happens to the new partitions when a step fails."""

    def go(self, fail_at, error=install.Stop("no"), way="beside", busy=False):
        t, state = table(*Plan.WINDOWS), {"mounted": False}

        def run(*args, **kw):
            line = " ".join(args)
            self.log.append(line)
            if args[0] == "sfdisk" and "--append" in args:
                t["partitions"] += [{"node": f"/dev/nvme0n1p{n}", "start": 0, "size": 1, "type": "T", "uuid": i} for n, i in zip((5, 6), self.ids)]
            if args[0] == "sfdisk" and "--delete" in args:
                t["partitions"] = [p for p in t["partitions"] if p["node"] != f"/dev/nvme0n1p{args[3]}"]
            if args[0] == "mount":
                state["mounted"] = True
            if args[0] == "umount" and not busy:
                state["mounted"] = False
            if fail_at and re.search(fail_at, line):
                raise error
            return ""
        self.log, self.ids = [], ["AAAA", "BBBB"]
        real = os.path.exists
        with mock.patch.multiple(install, run=run, TARGET=self.tmp, LOWER=self.tmp, read_table=lambda d: t, listen=mock.DEFAULT, configure=mock.DEFAULT,
                                 write=mock.DEFAULT, device_of=lambda i: "/dev/nvme0n1p" + ("5" if i == "aaaa" else "6"),
                                 boot_entry=mock.DEFAULT) as did, \
                mock.patch.object(install.uuid, "uuid4", side_effect=self.ids), mock.patch.object(install.subprocess, "Popen"), \
                mock.patch.object(install.shutil, "rmtree"), mock.patch.object(install.shutil, "copy"), mock.patch.object(install.time, "sleep"), \
                mock.patch.object(install.os, "makedirs"), mock.patch("builtins.open", mock.mock_open()), \
                mock.patch.object(install.os.path, "ismount", side_effect=lambda p: state["mounted"]), \
                mock.patch.object(install.os.path, "exists", side_effect=lambda p: p != "/dev/mapper/root" and real(p)), mock.patch("builtins.print") as said:
            try:
                install.install("/dev/nvme0n1", way, t, *install.free_space(t), {"passphrase": None}, "none")
                self.error = None
            except BaseException as e:
                self.error = e
        self.did, self.said = did, " ".join(str(c.args[0]) for c in said.call_args_list if c.args)
        return [p["uuid"] for p in t["partitions"]]

    def test_every_step_can_fail(self):
        for step in ("mkfs.fat", "mkfs.btrfs", "subvolume", "^cp ", "bootctl", "update-boot", "^sync"):
            for error in (install.Stop("no"), KeyboardInterrupt()):
                self.assertEqual(self.go(step, error), ["U1", "U2", "U3", "U4"], step)
                self.assertIs(self.error, error)
                self.assertIn("were removed again", self.said)
                self.did["boot_entry"].assert_not_called()

    def test_finished_system_is_never_removed(self):
        self.assertEqual(self.go(None, busy=True), ["U1", "U2", "U3", "U4", "AAAA", "BBBB"])
        self.assertIsNone(self.error)
        self.assertIn("complete but still in use", self.said)
        self.assertFalse([c for c in self.log if "--delete" in c])

    def test_partitions_in_use_are_left(self):
        self.assertIn("AAAA", self.go("^cp ", busy=True))
        self.assertIn("still in use", self.said)
        self.assertFalse([c for c in self.log if "--delete" in c])

    def test_erase_removes_nothing_afterwards(self):
        self.go("^cp ", way="erase")
        self.assertFalse([c for c in self.log if "--delete" in c])

    def test_signals_stop_the_work_but_not_the_clean_up(self):
        old = {n: signal.getsignal(n) for n in install.SIGNALS}
        try:
            install.listen(True)
            for number, error in ((signal.SIGINT, KeyboardInterrupt), (signal.SIGHUP, install.Stop), (signal.SIGTERM, install.Stop)):
                with self.assertRaises(error):
                    os.kill(os.getpid(), number)
                    time.sleep(1)
            install.listen(False)
            for number in install.SIGNALS:
                os.kill(os.getpid(), number)
        finally:
            for number, handler in old.items():
                signal.signal(number, handler)


class BootEntry(Case):
    def entry(self, before, after):
        answers = iter((before, "", after))
        with mock.patch.object(install, "run", side_effect=lambda *a, **k: next(answers)), mock.patch("builtins.print"):
            return install.boot_entry("/dev/nvme0n1", "/dev/nvme0n1p5")

    def test_only_a_new_first_entry_counts(self):
        old = "BootOrder: 0000,0001\nBoot0000* Windows Boot Manager\tHD(1)\nBoot0001* Arch Linux ARM\tHD(5)\n"
        self.assertTrue(self.entry(old, old.replace("0000,0001", "0002,0000,0001") + "Boot0002* Arch Linux ARM\tHD(5)\n"))
        self.assertFalse(self.entry(old, old))
        self.assertFalse(self.entry(old, old.replace("0000,0001", "0001,0000")))
        self.assertFalse(self.entry(old, old + "Boot0002* Arch Linux ARM\tHD(5)\n"))


class UpdateBoot(Case):
    def update(self, *args):
        return self.run_tool("bash", f"{SUPPORT}/bin/surface-x2-update-boot", *args, env={
            "SURFACE_X2_CONF": self.tmp + "/boot.conf", "SURFACE_X2_BOOT": self.tmp + "/boot", "SURFACE_X2_CMDLINE": self.tmp + "/cmdline", "SURFACE_X2_RUN": self.tmp + "/run",
            "SURFACE_X2_PROC": self.tmp + "/proc",
            "PATH": f"{self.tmp}/bin:{os.environ['PATH']}"})

    def test_arguments(self):
        os.chmod(self.write("bin/surface-x2-mkuki", "#!/bin/sh\nprintf '<%s>' \"$@\"\n"), 0o755)
        self.write("proc/cmdline", "root=UUID=1 rootflags=subvol=/@ rw\n")
        self.assertEqual(self.update("--hook").returncode, 0, "the live system has no boot image to update")
        self.assertEqual(self.update().returncode, 1)
        self.write("boot.conf", "# x\nPANEL=lcd\n")
        self.write("cmdline", "# note\nroot=UUID=1 rw\nquiet\n")
        self.assertIn("NOT up to date", self.update("--hook").stderr)
        os.makedirs(self.tmp + "/boot/EFI/Linux")
        r = self.update("--hook")
        self.assertEqual(r.stdout, f"<--panel><lcd><--output><{self.tmp}/boot/EFI/Linux/arch-surface-x2.efi><--cmdline><root=UUID=1 rw quiet>")
        self.assertTrue(os.path.exists(self.tmp + "/run/boot-changed"), "an image that has not started is not kept as a good one")
        self.write("proc/cmdline", "root=UUID=1 rootflags=subvol=/.snapshots/3/snapshot rw\n")
        r = self.update("--hook")
        self.assertEqual((r.returncode, r.stdout), (0, ""), "a running snapshot never changes the real boot image")
        self.assertEqual(self.update().returncode, 1)


class Configure(Case):
    def test_desktop_gets_the_keyboard_of_the_start(self):
        with tempfile.NamedTemporaryFile("w") as f:
            f.write("# console layout model variant options\nde\t\tde\tpc105\t-\tterminate:ctrl_alt_bksp\tde-DE\n"
                    "dvorak us pc105 dvorak terminate:ctrl_alt_bksp -\ndvorak us pc105 dvorak-alt-intl x -\n")
            f.flush()
            with mock.patch.object(install, "KEYBOARDS", f.name):
                self.assertEqual("XKBLAYOUT=de\nXKBMODEL=pc105\nXKBOPTIONS=terminate:ctrl_alt_bksp\n", install.desktop_keyboard("de"))
                self.assertIn("XKBVARIANT=dvorak\n", install.desktop_keyboard("dvorak"))
                self.assertEqual("", install.desktop_keyboard("unknown"))

    def test_layout_is_omarchys(self):
        self.assertEqual(install.ESP_SIZE, 2 << 30)
        self.assertEqual(install.SUBVOLUMES, {"@": "/", "@home": "/home", "@log": "/var/log", "@pkg": "/var/cache/pacman/pkg", "@tmp": "/tmp", ".snapshots": "/.snapshots"})
        self.assertRegex(install.HOOKS, r"^base udev omarchy-slim-hwdb .* fsck omarchy-snapshot-overlay$")


if __name__ == "__main__":
    unittest.main()
