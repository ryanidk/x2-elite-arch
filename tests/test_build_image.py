"""What image/build-image.sh refuses. Only the last tests need root."""
import os
import shutil
import subprocess
import unittest

from common import REPO, Case

BUILD = os.path.join(REPO, "image/build-image.sh")
TOOLS = ("proot", "qemu-aarch64-static", "mkfs.erofs", "mformat", "mcopy", "sgdisk", "curl")


class BuildImage(Case):
    def setUp(self):
        super().setUp()
        for name in TOOLS:
            os.chmod(self.write("bin/" + name, "#!/bin/sh\necho --kill-on-exit\n"), 0o755)
        for name in ("linux-surface-x2-1-1-aarch64", "surface-x2-support-1-1-aarch64", "mesa-surface-x2-26.3.3-1-aarch64",
                     "omarchy-power-profiles-daemon-0.30-12-aarch64", "qcom-va-driver-1.2.0.r0.gf71edf3-1-aarch64", "iptsd-3.1.2-1-aarch64"):
            self.write(f"packages/{name}.pkg.tar.zst", "")
        self.args = {"--panel": "oled", "--packages": self.tmp + "/packages", "--work": self.tmp + "/work", "--out": self.tmp + "/out"}

    def refuses(self, reason, change=None, **env):
        args = [x for item in {**self.args, **(change or {})}.items() for x in item]
        r = subprocess.run(["bash", BUILD, *args], capture_output=True, text=True, cwd=self.tmp,
                           env={"PATH": f"{self.tmp}/bin:{os.environ['PATH']}", **env})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(reason, r.stderr)
        self.assertFalse(os.path.exists(self.tmp + "/out") and os.listdir(self.tmp + "/out"))

    def test_panel(self):
        self.refuses("--panel must be", {"--panel": "auto"})
        self.refuses("unknown option", {"--device": "/dev/null"})

    def test_folders_of_the_computer(self):
        for option in ("--work", "--out", "--cache"):
            for path in ("/", "/dev/shm/x", "/boot", "/boot/efi", "/usr/x", "/tmp/../etc", "/sys"):
                self.refuses("unusable directory", {option: path})
        self.refuses("unusable directory", {"--work": ""})

    @unittest.skipIf(os.geteuid() == 0, "needs a normal user")
    def test_normal_user(self):
        self.refuses("run this as root")

    @unittest.skipUnless(os.geteuid() == 0, "needs root")
    def test_real_computer(self):
        os.chmod(self.write("bin/systemd-detect-virt", "#!/bin/sh\nexit 1\n"), 0o755)
        if not os.path.exists("/.dockerenv") and not os.path.exists("/run/.containerenv"):
            self.refuses("looks like a real computer")

    @unittest.skipUnless(os.geteuid() == 0 and shutil.which("gpg") and shutil.which("bsdtar"), "needs root, gpg and bsdtar")
    def test_unsigned_base_system(self):
        rootfs = self.write("rootfs.tar.gz", "not signed")
        self.write("rootfs.tar.gz.sig", "nonsense")
        self.refuses("no valid signature", {"--rootfs": rootfs}, X2_ALLOW_HOST="1")
        self.assertFalse([d for d, _, _ in os.walk(self.tmp + "/work") if d.endswith("/root")], "nothing was unpacked")

    @unittest.skipUnless(os.geteuid() == 0, "needs root")
    def test_missing_or_double_package(self):
        self.write("packages/linux-surface-x2-2-1-aarch64.pkg.tar.zst", "")
        self.refuses("expected one linux-surface-x2 package", X2_ALLOW_HOST="1")


if __name__ == "__main__":
    unittest.main()
