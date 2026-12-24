#!/usr/bin/env bash
# Instructor check: every exercise and the book. See scripts/check_all.py.
#   scripts/check_all.sh                 everything
#   scripts/check_all.sh 01-fetch        one exercise
#   scripts/check_all.sh --quick         skip the per-step and mistake checks
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -z "${VIRTUAL_ENV:-}" ] && [ -f .venv/bin/activate ]; then
  source .venv/bin/activate
fi
export PATH="$PWD/.tools/bin:$PATH"
echo "Verilator $(verilator --version | cut -d' ' -f2), cocotb $(python3 -c 'import cocotb; print(cocotb.__version__)')"
exec python3 scripts/check_all.py "$@"
