import collections
import hashlib
import importlib.util
import os
import shutil
import subprocess
import unittest
from unittest import mock

from common import REPO, Case

spec = importlib.util.spec_from_file_location("usb_files", os.path.join(REPO, "tools/usb-files.py"))
usb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(usb)

CMDLINE = "clk_ignore_unused panic=30 loglevel=5 console=tty0"


class UsbFiles(Case):
    def setUp(self):
        super().setUp()
        self.stick = self.files("stick", "20260101-oled")
        usb.write_menu(os.path.join(self.stick, "surface-x2"))

    def files(self, name, version, cmdline=CMDLINE):
        self.write(f"{name}/EFI/BOOT/BOOTAA64.EFI", "grub")
        self.write(f"{name}/surface-x2/loader.sha256", hashlib.sha256(b"grub").hexdigest() + "  EFI/BOOT/BOOTAA64.EFI\n")
        sums = ""
        for f, data in {"boot.sha256": hashlib.sha256(f"uki {version}".encode()).hexdigest() + "  linux.efi\n", "cmdline": cmdline + "\n", "linux.efi": "uki " + version, "packages.txt": "a 1\n",
                        "root.erofs": "root " + version * 100}.items():
            self.write(f"{name}/surface-x2/{version}/{f}", data)
            sums += f"{hashlib.sha256(data.encode()).hexdigest()}  {f}\n"
        self.write(f"{name}/surface-x2/{version}/SHA256SUMS", sums)
        return os.path.join(self.tmp, name)

    def menu(self):
        with open(os.path.join(self.stick, "surface-x2/grub.cfg")) as f:
            return f.read()

    def fails(self, reason, *args):
        before = self.tree(self.stick)
        with self.assertRaises(SystemExit) as e:
            usb.main(list(args))
        self.assertIn(reason, str(e.exception))
        self.assertEqual(before, self.tree(self.stick), "a refused command must not change the stick")

    def test_update_keeps_the_old_version(self):
        usb.main(["update", self.files("new", "20260202-oled"), self.stick])
        usb.main(["verify", self.stick])
        menu = self.menu()
        self.assertLess(menu.index("20260202-oled"), menu.index("20260101-oled"))
        self.assertEqual(sorted(os.listdir(self.stick + "/surface-x2")),
                         ["20260101-oled", "20260202-oled", "grub.cfg", "loader.sha256"])
        self.assertIn("set fallback=3\n", menu)

    def test_damaged_loader_or_menu(self):
        usb.main(["verify", self.stick])
        self.write("stick/EFI/BOOT/BOOTAA64.EFI", "grob")
        self.fails("BOOTAA64.EFI is damaged", "verify", self.stick)
        self.write("stick/EFI/BOOT/BOOTAA64.EFI", "grub")
        self.write("stick/surface-x2/grub.cfg", self.menu().replace("clk_ignore_unused", "quiet", 1))
        self.fails("the menu does not match", "verify", self.stick)

    def test_update_checks_before_it_copies(self):
        new = self.files("new", "20260202-oled")
        self.write("new/surface-x2/20260202-oled/root.erofs", "other")
        with mock.patch.object(usb.shutil, "copyfile", side_effect=AssertionError("copied")):
            self.fails("is damaged", "update", new, self.stick)

    def test_menu_cannot_be_written_after_an_update(self):
        with mock.patch.object(usb, "write_menu", side_effect=OSError("pulled out")), self.assertRaises(SystemExit) as e:
            usb.main(["update", self.files("new", "20260202-oled"), self.stick])
        self.assertIn("menu STICK 20260202-oled", str(e.exception))
        usb.main(["menu", self.stick, "20260202-oled"])
        usb.main(["verify", self.stick])

    def test_menu_is_replaced_in_one_step(self):
        before = self.menu()
        with mock.patch.object(usb.os, "replace", side_effect=OSError("pulled out")), self.assertRaises(SystemExit):
            usb.main(["menu", self.stick])
        self.assertEqual(self.menu(), before)
        usb.main(["menu", self.stick])
        self.assertNotIn("grub.cfg.new", os.listdir(self.stick + "/surface-x2"))

    def test_remove_keeps_an_intact_version_and_the_chosen_default(self):
        for v in ("20260202-oled", "20260303-oled"):
            usb.main(["update", self.files(v, v), self.stick])
        usb.main(["menu", self.stick, "20260101-oled"])
        usb.main(["remove", self.stick, "20260202-oled"])
        self.assertLess(self.menu().index("20260101-oled"), self.menu().index("20260303-oled"))
        self.write("stick/surface-x2/20260303-oled/root.erofs", "bad")
        self.fails("no other version on the stick is intact", "remove", self.stick, "20260101-oled")

    def test_remove_writes_the_menu_first(self):
        usb.main(["update", self.files("new", "20260202-oled"), self.stick])
        with mock.patch.object(usb.os, "rename", side_effect=OSError("pulled out")), self.assertRaises(SystemExit):
            usb.main(["remove", self.stick, "20260101-oled"])
        self.assertNotIn("20260101-oled", self.menu())

    def test_going_back(self):
        usb.main(["update", self.files("new", "20260202-oled"), self.stick])
        usb.main(["menu", self.stick, "20260101-oled"])
        menu = self.menu()
        self.assertLess(menu.index("20260101-oled"), menu.index("20260202-oled"))

    def test_safe_entries_hide_the_internal_ssd(self):
        for cmdline in (CMDLINE, CMDLINE + " module_blacklist=nvme"):  # the second as in images made before
            self.write("stick/surface-x2/20260101-oled/cmdline", cmdline + "\n")
            usb.main(["menu", self.stick])
            first, *safe = [l for l in self.menu().splitlines() if "linux.efi" in l]
            self.assertNotIn("nvme,", first)
            self.assertEqual(len(safe), 2)
            for line in safe:
                self.assertRegex(line, r" module_blacklist=nvme systemd.unit=multi-user.target\b")
                self.assertEqual(line.count("module_blacklist="), 1)

    def test_menu_starts_nothing_on_another_computer(self):
        menu = self.menu()
        guard = menu.index('if [ -n "$supported" ]; then')
        self.assertTrue(guard < menu.index("linux.efi") < menu.rindex("linux.efi") < menu.index("\nelse\n"))

    def test_command_line_injection(self):
        new = self.files("new", "20260202-oled", CMDLINE + "\n}\nreboot")
        shutil.copytree(new + "/surface-x2/20260202-oled", self.stick + "/surface-x2/20260202-oled")
        self.fails("unexpected characters", "menu", self.stick)

    def test_damaged_update(self):
        new = self.files("new", "20260202-oled")
        self.write("new/surface-x2/20260202-oled/root.erofs", "junk")
        self.fails("is damaged", "update", new, self.stick)

    def test_incomplete_update(self):
        new = self.files("new", "20260202-oled")
        os.remove(new + "/surface-x2/20260202-oled/linux.efi")
        self.fails("found 0", "update", new, self.stick)

    def test_swapped_folders(self):
        """An older version must not go into the folder with the new build."""
        old = self.files("old", "20251231-oled")
        self.fails("Are the two folders swapped", "update", old, self.stick)
        for version in ("20260101.2-oled", "20260101.10-oled"):
            usb.main(["update", self.files("new" + version, version), self.stick])
        self.fails("Are the two folders swapped", "update", self.files("same", "20260101.3-oled"), self.stick)

    def test_new_loader_is_mentioned(self):
        new = self.files("new", "20260202-oled")
        self.write("new/EFI/BOOT/BOOTAA64.EFI", "grub 2")
        with mock.patch("builtins.print") as said:
            usb.main(["update", new, self.stick])
        self.assertIn("keeps its own EFI/BOOT/BOOTAA64.EFI", str(said.call_args_list))

    def test_menu_checks_the_boot_image_before_starting_it(self):
        menu = self.menu()
        self.assertEqual(menu.count("linux.efi clk"), 3)
        for block in menu.split("menuentry ")[1:4]:
            steps = [block.index(s) for s in (
                "set whole=\n", "if [ -s /surface-x2/20260101-oled/boot.sha256 ]; then",
                "if hashsum --hash=sha256 --check=/surface-x2/20260101-oled/boot.sha256 --prefix=/surface-x2/20260101-oled; then set whole=1; fi",
                'if [ "$whole" = "1" ]; then\n    linux ')]
            self.assertEqual(steps, sorted(steps))

    @unittest.skipUnless(shutil.which("grub-script-check"), "needs grub-script-check")
    def test_grub_understands_the_menu(self):
        usb.main(["update", self.files("new", "20260202-oled"), self.stick])
        for path in (self.stick + "/surface-x2/grub.cfg", f"{REPO}/image/grub-early.cfg"):
            r = subprocess.run(["grub-script-check", path], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_hash_for_the_menu_must_match(self):
        name = "stick/surface-x2/20260101-oled/"
        wrong = "0" * 64 + "  linux.efi\n"
        with open(os.path.join(self.tmp, name, "SHA256SUMS")) as f:
            sums = f.read()
        self.write(name + "boot.sha256", wrong)
        self.write(name + "SHA256SUMS", hashlib.sha256(wrong.encode()).hexdigest() + sums[64:])
        self.fails("boot.sha256 does not match", "verify", self.stick)

    def test_other_panel(self):
        self.fails("another panel", "update", self.files("new", "20260202-lcd"), self.stick)

    def test_same_version_twice(self):
        self.fails("already on the stick", "update", self.files("new", "20260101-oled"), self.stick)

    def test_full_stick(self):
        usage = collections.namedtuple("usage", "total used free")(1, 1, 0)
        with mock.patch.object(shutil, "disk_usage", return_value=usage):
            self.fails("not enough space", "update", self.files("new", "20260202-oled"), self.stick)

    def test_write_error_half_way(self):
        real, calls = shutil.copyfile, []

        def copy(src, dst):
            calls.append(dst)
            if len(calls) == 3:
                raise OSError(28, "No space left on device")
            return real(src, dst)

        with mock.patch.object(shutil, "copyfile", copy):
            self.fails("No space left", "update", self.files("new", "20260202-oled"), self.stick)

    def test_corruption_while_copying(self):
        real = shutil.copyfile

        def copy(src, dst):
            real(src, dst)
            if dst.endswith("root.erofs"):
                with open(dst, "ab") as f:
                    f.write(b"x")

        with mock.patch.object(shutil, "copyfile", copy):
            self.fails("is damaged", "update", self.files("new", "20260202-oled"), self.stick)

    def test_stick_pulled_out_half_way(self):
        # What a crash leaves behind is never offered in the menu.
        self.write("stick/surface-x2/20260202-oled.partial/linux.efi", "half")
        usb.main(["menu", self.stick])
        self.assertNotIn("20260202", self.menu())
        self.fails("interrupted update", "update", self.files("new", "20260202-oled"), self.stick)

    def test_wrong_folder(self):
        new = self.files("new", "20260202-oled")
        other = os.path.dirname(self.write("windows/EFI/Microsoft/bootmgfw.efi", "windows"))
        before = self.tree(os.path.join(self.tmp, "windows"))
        self.fails("does not look like a live stick", "update", new, other)
        self.fails("not a folder", "update", new, "/dev/null")
        self.fails("same folder", "update", new, new)
        self.assertEqual(before, self.tree(os.path.join(self.tmp, "windows")))

    def test_link_as_target(self):
        new = self.files("new", "20260202-oled")
        link = os.path.join(self.tmp, "link")
        os.symlink(self.stick, link)
        self.fails("must not be a link", "update", new, link)

    def test_remove(self):
        self.fails("only version", "remove", self.stick, "20260101-oled")
        usb.main(["update", self.files("new", "20260202-oled"), self.stick])
        extra = self.write("stick/surface-x2/20260101-oled/notes.txt", "mine")
        self.fails("holds other files", "remove", self.stick, "20260101-oled")
        os.remove(extra)
        self.fails("not on the stick", "remove", self.stick, "../..")
        usb.main(["remove", self.stick, "20260101-oled"])
        self.assertNotIn("20260101", self.menu())
        self.assertEqual(sorted(os.listdir(self.stick + "/surface-x2")), ["20260202-oled", "grub.cfg", "loader.sha256"])
