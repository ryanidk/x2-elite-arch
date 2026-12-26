"""The start menu entries of snapshots. The virtual machine test makes, starts and restores real ones."""
import glob
import hashlib
import os
import subprocess
import unittest

from common import REPO, SUPPORT, Case

KERNEL = "7.3.8-1-surface-x2"


class Snapshot(Case):
    def setUp(self):
        super().setUp()
        self.write("bin/ukify", f"#!/bin/sh\necho '.uname:'\necho '  text:'\necho '    {KERNEL}'\n")
        self.write("bin/stat", '#!/bin/sh\n[ "$1" != -f ] || { echo "${FREE:-999999} * 4096"; exit; }\nexec /usr/bin/stat "$@"\n')
        self.write("bin/snapper", '#!/bin/sh\necho "$@" >>"$LOG"\ncase "$*" in *create*) [ -z "$BROKEN" ] || exit 1; echo 9 ;; esac\n')
        for name in ("ukify", "stat", "snapper"):
            os.chmod(self.tmp + "/bin/" + name, 0o755)
        self.write("boot/EFI/Linux/arch-surface-x2.efi", "image one")
        os.makedirs(self.tmp + "/boot/loader/entries")
        self.write("cmdline", "# note\nroot=UUID=1 rootflags=subvol=/@ rw\nquiet\n")
        self.write("proc/cmdline", "root=UUID=1 rootflags=subvol=/@ rw\n")
        self.write("snapper", "x")

    def snapshot(self, n, kernel=KERNEL, text="before an update"):
        os.makedirs(f"{self.tmp}/snapshots/{n}/snapshot/usr/lib/modules/{kernel}")
        self.write(f"snapshots/{n}/info.xml", f"<snapshot>\n  <description>{text}</description>\n</snapshot>\n")

    def call(self, *args, **env):
        return self.run_tool("bash", f"{SUPPORT}/bin/surface-x2-snapshot", *args, env={
            "SURFACE_X2_TEST": "1", "SURFACE_X2_BOOT": self.tmp + "/boot", "SURFACE_X2_SNAPSHOTS": self.tmp + "/snapshots",
            "SURFACE_X2_RUN": self.tmp + "/run", "SURFACE_X2_CMDLINE": self.tmp + "/cmdline", "SURFACE_X2_PROC": self.tmp + "/proc",
            "SURFACE_X2_SNAPPER": self.tmp + "/snapper", "LOG": self.tmp + "/log", "PATH": f"{self.tmp}/bin:{os.environ['PATH']}", **env})

    def entry(self, n):
        with open(f"{self.tmp}/boot/loader/entries/snapshot-{n}.conf") as f:
            return dict(l.split(" ", 1) for l in f.read().splitlines())

    def images(self):
        out = {}
        for path in glob.glob(self.tmp + "/boot/EFI/surface-x2/*"):
            with open(path) as f:
                out[os.path.basename(path)] = f.read()
        return out

    def test_each_snapshot_keeps_the_image_it_was_made_with(self):
        self.snapshot(1, text="a &amp; b\nx")
        self.snapshot(2)
        self.assertEqual(self.call("sync").returncode, 0)
        first = self.entry(2)
        self.assertEqual(first["options"], "root=UUID=1 rootflags=subvol=/.snapshots/2/snapshot rw quiet systemd.mask=systemd-remount-fs.service")
        self.assertEqual(self.entry(1)["efi"], first["efi"])
        self.assertEqual(list(self.images().values()), ["image one"])
        self.write("boot/EFI/Linux/arch-surface-x2.efi", "image two")
        self.snapshot(3)
        self.assertEqual(self.call("sync").returncode, 0)
        self.assertEqual(self.entry(2), first)
        self.assertEqual(sorted(self.images().values()), ["image one", "image two"])
        # Deleted snapshots take their entry with them, and the image with the last of them.
        for n in (1, 2):
            subprocess.run(["rm", "-r", f"{self.tmp}/snapshots/{n}"], check=True)
        self.assertEqual(self.call("sync").returncode, 0)
        self.assertEqual(list(self.images().values()), ["image two"])
        self.assertEqual(os.listdir(self.tmp + "/boot/loader/entries"), ["snapshot-3.conf"])

    def test_no_entry_that_could_not_start(self):
        self.snapshot(1, kernel="7.3.7-1-surface-x2")
        r = self.call("sync")
        self.assertEqual(r.returncode, 1)
        self.assertIn("another kernel", r.stderr)
        self.assertEqual(os.listdir(self.tmp + "/boot/loader/entries"), [])

    def test_a_full_boot_partition_stops_only_the_entry(self):
        self.snapshot(1)
        r = self.call("sync", FREE="0")
        self.assertIn("nearly full", r.stderr)
        self.assertEqual(self.images(), {})

    def test_other_entries_and_files_stay(self):
        self.write("boot/loader/entries/previous.conf", "title x\n")
        self.write("boot/loader/entries/snapshot-mine.conf", "title x\n")
        before = self.tree(self.tmp + "/boot")
        self.assertEqual(self.call("sync").returncode, 0)
        self.assertEqual(self.tree(self.tmp + "/boot"), before)

    def test_an_update_goes_on_without_a_snapshot(self):
        r = self.call("create", "--hook", "x", BROKEN="1")
        self.assertEqual(r.returncode, 0)
        self.assertIn("WARNING", r.stderr)
        self.assertEqual(self.call("create", "x", BROKEN="1").returncode, 1)

    def test_a_running_snapshot_makes_none(self):
        self.write("proc/cmdline", "root=UUID=1 rootflags=subvol=/.snapshots/3/snapshot rw\n")
        self.assertEqual(self.call("create", "--hook", "x").returncode, 0)
        self.assertEqual(self.call("create", "x").returncode, 1)
        self.assertFalse(os.path.exists(self.tmp + "/log"))

    def test_a_system_without_snapshots(self):
        os.remove(self.tmp + "/snapper")
        self.assertEqual(self.call("sync", "--hook").returncode, 0)
        self.assertEqual(self.call("sync").returncode, 1)


