#!/usr/bin/env bash
set -euo pipefail
python -m compileall -q vdm
echo "VDM source syntax check passed."
