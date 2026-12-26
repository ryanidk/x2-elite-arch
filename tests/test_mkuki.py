import concurrent.futures
import os
import stat
import time

from common import SUPPORT, Case

MKUKI = os.path.join(SUPPORT, "bin/surface-x2-mkuki")
ARM64 = bytes(56) + b"ARM\x64" + bytes(64)
DTB = b"\xd0\x0d\xfe\xed" + bytes(60)

MKINITCPIO = """#!/bin/bash
[[ -z ${FAIL_INITRD:-} ]] || { echo broken >&2; exit 1; }
while (($#)); do
  [[ $1 == -g ]] && echo initrd >"$2"
  [[ $1 == -c && -n ${SEEN:-} ]] && cat "$2" >"$SEEN"
  shift
done
"""
# The tools that write the final file, failing on request.
CAT = """#!/bin/bash
[[ ${FAIL:-} != full || $2 != *uki.efi ]] || { head -c 10 "$2"; echo 'No space left on device' >&2; exit 1; }
[[ ${FAIL:-} != corrupt || $2 != *uki.efi ]] || { echo other; exit 0; }
[[ -z ${SLOW:-} ]] || { touch "$SLOW"; sleep 1; }
exec /bin/cat "$@"
"""
SYNC = """#!/bin/bash
[[ ${FAIL:-} != sync ]] || exit 1
exec /bin/sync "$@"
"""
MV = """#!/bin/bash
[[ ${FAIL:-} != rename || ${!#} == *.old ]] || exit 1
exec /bin/mv "$@"
"""
# "build" writes the arguments it got; "inspect" lists the sections.
UKIFY = """#!/bin/bash
if [[ $1 == inspect ]]; then echo ".linux:"; echo ".initrd:"; echo ".uname:"; echo ".cmdline:"
  grep -q -- --devicetree "$2" && [[ -z ${NO_DTB:-} ]] && echo ".dtb:"; exit 0; fi
[[ -z ${FAIL_UKIFY:-} ]] || exit 1
for a; do [[ $a == --output=* ]] && out=${a#*=}; done
printf '%s\\n' "$@" | grep -v -- --output >"$out"
"""


