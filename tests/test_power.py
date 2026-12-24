import os
import unittest

from common import SUPPORT, Case

TOOL = SUPPORT + "/upstream/omarchy-powerprofiles-floor"


class Power(Case):
    """Omarchy's script, with the commands it calls replaced."""

    def setUp(self):
        super().setUp()
        self.log = self.write("log")
        self.profile = self.write("profile", "balanced\n")
        for name, text in {
            "loginctl": "echo ' 1000 live'",
            "pgrep": 'test "$1 $2" = "-U 1000" && echo 41 && echo 42',
            "powerprofilesctl": f'test "$1" = get && cat {self.profile}',
            "uclampset": f'echo "$@" >>{self.log}',
            "dbus-monitor": "echo first; echo 'method return'; echo 'signal sender=x; member=SessionNew'; echo 'signal sender=x; member=PropertiesChanged'",
        }.items():
            os.chmod(self.write("bin/" + name, f"#!/bin/sh\n{text}\n"), 0o755)

    def calls(self, *args, status=0):
        open(self.log, "w").close()
        r = self.run_tool(TOOL, *args, env={"PATH": f"{self.tmp}/bin:/usr/bin:/bin"})
        self.assertEqual(r.returncode, status, r.stderr)
        with open(self.log) as f:
            return f.read().splitlines()

    def test_floor_of_each_profile(self):
        for name, floor in {"performance": 1024, "balanced": 768, "power-saver": 0}.items():
            self.write("profile", name + "\n")
            self.assertEqual(self.calls("apply"), [f"-m {floor} -a -p 41", f"-m {floor} -a -p 42"])

    def test_follows_logins_and_profile_changes(self):
        self.assertEqual(self.calls("monitor", status=1), ["-m 768 -a -p 41", "-m 768 -a -p 42"] * 3)

    def test_release(self):
        self.assertEqual(self.calls("release"), ["-m 0 -a -p 41", "-m 0 -a -p 42"])


if __name__ == "__main__":
    unittest.main()
