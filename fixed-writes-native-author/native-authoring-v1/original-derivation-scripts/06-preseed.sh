set -euo pipefail
python -I -B tools/hia_native_cold_preseed.py \
  --source "$GITHUB_WORKSPACE" --output "$HIA_DERIVATION/preseed" \
  --root-receipt "$HIA_DERIVATION/original-roots/original-roots.json" \
  2>&1 | tee "$HIA_DERIVATION/preseed.log"