class Omarchy(Case):
    def test_the_list_is_complete_and_true(self):
        """manifests/omarchy.tsv names each of Omarchy's files; those listed as the same must be the same."""
        with open(f"{REPO}/manifests/omarchy.tsv") as f:
            rows = [l.rstrip("\n").split("\t") for l in f if not l.startswith("#")]
        self.assertGreater(len(rows), 1400)
        with open(f"{REPO}/image/packages.list") as f:
            packages = {l.strip() for l in f}
        for what, digest, name, note in rows:
            self.assertIn(what, ("same", "adapted", "replaced", "desktop", "app", "hardware", "unused"), name)
            if what in ("adapted", "replaced", "unused"):
                self.assertTrue(note, f"{name}: why?")
            if what == "same" and digest != "-":
                with open(f"{REPO}/{note}", "rb") as f:
                    self.assertEqual(hashlib.sha256(f.read()).hexdigest()[:16], digest, name)
            if note == "image/packages.list":
                self.assertIn(name, packages)
        # Nothing calls itself Omarchy's that is not in the list, but for the files its scripts write.
        base = f"{REPO}/packages/surface-x2-support/omarchy"
        known, extra = {digest for _, digest, *_ in rows}, set()
        for path in glob.glob(base + "/**", recursive=True, include_hidden=True):
            if os.path.isfile(path):
                with open(path, "rb") as f:
                    if hashlib.sha256(f.read()).hexdigest()[:16] not in known:
                        extra.add(os.path.relpath(path, base))
        self.assertLessEqual(extra, {"README.md", "etc/ssh/ssh_config.d/20-omarchy-keepalive.conf", "usr/lib/modules-load.d/ntsync.conf"})


if __name__ == "__main__":
    unittest.main()
