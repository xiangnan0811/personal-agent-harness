#!/usr/bin/env bash
# Idempotent Cloud Agent bootstrap for the Personal Agent Harness.
#
# The project is pure Python (standard library only, Python 3.11+), so there
# are no third-party dependencies or lockfiles to install. The only setup this
# repository needs is a `python` entrypoint: the harness README and helper
# commands invoke `python`, while the base image ships `python3` only.
set -euo pipefail

# Ensure `python` resolves to python3 so the documented commands work verbatim.
if ! command -v python >/dev/null 2>&1; then
  sudo apt-get update -y
  sudo apt-get install -y --no-install-recommends python-is-python3
fi

# Fail fast if the interpreter is older than the harness requires (3.11+).
python - <<'PY'
import sys

required = (3, 11)
if sys.version_info < required:
    raise SystemExit(
        f"Python {required[0]}.{required[1]}+ is required, "
        f"found {sys.version.split()[0]}"
    )
print(f"Python {sys.version.split()[0]} ready for the harness.")
PY