class Mkuki(Case):
    def setUp(self):
        super().setUp()
        for name, text in {"mkinitcpio": MKINITCPIO, "ukify": UKIFY, "cat": CAT, "sync": SYNC, "mv": MV}.items():
            os.chmod(self.write("bin/" + name, text), 0o755)
        self.kernel("7.3.8-1-surface-x2")
        self.out = self.write("esp/linux.efi", b"known good")
        self.esp = os.path.dirname(self.out)

    def kernel(self, release, image=ARM64):
        base = f"modules/{release}/"
        self.write(base + "surface-x2", "linux-surface-x2 7.3.8-1\n")
        self.write(base + "vmlinuz", image)
        for tree in ("oled", "oled-live", "lcd", "lcd-live"):
            self.write(f"{base}dtb/surface-pro-12-{tree}.dtb", DTB)

    def mkuki(self, *args, env=None, **kw):
        path = os.path.join(self.tmp, "bin") + ":" + os.environ["PATH"]
        return self.run_tool("bash", MKUKI, *args, env={
            "PATH": path, "SURFACE_X2_RUN": self.tmp + "/run", "SURFACE_X2_MODULES": os.path.join(self.tmp, "modules"), **(env or {})}, **kw)

    def refuses(self, reason, *args, **kw):
        before = self.tree(self.esp)
        r = self.mkuki(*args, **kw)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(reason, r.stderr)
        self.assertEqual(before, self.tree(self.esp), "a failed build must leave the old image alone")

    def test_a_normal_user_can_copy_the_image(self):
        self.assertEqual(self.mkuki("--panel", "oled", "--output", self.out).returncode, 0)
        self.assertEqual(stat.S_IMODE(os.stat(self.out).st_mode), 0o644)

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
        for args, tree in ((["oled"], "oled"), (["lcd"], "lcd"), (["lcd", "--live"], "lcd-live")):
            self.assertEqual(self.mkuki("--panel", *args, "--output", self.out).returncode, 0)
            with open(self.out) as f:
                self.assertIn(f"/surface-pro-12-{tree}.dtb\n", f.read())

    def test_panel_must_be_named(self):
        self.refuses("--panel is required", "--output", self.out)
        self.refuses("unknown panel", "--panel", "auto", "--output", self.out)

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

    def test_disk_full_and_bad_writes(self):
        for failure in ("full", "corrupt", "sync"):
            with self.subTest(failure):
                r = self.mkuki("--panel", "oled", "--output", self.out, env={"FAIL": failure})
                self.assertEqual(r.returncode, 1)
                self.assertIn("could not write", r.stderr)
                with open(self.out, "rb") as f:
                    self.assertEqual(f.read(), b"known good")
                self.assertLessEqual(set(os.listdir(self.esp)), {"linux.efi", "linux.efi.old"}, "no half-written files")

    def test_stopped_before_the_last_step(self):
        """The current image is replaced by one rename, so there is always one to start."""
        self.assertNotEqual(self.mkuki("--panel", "oled", "--output", self.out, env={"FAIL": "rename"}).returncode, 0)
        with open(self.out, "rb") as f:
            self.assertEqual(f.read(), b"known good")
        self.assertEqual(sorted(os.listdir(self.esp)), ["linux.efi", "linux.efi.old"])

    def test_leftovers_of_a_power_failure_go(self):
        for name in (".aB3xYz", ".old.aB3xYz", ".good.aB3xYz"):
            self.write(self.out + name, "x")
        self.assertEqual(self.mkuki("--panel", "oled", "--output", self.out).returncode, 0)
        self.assertEqual(sorted(os.listdir(self.esp)), ["linux.efi", "linux.efi.old"])

    def test_good_image_survives_later_builds(self):
        r = self.mkuki("--mark-good", "--output", self.out)
        self.assertEqual(r.returncode, 0, r.stderr)
        for _ in range(3):
            self.assertEqual(self.mkuki("--panel", "oled", "--output", self.out).returncode, 0)
        with open(self.out + ".good", "rb") as f:
            self.assertEqual(f.read(), b"known good")

    def test_an_update_waits_for_the_copy(self):
        copying = os.path.join(self.tmp, "copying")
        with concurrent.futures.ThreadPoolExecutor(1) as pool:
            copy = pool.submit(self.mkuki, "--mark-good", "--output", self.out, env={"SLOW": copying})
            while not os.path.exists(copying):
                time.sleep(0.01)
            self.assertEqual(self.mkuki("--panel", "oled", "--output", self.out).returncode, 0)
        self.assertEqual(copy.result().returncode, 0, copy.result().stderr)
        with open(self.out + ".good", "rb") as f:
            self.assertEqual(f.read(), b"known good")

    def test_an_image_that_has_not_started_is_not_kept(self):
        self.write("run/boot-changed", "")
        self.assertEqual(self.mkuki("--mark-good", "--output", self.out).returncode, 0)
        self.assertEqual(os.listdir(self.esp), ["linux.efi"])

    def test_board_drivers_are_always_added(self):
        seen = os.path.join(self.tmp, "seen")
        for args, first in (([], "/etc/mkinitcpio.conf"), (["--config", self.write("my.conf", "")], self.tmp + "/my.conf")):
            r = self.mkuki("--panel", "oled", *args, "--output", self.out, env={"SEEN": seen})
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(seen) as f:
                lines = f.read().splitlines()
            self.assertEqual(lines[0], f"source {first}")
            self.assertEqual(lines[-1], "source /usr/share/surface-x2/mkinitcpio.conf")

    def test_firmware_for_the_start(self):
        """An installed system starts the audio processor early, as in Omarchy. The live one must not: it resets USB."""
        board = "qcom/glymur/microsoft/surface-pro-12th-edition/"
        names = ("qcom/gen80100_sqe.fw.zst", board + "qcadsp8480.mbn.xz", board + "adsp_dtbs.elf.xz", "ath12k/WCN7850/hw2.0/board.bin.xz")
        for name in names:
            self.write("fw/" + name)
        for live, want in (("", names), ("20260101 1 " + 64 * "a", names[:1])):
            r = self.run_tool("bash", "-c", f'FILES=(); source {SUPPORT}/initcpio/surface-x2.conf; printf "%s\\n" "${{FILES[@]}}"',
                              env={"SURFACE_X2_FIRMWARE": self.tmp + "/fw", "SURFACE_X2_LIVE": live})
            self.assertEqual(sorted(r.stdout.split()), sorted(f"{self.tmp}/fw/{n}" for n in want), r.stderr)

    def test_devices_links_and_folders_are_refused(self):
        self.refuses("refusing to write", "--panel", "oled", "--output", "/dev/null")
        self.assertTrue(stat.S_ISCHR(os.stat("/dev/null").st_mode))
        link = os.path.join(self.esp, "link.efi")
        os.symlink(self.out, link)
        self.refuses("refusing to write", "--panel", "oled", "--output", link)
        self.refuses("not a regular file", "--panel", "oled", "--output", self.esp)
        self.refuses("not a writable directory", "--panel", "oled", "--output", self.tmp + "/none/x.efi")
