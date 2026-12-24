import collections
import hashlib
import importlib.util
import os
import shutil
from unittest import mock

from common import REPO, Case

spec = importlib.util.spec_from_file_location("usb_files", os.path.join(REPO, "tools/usb-files.py"))
usb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(usb)

CMDLINE = "clk_ignore_unused module_blacklist=nvme panic=30 loglevel=5 console=tty0"


class UsbFiles(Case):
    def setUp(self):
        super().setUp()
        self.stick = self.files("stick", "20260101-oled")
        usb.write_menu(os.path.join(self.stick, "surface-x2"))

    def files(self, name, version, cmdline=CMDLINE):
        self.write(f"{name}/EFI/BOOT/BOOTAA64.EFI", "grub")
        sums = ""
        for f, data in {"cmdline": cmdline + "\n", "linux.efi": "uki " + version, "packages.txt": "a 1\n",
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
                         ["20260101-oled", "20260202-oled", "grub.cfg"])

    def test_going_back(self):
        usb.main(["update", self.files("new", "20260202-oled"), self.stick])
        usb.main(["menu", self.stick, "20260101-oled"])
        menu = self.menu()
        self.assertLess(menu.index("20260101-oled"), menu.index("20260202-oled"))

    def test_every_entry_hides_the_internal_ssd(self):
        lines = [l for l in self.menu().splitlines() if "linux.efi" in l]
        self.assertEqual(len(lines), 3)
        for line in lines:
            self.assertRegex(line, r"module_blacklist=nvme[, ]")

    def test_menu_starts_nothing_on_another_computer(self):
        menu = self.menu()
        guard = menu.index('if [ -n "$supported" ]; then')
        self.assertTrue(guard < menu.index("linux.efi") < menu.rindex("linux.efi") < menu.index("\nelse\n"))

    def test_command_line_without_ssd_protection(self):
        new = self.files("new", "20260202-oled", "console=tty0")
        shutil.copytree(new + "/surface-x2/20260202-oled", self.stick + "/surface-x2/20260202-oled")
        self.fails("does not hide the internal SSD", "menu", self.stick)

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
        self.assertEqual(sorted(os.listdir(self.stick + "/surface-x2")), ["20260202-oled", "grub.cfg"])
