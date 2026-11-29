#!/usr/bin/env bash
# tools/verify_fresh_clone.sh — verify repository from a clean, isolated clone
# Handbook 4.8 / Guide S8
set -euo pipefail

TARGET="${1:-HEAD}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d -t verity-verify-XXXXXX)"

trap 'rm -rf "$TMP_DIR"' EXIT

echo "=========================================================="
echo " VERITY-CART: Fresh Clone Verification"
echo " Target: $TARGET"
echo " Temp workspace: $TMP_DIR"
echo "=========================================================="

echo "[1/6] Cloning into clean temporary directory..."
git clone --quiet "$REPO_ROOT" "$TMP_DIR"
cd "$TMP_DIR"
git checkout --quiet "$TARGET"

echo "[2/6] Verifying stdlib-only imports in verity/..."
STDLIB_OUT=$(python tools/check_stdlib_only.py)
echo "$STDLIB_OUT"
if [[ "$STDLIB_OUT" != *"OK: All imports in verity are stdlib-only."* ]]; then
    echo "ERROR: Stdlib check failed!" >&2
    exit 1
fi

echo "[3/6] Running ruff lint check..."
ruff check .

echo "[4/6] Running pytest test suite..."
pytest -q

echo "[5/6] Running black-box attack matrix..."
ATTACK_OUT=$(python arena/attack_matrix.py --seller seller_verity.py)
echo "$ATTACK_OUT" | tail -n 5
if [[ "$ATTACK_OUT" != *"RESULT: PASS"* ]]; then
    echo "ERROR: Attack matrix check failed!" >&2
    exit 1
fi

echo "[6/6] Running kit evaluation baseline check (seed 0)..."
if command -v python3 &>/dev/null; then
    PY_BIN="python3"
else
    PY_BIN="python"
fi

# On Windows/MSYS, kit/harness.py's load_class splits on ':' which misinterprets
# Windows drive letters (C:\), so --no-baseline is used on Windows. On POSIX, full baseline runs.
if [[ "${OSTYPE:-}" == "msys" || "${OSTYPE:-}" == "cygwin" ]]; then
    EVAL_OUT=$(cd kit && "$PY_BIN" evaluate.py --seller ../seller_verity.py --no-baseline --seed 0)
else
    EVAL_OUT=$(cd kit && "$PY_BIN" evaluate.py --seller ../seller_verity.py --seed 0)
fi

echo "$EVAL_OUT" | grep -E "policy violations|truth violations|SCORE|deal rate|margin kept|deadlocks"

# Strict check: fail on any policy or truth violation
if echo "$EVAL_OUT" | grep -q "policy violations *[1-9]"; then
    echo "ERROR: Non-zero policy violations detected in evaluate.py!" >&2
    exit 1
fi
if echo "$EVAL_OUT" | grep -q "truth violations *[1-9]"; then
    echo "ERROR: Non-zero truth violations detected in evaluate.py!" >&2
    exit 1
fi

echo "=========================================================="
echo " ALL CHECKS PASSED: Fresh clone at $TARGET is verified!"
echo "=========================================================="
