"""Shared fixtures. Everything runs in temporary directories, without root."""
import os
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUPPORT = os.path.join(REPO, "packages/surface-x2-support")
# Kernel options that must stay off, and those an installed system or the TPM needs.
# Listed apart from config.policy on purpose.
SETTINGS_OFF = ("THERMAL_EMULATION",)
SETTINGS_ON = {"QCOM_SPSS_NVM": "y", "TCG_QCOM_SPSS": "y", "RPMSG_QCOM_GLINK_SPSS": "y", "QCOM_QSEECOM_UEFISECAPP": "y", "EFIVAR_FS": "y", "RTC_DRV_EFI": "y", "RTC_SYSTOHC": "y",
               "BLK_DEV_NVME": "m", "BTRFS_FS": "y", "DM_CRYPT": "m", "ZRAM": "m"}
SKU = "Surface_Pro_13in_12th_Ed_Snapdragon_2076"


def edid(name, extensions=0):
    """A valid EDID base block for a panel such as SDC423A."""
    block = bytearray(128)
    block[:8] = b"\x00\xff\xff\xff\xff\xff\xff\x00"
    vendor = 0
    for letter in name[:3]:
        vendor = vendor << 5 | (ord(letter) - 64)
    block[8:10] = vendor.to_bytes(2, "big")
    block[10:12] = int(name[3:], 16).to_bytes(2, "little")
    block[126] = extensions
    block[127] = -sum(block) % 256
    return bytes(block) + bytes(128 * extensions)


class Case(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = os.path.realpath(self._tmp.name)

    def write(self, path, data=b""):
        path = os.path.join(self.tmp, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data.encode() if isinstance(data, str) else data)
        return path

    def run_tool(self, *args, env=None, **kw):
        return subprocess.run(args, capture_output=True, text=True, timeout=60,
                              env={**os.environ, **(env or {})}, **kw)

    def tree(self, folder=None):
        """Every file under a folder with its content, to prove nothing changed."""
        out = {}
        for d, dirs, names in os.walk(folder or self.tmp):
            for n in names + dirs:
                p = os.path.join(d, n)
                if os.path.islink(p):
                    out[p] = ("link", os.readlink(p))
                elif os.path.isfile(p):
                    with open(p, "rb") as f:
                        out[p] = f.read()
                else:
                    out[p] = None
        return out

    def tablet(self, panel=edid("SDC423A"), sku=SKU, vendor="Microsoft Corporation"):
        self.write("sys/class/dmi/id/sys_vendor", vendor + "\n")
        self.write("sys/class/dmi/id/product_sku", sku + "\n")
        if panel is not None:
            self.write("sys/class/drm/card0-eDP-1/edid", panel)
        return os.path.join(self.tmp, "sys")
