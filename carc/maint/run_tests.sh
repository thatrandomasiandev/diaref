#!/bin/sh
# Not a qualification. Runs the r2 regressions and exits with their status.
cd "$(dirname "$0")/../.." || exit 1
exec python3 -I halo/test_maint_r2.py
