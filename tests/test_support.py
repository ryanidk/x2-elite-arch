"""The start-up hook, the processor starter, the health check, the firmware list."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time

from common import SETTINGS_OFF, SETTINGS_ON, REPO, SUPPORT, Case, edid

BOARD = "microsoft,surface-pro-12th-edition\0qcom,mahua\0"


class LiveHook(Case):
    def test_only_usb_and_virtual_disks_are_considered(self):
        for path in ("soc@0/a600000.usb/xhci-hcd.1/usb1/1-1/host0/block/sda/sda1",
                     "pci0000:00/0000:00:01.0/virtio0/block/vda/vda1",
                     "soc@0/1bf8000.pci/pci0005:00/0005:01:00.0/nvme/nvme0/nvme0n1/nvme0n1p1",
                     "soc@0/1d84000.ufshc/ufshcd0/block/sdb/sdb1",
                     "soc@0/8804000.mmc/mmc_host/mmc0/block/mmcblk0/mmcblk0p1",
                     "virtual/block/loop0/loop0p1"):
            self.write(f"sys/devices/{path}/partition", "1")
            os.makedirs(self.tmp + "/sys/class/block", exist_ok=True)
            os.symlink(f"../../devices/{path}", f"{self.tmp}/sys/class/block/{os.path.basename(path)}")
        # A whole disk has no "partition" file and is skipped too.
        os.symlink("../../devices/soc@0/a600000.usb/xhci-hcd.1/usb1/1-1/host0/block/sda",
                   f"{self.tmp}/sys/class/block/sda")
        r = self.run_tool("sh", "-c", f". {SUPPORT}/initcpio/live.hook; X2_SYS={self.tmp}/sys x2_partitions")
        self.assertEqual(r.stdout.split(), ["/dev/sda1", "/dev/vda1"], r.stderr)

    def test_it_never_mounts_a_disk_writable(self):
        with open(f"{SUPPORT}/initcpio/live.hook") as f:
            mounts = [l for l in f.read().splitlines() if re.search(r"\bmount\b.*\$dev", l) and "umount" not in l]
        self.assertEqual(len(mounts), 1)
        self.assertIn("-o ro,", mounts[0])


class StartDsp(Case):
    def start(self, compatible, state="offline", wait="0"):
        self.write("proc/device-tree/compatible", compatible)
        for i, name in enumerate(("soccp", "lpass", "cdsp")):
            self.write(f"sys/class/remoteproc/remoteproc{i}/name", name + "\n")
            self.write(f"sys/class/remoteproc/remoteproc{i}/state", state + "\n")
        r = self.run_tool("bash", f"{SUPPORT}/lib/start-dsp", env={
            "SURFACE_X2_SYSFS": self.tmp + "/sys", "SURFACE_X2_PROC": self.tmp + "/proc", "SURFACE_X2_WAIT": wait})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = []
        for i in range(3):
            with open(f"{self.tmp}/sys/class/remoteproc/remoteproc{i}/state") as f:
                out.append(f.read().strip())
        return out

    def test_starts_all_but_the_usb_c_processor(self):
        self.assertEqual(self.start(BOARD), ["offline", "start", "start"])

    def test_waits_for_the_sound_card(self):
        began = time.monotonic()
        self.start(BOARD, wait="5")
        self.assertGreater(time.monotonic() - began, 0.5)
        self.write("proc/asound/card0/id", "x\n")
        began = time.monotonic()
        self.start(BOARD, wait="100")
        self.assertLess(time.monotonic() - began, 5)

    def test_leaves_running_processors_alone(self):
        self.assertEqual(self.start(BOARD, "running"), ["running"] * 3)

    def test_does_nothing_on_another_board(self):
        self.assertEqual(self.start("microsoft,surface-laptop-8-13p8\0"), ["offline"] * 3)


class Check(Case):
    def setUp(self):
        super().setUp()
        self.tablet()
        for path, data in {
            "proc/device-tree/compatible": BOARD,
            "usr/lib/lv2/lsp-plugins.lv2/manifest.ttl": "",
            "usr/share/pipewire/pipewire.conf.d/50-surface-pro-12th-edition-speakers.conf": "",
            "usr/lib/libvulkan_freedreno.so": b"\0Adreno (TM) X2-45\0",
            "usr/lib/libgallium-26.3.3-surface-x2.1.so": b"\0Adreno (TM) X2-45\0",
            "proc/sys/kernel/osrelease": "7.3.8-1-surface-x2\n",
            "proc/self/mounts": "x2-root / overlay rw 0 0\nefivarfs /sys/firmware/efi/efivars efivarfs ro,nosuid 0 0\n",
            "proc/swaps": "Filename Type\n",
            "run/surface-x2/live": "x\n",
            "sys/class/thermal/cooling_device0/type": "cpufreq-cpu0\n",
        }.items():
            self.write(path, data)
        for n in range(24):
            self.zone(n, f"cpu-{n // 12}-{n // 2 % 6}-{n % 2}-thermal", 45)
        self.zone(24, "surface-battery", 30)

    def zone(self, number, name, celsius):
        self.write(f"sys/class/thermal/thermal_zone{number}/type", name + "\n")
        self.write(f"sys/class/thermal/thermal_zone{number}/temp", f"{celsius * 1000}\n")

    def check(self, *args, path=None):
        env = {"SURFACE_X2_ROOT": self.tmp}
        if path:
            env["PATH"] = path + ":" + os.environ["PATH"]
        r = self.run_tool(sys.executable, "-B", f"{SUPPORT}/bin/surface-x2-check", *args, env=env)
        self.assertNotIn("Traceback", r.stderr)
        return r

    def fails(self, text):
        r = self.check()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertRegex(r.stdout, "(?m)^FAIL +" + text)

    def test_crashed_usb_c_processor(self):
        self.write("sys/class/remoteproc/remoteproc0/name", "soccp\n")
        self.write("sys/class/remoteproc/remoteproc0/state", "crashed\n")
        self.fails("USB-C processor: crashed")

    def test_low_battery(self):
        for level, word in (("80", "ok"), ("15", "warn")):
            self.write("sys/class/power_supply/BAT1/capacity", level + "\n")
            self.assertRegex(self.check().stdout, rf"(?m)^{word} +battery level: {level} %")

    def test_good_system(self):
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("matching device tree", r.stdout)
        self.assertRegex(r.stdout, "ok +speakers: behind the limiters.*-18 dB")
        self.write("sys/module/snd_soc_x1e80100/parameters/surface_full_volume", "Y\n")
        self.assertRegex(self.check().stdout, "ok +speakers: behind the limiters.*full volume")

    def test_battery_of_the_pen(self):
        pen = "sys/class/power_supply/hid-0018:04F3:4504.0001-battery/"
        for name, value in (("capacity", "0"), ("scope", "Device"), ("status", "Discharging")):
            self.write(pen + name, value + "\n")
        self.assertRegex(self.check().stdout, "(?m)^info +battery of an accessory: level not known$")
        self.write(pen + "capacity", "9\n")
        self.assertRegex(self.check().stdout, "(?m)^info +battery of an accessory: 9 %$")
        self.assertNotIn("charge now", self.check().stdout)

    def test_fan(self):
        self.assertRegex(self.check().stdout, "(?m)^warn +fan: speed not found$")
        self.write("sys/class/hwmon/hwmon7/fan1_input", "0\n")
        self.assertRegex(self.check().stdout, "(?m)^info +fan: 0 rpm$")

    def test_speakers_without_limiters(self):
        os.remove(self.tmp + "/usr/lib/lv2/lsp-plugins.lv2/manifest.ttl")
        os.rmdir(self.tmp + "/usr/lib/lv2/lsp-plugins.lv2")
        self.fails("speakers: the limiters")

    def test_graphics_driver_from_arch(self):
        self.write("usr/lib/libvulkan_freedreno.so", b"\0Adreno (TM) X2-85\0")
        self.fails("graphics driver libvulkan_freedreno.so: does not know")

    def test_tree_for_the_other_panel(self):
        self.tablet(edid("LGD07CF"))
        self.fails("tablet: lcd panel, but booted the oled")

    def test_safe_mode_cannot_see_the_panel(self):
        os.remove(self.tmp + "/sys/class/drm/card0-eDP-1/edid")
        os.rmdir(self.tmp + "/sys/class/drm/card0-eDP-1")
        self.fails("tablet: expected one internal panel, found 0")
        self.write("proc/cmdline", "quiet module_blacklist=nvme,msm\n")
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertRegex(r.stdout, "warn +tablet: oled device tree")

    def test_unknown_panel(self):
        self.tablet(edid("BOE0001"))
        self.fails("tablet: unknown panel")

    def test_uefi_variables(self):
        self.assertRegex(self.check().stdout, "(?m)^ok +UEFI variables: readable$")
        self.write("proc/self/mounts", "efivarfs /sys/firmware/efi/efivars efivarfs rw,nosuid 0 0\n")
        self.assertRegex(self.check().stdout, "ok +UEFI variables: readable and writable")

    def test_ssd(self):
        self.assertRegex(self.check().stdout, "warn +internal SSD: not found")
        for name in ("nvme0n1", "nvme0n1p1"):
            self.write(f"sys/class/block/{name}/size", "1")
        self.assertRegex(self.check().stdout, "(?m)^ok +internal SSD: nvme0n1$")
        self.write("proc/cmdline", "module_blacklist=nvme,msm\n")
        self.fails("internal SSD: nvme0n1, though safe mode")

    def test_installed_system(self):
        self.assertRegex(self.check().stdout, "info +system: live")
        os.remove(self.tmp + "/run/surface-x2/live")
        self.write("proc/self/mounts", "/dev/nvme0n1p5 / btrfs rw 0 0\n")
        self.assertRegex(self.check().stdout, "info +system: installed")

    def test_disk_swap(self):
        self.write("proc/swaps", "Filename Type\n/dev/sda2 partition\n")
        self.assertRegex(self.check().stdout, "warn +disk swap: /dev/sda2")

    def test_no_temperature_sensors_or_throttling(self):
        for n in range(24):
            self.zone(n, f"cpu-{n // 12}-{n // 2 % 6}-{n % 2}-thermal", 0)
        self.fails("CPU sensors: 0 of 24")
        for n in range(24):
            os.remove(self.tmp + f"/sys/class/thermal/thermal_zone{n}/temp")
        self.fails("CPU sensors: 0 of 24")
        self.setUp()
        self.zone(3, "cpu-0-1-1-thermal", 92)
        self.fails("temperature: 25 sensors, hottest cpu-0-1-1-thermal at 92 °C: turn the tablet off")
        self.setUp()
        os.remove(self.tmp + "/sys/class/thermal/cooling_device0/type")
        self.fails("CPU throttling")

    def test_report_has_no_identifiers(self):
        log = ("wlan0: address c4:cb:76:a1:ab:83\\nUUID 123e4567-e89b-12d3-a456-426614174000\\n"
               "Serial Number: 0F01ABC\\nSerialNumber: ZZ99\\nssid 'Home Net'\\n")
        os.chmod(self.write("bin/dmesg", f"#!/bin/sh\nprintf \"{log}\"\n"), 0o755)
        report = self.tmp + "/report.txt"
        self.assertEqual(self.check("--report", report, path=self.tmp + "/bin").returncode, 0)
        with open(report) as f:
            text = f.read()
        for secret in ("c4:cb", "123e4567", "0F01ABC", "ZZ99", "Home"):
            self.assertNotIn(secret, text)
        again = self.check("--report", report)
        self.assertNotEqual(again.returncode, 0, "an existing report must not be overwritten")


class Firmware(Case):
    def test_wrong_files_stop_the_build(self):
        script = f"{REPO}/packages/surface-x2-firmware/extract.py"
        self.write("msi/SurfaceUpdate/proextadsp8480/qcadsp8480.mbn", "not the tested firmware")
        os.mkdir(self.tmp + "/adreno")
        r = self.run_tool(sys.executable, "-I", script, self.tmp + "/msi", self.tmp + "/adreno", self.tmp + "/out")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("SHA-256 differs", r.stderr)
        self.assertFalse(os.path.exists(self.tmp + "/out"))

    def test_no_flash_payloads_are_listed(self):
        with open(f"{REPO}/packages/surface-x2-firmware/firmware.list") as f:
            listed = [l.split() for l in f if l.strip() and not l.startswith("#")]
        self.assertEqual(len(listed), 10)
        for _, target, source in listed:
            self.assertTrue(target.startswith("qcom/glymur/"))
            self.assertNotRegex(source, r"(?i)uefi|fwupdate|retimer|dock|typecover|touch|spss|sam")


class Repository(Case):
    def tracked(self):
        out = subprocess.run(["git", "-C", REPO, "ls-files", "-co", "--exclude-standard"],
                             capture_output=True, text=True, check=True).stdout.split("\n")
        return [p for p in out if p and os.path.isfile(os.path.join(REPO, p))]

    def test_no_firmware_or_binaries(self):
        for path in self.tracked():
            with open(os.path.join(REPO, path), "rb") as f:
                self.assertNotIn(b"\0", f.read(), path)

    def test_no_dangerous_commands(self):
        """Only the installer writes to disks, and nothing flashes firmware, touches keys or resizes. A coarse net."""
        never = re.compile(r"\b(fwupdmgr|mokutil|tpm2_(?!wait)\w+|blkdiscard|bcdedit|ntfsresize|flashrom|devmem|insmod|losetup|nvme[- ]\w+-ns|"
                           r"resizepart|--dump-pt-geometry)\b|of=/dev|>\s*/dev/(sd|nvme|mmc|vd)|/dev/(nvme|mmcblk|sd[a-z])\d")
        installer = re.compile(r"\b(bootctl.*install|cryptsetup.*(luksFormat|open)|wipefs|parted|sfdisk|mkfs\S*\s[^\n]*/dev/)\b")
        for path in self.tracked():
            if path.startswith(("image/", "tools/", "packages/surface-x2-", "packages/makepkg", "packages/linux-surface-x2/PKGBUILD",
                                "Makefile")) and not path.endswith(".md"):
                with open(os.path.join(REPO, path)) as f:
                    for number, line in enumerate(f, 1):
                        self.assertIsNone(never.search(line), f"{path}:{number}: {line.strip()}")
                        if not path.endswith("/surface-x2-install"):
                            self.assertIsNone(installer.search(line), f"{path}:{number}: {line.strip()}")

    def test_kernel_inputs_match_their_checksums(self):
        base = f"{REPO}/packages/linux-surface-x2"
        listed = {}
        with open(base + "/SHA256SUMS") as f:
            for line in f:
                sha, name = line.rstrip("\n").split("  ", 1)
                listed[name] = sha
        found = {os.path.relpath(os.path.join(d, n), base) for sub in ("patches", "dts")
                 for d, _, names in os.walk(f"{base}/{sub}") for n in names if n != "README.md"}
        self.assertEqual(found, {n for n in listed if n.startswith(("patches/", "dts/"))})
        for name, sha in listed.items():
            with open(os.path.join(base, name), "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), sha, name)

    def test_safety_patches_are_applied(self):
        """Named here on purpose, so that none can disappear together with its checksum."""
        base = f"{REPO}/packages/linux-surface-x2/patches/surface/"
        with open(base + "series") as f:
            series = f.read().split()
        for name, lines in {
            "9003-asoc-x1e80100-cap-surface-pro-12-speakers.patch":
                ['+		{ "WSA WSA_RX0 Digital Volume", main_max },', "+	int main_max = surface_full_volume ? 84 : 66;", '+		{ "WSA WSA_RX1_MIX Digital Volume", 1 },'] + ["+		return -EPERM;"] * 2,
            "9004-power-supply-surface-battery-lowest-limit.patch": ["+		} else if (val->intval < 50 || val->intval > 100) {"],
            "9007-drm-msm-a6xx-unknown-x2-speed-bin-is-the-slowest.patch": ["+			supp_hw = BIT(4);"],
            "9009-thermal-qcom-spmi-temp-alarm-keep-firmware-limits.patch":
                ["-	ret = chip->data->configure_trip_temps(chip);", "+	trip->flags = 0;", "+static DEVICE_ATTR_RO(mode);", "+			*temp = chip->crit_temp;"],
            "9012-remoteproc-qcom-pas-leave-a-crashed-usb-c-processor-alone.patch": ["+		pas->rproc->recovery_disabled = true;", "+	if (rproc->state == RPROC_ATTACHED)"],
            "9010-arm64-dts-surface-pro-12-disable-unused-multiport-usb.patch": [],
        }.items():
            self.assertIn(name, series)
            with open(base + name) as f:
                text = f.read().splitlines()
            for line in set(lines):
                self.assertGreaterEqual(text.count(line), lines.count(line), f"{name}: {line}")

    def test_speakers_have_the_level_of_omarchy(self):
        with open(SUPPORT + "/lib/surface-x2-speakers.conf") as f:
            self.assertEqual([l for l in f.read().splitlines() if l[0] != "#"], ["options snd_soc_x1e80100 surface_full_volume=1"])

    def test_settings_of_omarchys_desktop_that_anyone_notices(self):
        lib = SUPPORT + "/lib/"
        def text(name):
            with open(lib + name) as f:
                return f.read()
        self.assertIn("\nHandleLidSwitchExternalPower=lock\n", text("40-surface-x2-lid.conf"))
        # logind reads the files in the order of their names, and Omarchy's says "ignore".
        self.assertLess("30-lid-external-power.conf", "40-surface-x2-lid.conf")
        keys = text("90_surface-x2-input.gschema.override")
        self.assertIn("delay=uint32 250\nrepeat-interval=uint32 25\n", keys)
        flags = re.findall(r"^--\S+", text("chromium-flags.conf"), re.M)
        self.assertIn("--no-first-run", flags)
        self.assertIn("WaylandUnscaledTouchpadScrolling", "".join(f for f in flags if f.startswith("--enable-features=")))
        # Rules for letters only: no Latin font is chosen and no theme is read.
        letters = text("50-surface-x2-letters.conf")
        for word in ("Liberation", "JetBrains", "omarchy/current"):
            self.assertNotIn(word, letters)
        self.assertIn("Noto Sans CJK JP", letters)

    def test_scrolling_has_the_speed_of_omarchy(self):
        plugin = SUPPORT + "/lib/50-surface-x2-scroll-speed.lua"
        with open(plugin) as f:
            self.assertIn("\nlocal FACTOR = 0.4\n", f.read())
        lua = shutil.which("lua5.4") or shutil.which("lua")
        if not lua:
            self.skipTest("no lua")
        r = subprocess.run([lua, f"{REPO}/tests/scroll-speed.lua", plugin], capture_output=True, text=True)
        self.assertEqual((r.stdout, r.stderr), ("ok\n", ""))

    def test_the_login_screen_cannot_open_the_speakers(self):
        with open(SUPPORT + "/lib/10-surface-x2-no-login-screen.conf") as f:
            self.assertEqual([l.strip() for l in f if l[0] != "#"],
                             ["[Unit]", "ConditionUser=!@system", "ConditionPathExists=!/run/gdm/home/%u"])

    def test_chromium_has_every_feature_that_omarchy_switches_on(self):
        with open(SUPPORT + "/lib/chromium-flags.conf") as f:
            on = [l.split("=", 1)[1].strip().split(",") for l in f if l.startswith("--enable-features=")]
        # Chromium only uses the last one. OverlayScrollbar is left out: it is only looks.
        self.assertEqual(len(on), 1)
        self.assertLessEqual({"AcceleratedVideoDecoder", "AcceleratedVideoDecodeLinuxGL", "AcceleratedVideoDecodeLinuxZeroCopyGL",
                              "AcceleratedVideoEncoder", "PreferV4L2VideoAcceleration", "VaapiIgnoreDriverChecks", "WebRtcPipeWireCamera",
                              "TouchpadOverscrollHistoryNavigation"}, set(on[0]))

    def test_important_settings_are_required(self):
        with open(f"{REPO}/packages/linux-surface-x2/config.policy") as f:
            policy = set(f.read().split())
        self.assertLessEqual({f"CONFIG_{o}=n" for o in SETTINGS_OFF} | {f"CONFIG_{o}={v}" for o, v in SETTINGS_ON.items()}, policy)

    def test_series_lists_every_patch_once(self):
        for name in ("omarchy", "omarchy-dts", "surface"):
            base = f"{REPO}/packages/linux-surface-x2/patches/{name}"
            with open(base + "/series") as f:
                series = f.read().split()
            self.assertEqual(sorted(series), sorted(n for n in os.listdir(base) if n.endswith(".patch")))
        with open(f"{REPO}/packages/linux-surface-x2/patches/omarchy-dts/series") as f:
            self.assertIn("\n0134-", f.read(), "the TPM needs its storage")
