import os
import resource
import stat

from common import SUPPORT, Case

MKUKI = os.path.join(SUPPORT, "bin/surface-x2-mkuki")
ARM64 = bytes(56) + b"ARM\x64" + bytes(64)
DTB = b"\xd0\x0d\xfe\xed" + bytes(60)

MKINITCPIO = """#!/bin/bash
[[ -z ${FAIL_INITRD:-} ]] || { echo broken >&2; exit 1; }
while (($#)); do [[ $1 == -g ]] && echo initrd >"$2"; shift; done
"""
# "build" writes the arguments it got; "inspect" lists the sections.
UKIFY = """#!/bin/bash
if [[ $1 == inspect ]]; then echo ".linux:"; echo ".initrd:"; echo ".uname:"; echo ".cmdline:"
  grep -q -- --devicetree "$2" && [[ -z ${NO_DTB:-} ]] && echo ".dtb:"; exit 0; fi
[[ -z ${FAIL_UKIFY:-} ]] || exit 1
for a; do [[ $a == --output=* ]] && out=${a#*=}; done
printf '%s\\n' "$@" | grep -v -- --output >"$out"
[[ -z ${BIG:-} ]] || head -c 3000000 /dev/zero >>"$out"
"""


class Mkuki(Case):
    def setUp(self):
        super().setUp()
        for name, text in {"mkinitcpio": MKINITCPIO, "ukify": UKIFY}.items():
            os.chmod(self.write("bin/" + name, text), 0o755)
        self.kernel("7.3.8-1-surface-x2")
        self.out = self.write("esp/linux.efi", b"known good")
        self.esp = os.path.dirname(self.out)

    def kernel(self, release, image=ARM64):
        base = f"modules/{release}/"
        self.write(base + "pkgbase", "linux-surface-x2\n")
        self.write(base + "vmlinuz", image)
        for tree in ("oled", "oled-live", "oled-speakers", "lcd", "lcd-live", "lcd-speakers"):
            self.write(f"{base}dtb/surface-pro-12-{tree}.dtb", DTB)

    def mkuki(self, *args, env=None, **kw):
        path = os.path.join(self.tmp, "bin") + ":" + os.environ["PATH"]
        return self.run_tool("bash", MKUKI, *args, env={
            "PATH": path, "SURFACE_X2_MODULES": os.path.join(self.tmp, "modules"), **(env or {})}, **kw)

    def refuses(self, reason, *args, **kw):
        before = self.tree(self.esp)
        r = self.mkuki(*args, **kw)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(reason, r.stderr)
        self.assertEqual(before, self.tree(self.esp), "a failed build must leave the old image alone")

    def test_builds_and_keeps_the_previous_image(self):
        r = self.mkuki("--panel", "oled", "--output", self.out)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(self.out) as f:
            self.assertIn("surface-pro-12-oled.dtb", f.read())
        with open(self.out + ".old", "rb") as f:
            self.assertEqual(f.read(), b"known good")
        self.assertEqual(sorted(os.listdir(self.esp)), ["linux.efi", "linux.efi.old"])

    def test_repeated_run(self):
        for _ in range(3):
            self.assertEqual(self.mkuki("--panel", "lcd", "--output", self.out).returncode, 0)
        self.assertEqual(sorted(os.listdir(self.esp)), ["linux.efi", "linux.efi.old"])

    def test_each_panel_gets_its_own_tree(self):
        for args, tree in ((["oled"], "oled"), (["lcd"], "lcd"), (["lcd", "--live"], "lcd-live"),
                           (["oled", "--speakers"], "oled-speakers")):
            self.assertEqual(self.mkuki("--panel", *args, "--output", self.out).returncode, 0)
            with open(self.out) as f:
                self.assertIn(f"/surface-pro-12-{tree}.dtb\n", f.read())

    def test_panel_must_be_named(self):
        self.refuses("--panel is required", "--output", self.out)
        self.refuses("unknown panel", "--panel", "auto", "--output", self.out)

    def test_live_system_never_gets_speakers(self):
        self.refuses("cannot be combined", "--panel", "oled", "--live", "--speakers", "--output", self.out)

    def test_wrong_architecture(self):
        self.kernel("7.3.8-1-surface-x2", b"MZ" + bytes(200))
        self.refuses("not an arm64 kernel", "--panel", "oled", "--output", self.out)

    def test_missing_or_damaged_tree(self):
        tree = os.path.join(self.tmp, "modules/7.3.8-1-surface-x2/dtb/surface-pro-12-oled.dtb")
        self.write(tree, b"junk" * 9)
        self.refuses("not a device tree", "--panel", "oled", "--output", self.out)
        os.remove(tree)
        self.refuses("is missing", "--panel", "oled", "--output", self.out)

    def test_missing_kernel(self):
        self.refuses("vmlinuz is missing", "--panel", "oled", "--kernel", "9.9", "--output", self.out)
        self.refuses("invalid kernel", "--panel", "oled", "--kernel", "../x", "--output", self.out)

    def test_two_kernels_need_a_choice(self):
        self.kernel("7.3.9-1-surface-x2")
        self.refuses("found 2", "--panel", "oled", "--output", self.out)
        r = self.mkuki("--panel", "oled", "--kernel", "7.3.9-1-surface-x2", "--output", self.out)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_failed_initramfs(self):
        self.refuses("mkinitcpio failed", "--panel", "oled", "--output", self.out, env={"FAIL_INITRD": "1"})

    def test_failed_ukify(self):
        self.refuses("ukify failed", "--panel", "oled", "--output", self.out, env={"FAIL_UKIFY": "1"})

    def test_image_without_tree_is_rejected(self):
        self.refuses("no .dtb section", "--panel", "oled", "--output", self.out, env={"NO_DTB": "1"})

    def test_disk_full(self):
        # A file size limit fails the final copy the way a full disk does.
        limit = 1000000
        self.refuses("", "--panel", "oled", "--output", self.out, env={"BIG": "1"},
                     preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit)))

    def test_devices_links_and_folders_are_refused(self):
        self.refuses("refusing to write", "--panel", "oled", "--output", "/dev/null")
        self.assertTrue(stat.S_ISCHR(os.stat("/dev/null").st_mode))
        link = os.path.join(self.esp, "link.efi")
        os.symlink(self.out, link)
        self.refuses("refusing to write", "--panel", "oled", "--output", link)
        self.refuses("not a regular file", "--panel", "oled", "--output", self.esp)
        self.refuses("not a writable directory", "--panel", "oled", "--output", self.tmp + "/none/x.efi")
