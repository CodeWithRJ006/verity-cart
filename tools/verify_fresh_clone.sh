#!/usr/bin/env bash
set -euo pipefail

echo "=========================================================="
echo " VERITY-CART: Fresh Clone Verification"
echo "=========================================================="

echo "[1/4] Verifying stdlib-only imports in verity/..."
python tools/check_stdlib_only.py

echo "[2/4] Running ruff lint check..."
ruff check .

echo "[3/4] Running pytest test suite..."
pytest -q

echo "[4/4] Running kit evaluation baseline check (seed 0)..."
if command -v python3 &>/dev/null; then
    PY_BIN="python3"
else
    PY_BIN="python"
fi

# On Windows/MSYS, kit/harness.py's load_class splits on ':' which misinterprets
# Windows drive letters (C:\), so --no-baseline is used on Windows. On POSIX, full baseline runs.
if [[ "${OSTYPE:-}" == "msys" || "${OSTYPE:-}" == "cygwin" ]]; then
    (cd kit && "$PY_BIN" evaluate.py --seller ../seller_verity.py --no-baseline --seed 0)
else
    (cd kit && "$PY_BIN" evaluate.py --seller ../seller_verity.py --seed 0)
fi

echo "=========================================================="
echo " ALL CHECKS PASSED: Fresh clone verification successful!"
echo "=========================================================="
