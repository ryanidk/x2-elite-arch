#!/usr/bin/env python3
"""List what an image contains, as SPDX 2.3 JSON on standard output.

usage: sbom.py OUT_DIR    the output of build-image.sh
"""
import glob
import hashlib
import json
import os
import re
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def package(name, version, licence="NOASSERTION", source="NOASSERTION", sha=None):
    ident = "SPDXRef-" + re.sub(r"[^A-Za-z0-9.-]", "-", f"{name}-{version}")
    out = {"SPDXID": ident, "name": name, "versionInfo": version, "downloadLocation": source,
           "licenseConcluded": licence, "licenseDeclared": licence, "copyrightText": "NOASSERTION", "filesAnalyzed": False}
    if sha:
        out["checksums"] = [{"algorithm": "SHA256", "checksumValue": sha}]
    return out


def main(out):
    folder, = glob.glob(f"{out}/usb-files/surface-x2/*-*")
    packages = []
    with open(f"{folder}/packages.txt") as f:
        for name, version in (line.split() for line in f):
            packages.append(package(name, version, source=f"pkg:alpm/archlinuxarm/{name}@{version}?arch=aarch64"
                                    if "surface-x2" not in name else "https://github.com/ryanidk/x2-elite-arch"))
    with open(f"{REPO}/packages/linux-surface-x2/SHA256SUMS", "rb") as f:
        patches = hashlib.sha256(f.read()).hexdigest()
    packages.append(package("linux-surface-x2-patches", patches[:12], "GPL-2.0-only",
                            "https://github.com/omacom/omarchy-pkgs/tree/a66ab2e87a21d53ab90b972958cb7221a71d2e9a"))
    if any(p["name"] == "surface-x2-firmware" for p in packages):
        with open(f"{REPO}/packages/surface-x2-firmware/firmware.list") as f:
            for line in f:
                if line.strip() and not line.startswith("#"):
                    sha, target, _ = line.split()
                    packages.append(package(os.path.basename(target), sha[:12], "LicenseRef-proprietary", sha=sha))
    with open(f"{folder}/SHA256SUMS", "rb") as f:
        ident = hashlib.sha256(f.read()).hexdigest()
    version = os.path.basename(folder)
    json.dump({
        "spdxVersion": "SPDX-2.3", "dataLicense": "CC0-1.0", "SPDXID": "SPDXRef-DOCUMENT", "name": f"surface-x2-{version}",
        "documentNamespace": f"https://github.com/ryanidk/x2-elite-arch/sbom/{ident}",
        "creationInfo": {"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "creators": ["Tool: sbom.py"]},
        "hasExtractedLicensingInfos": [{"licenseId": "LicenseRef-proprietary",
                                        "extractedText": "Microsoft or Qualcomm firmware. Not redistributable."}],
        "packages": packages,
        "relationships": [{"spdxElementId": "SPDXRef-DOCUMENT", "relationshipType": "DESCRIBES",
                           "relatedSpdxElement": p["SPDXID"]} for p in packages],
    }, sys.stdout, indent=1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1].rstrip("/"))
