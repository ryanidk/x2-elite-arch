import os

from common import SKU, SUPPORT, Case, edid

DETECT = os.path.join(SUPPORT, "bin/surface-x2-detect")


class Detect(Case):
    def detect(self, sysfs):
        before = self.tree()
        r = self.run_tool(DETECT, "--sysfs", sysfs)
        self.assertEqual(before, self.tree(), "detection must not change anything")
        return r

    def accepts(self, sysfs, panel):
        r = self.detect(sysfs)
        self.assertEqual((r.returncode, r.stdout), (0, panel + "\n"), r.stderr)

    def refuses(self, sysfs, reason):
        r = self.detect(sysfs)
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn(reason, r.stderr)

    def test_oled_panels(self):
        for ident in ("SDC423A", "SDC4241"):
            self.accepts(self.tablet(edid(ident)), "oled")

    def test_lcd_panel(self):
        self.accepts(self.tablet(edid("LGD07CF")), "lcd")

    def test_business_sku(self):
        self.accepts(self.tablet(sku="Surface_Pro_for_Business_13in_12th_Ed_Snapdragon_2085"), "oled")

    def test_extension_blocks(self):
        self.accepts(self.tablet(edid("SDC423A", 1)), "oled")

    def test_external_displays_are_ignored(self):
        sysfs = self.tablet(edid("LGD07CF"))
        self.write("sys/class/drm/card0-DP-1/edid", edid("SDC423A"))
        self.write("sys/class/drm/card0-DP-2/edid", b"junk")
        self.accepts(sysfs, "lcd")

    def test_external_display_is_not_the_panel(self):
        sysfs = self.tablet(None)
        self.write("sys/class/drm/card0-DP-1/edid", edid("SDC423A"))
        self.refuses(sysfs, "found 0")

    def test_missing_edid(self):
        sysfs = self.tablet(None)
        os.makedirs(os.path.join(sysfs, "class/drm/card0-eDP-1"))
        self.refuses(sysfs, "cannot read")

    def test_empty_edid(self):
        self.refuses(self.tablet(b""), "empty")

    def test_truncated_edid(self):
        self.refuses(self.tablet(edid("SDC423A")[:100]), "truncated")

    def test_missing_extension(self):
        self.refuses(self.tablet(edid("SDC423A", 1)[:128]), "extension")

    def test_bad_header(self):
        self.refuses(self.tablet(b"\x01" + edid("SDC423A")[1:]), "header")

    def test_bad_checksum(self):
        block = bytearray(edid("SDC423A"))
        block[40] ^= 1
        self.refuses(self.tablet(bytes(block)), "checksum")

    def test_unknown_panel(self):
        # Same maker as the OLED, or same product number: neither is enough.
        for ident in ("SDC423B", "LGD07CE", "LGD423A", "BOE0001"):
            self.refuses(self.tablet(edid(ident)), "unknown panel " + ident)

    def test_two_internal_panels(self):
        sysfs = self.tablet()
        self.write("sys/class/drm/card1-eDP-1/edid", edid("LGD07CF"))
        self.refuses(sysfs, "found 2")

    def test_wrong_generation(self):
        for sku in ("Surface_Pro_11th_Edition_2076", "Surface_Laptop_8th_Edition_2087", SKU + "x", ""):
            self.refuses(self.tablet(sku=sku), "not a supported tablet")

    def test_wrong_vendor(self):
        self.refuses(self.tablet(vendor="LENOVO"), "not a supported tablet")

    def test_no_smbios(self):
        self.write("sys/class/drm/card0-eDP-1/edid", edid("SDC423A"))
        self.refuses(os.path.join(self.tmp, "sys"), "cannot read")

    def test_bad_arguments(self):
        r = self.run_tool(DETECT, "oled")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")
