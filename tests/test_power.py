import os
import unittest

from common import SUPPORT, Case

TOOL = SUPPORT + "/bin/surface-x2-power"


class Power(Case):
    def setUp(self):
        super().setUp()
        self.log = self.write("log")
        self.state = self.tmp + "/state"
        for name, text in {
            "loginctl": "echo ' 1000 live'",
            "pgrep": 'test "$1 $2" = "-U 1000" && echo 41 && echo 42',
            "uclampset": f'echo "$@" >>{self.log}',
            "dbus-monitor": "echo first; echo 'method return'; echo 'signal sender=x; member=SessionNew'",
        }.items():
            os.chmod(self.write("bin/" + name, f"#!/bin/sh\n{text}\n"), 0o755)

    def tool(self, *args):
        return self.run_tool(TOOL, *args, env={"PATH": f"{self.tmp}/bin:/usr/bin:/bin", "SURFACE_X2_SYS": self.tmp + "/sys",
                                               "SURFACE_X2_STATE": self.state})

    def device(self, name="Surface Platform Profile"):
        self.write("sys/class/platform-profile/platform-profile-0/name", name + "\n")
        return self.write("sys/class/platform-profile/platform-profile-0/profile", "balanced\n")

    def calls(self):
        with open(self.log) as f:
            return f.read().splitlines()

    def read(self, path):
        with open(path) as f:
            return f.read()

    def test_choosing_a_profile(self):
        profile = self.device()
        for name, floor in {"performance": 1024, "balanced-performance": 768, "balanced": 768, "low-power": 0}.items():
            open(self.log, "w").close()
            r = self.tool(name)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(self.read(profile), name + "\n")
            self.assertEqual(self.calls(), [f"-m {floor} -a -p 41", f"-m {floor} -a -p 42"])
            self.assertEqual(self.tool().stdout, name + "\n")

    def test_nothing_is_sent_without_a_choice(self):
        self.device()
        before = self.tree(self.tmp + "/sys")
        self.assertIn("nothing chosen", self.tool().stdout)
        r = self.tool("follow")
        self.assertIn("monitor stopped", r.stderr)
        self.assertEqual(self.calls(), ["-m 768 -a -p 41", "-m 768 -a -p 42"] * 2)  # at the start and at the login
        self.tool("release")
        self.assertEqual(self.calls()[-1], "-m 0 -a -p 42")
        self.assertEqual(self.tree(self.tmp + "/sys"), before)
        self.assertFalse(os.path.exists(self.state))

    def test_refusals(self):
        r = self.tool("performance")
        self.assertIn("no Surface power profiles", r.stderr)
        profile = self.device("Another Vendor")
        self.assertEqual(self.tool("performance").returncode, 1)
        self.device()
        self.assertEqual(self.tool("turbo").returncode, 2)
        self.assertEqual(self.read(profile), "balanced\n")
        self.assertEqual(self.calls(), [])
        self.assertFalse(os.path.exists(self.state))


if __name__ == "__main__":
    unittest.main()
