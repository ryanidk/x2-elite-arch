#!/bin/bash
# Rewrite SHA256SUMS after a deliberate change to a patch, tree or config file.
cd "$(dirname "$0")" || exit 1
find patches dts config.omarchy config.trim config.policy make-config.py -type f ! -name README.md |
  LC_ALL=C sort | xargs sha256sum >SHA256SUMS
