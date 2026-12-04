set -euo pipefail
python -I -B tools/capture_hia_native_source_manifest.py \
  --source "$GITHUB_WORKSPACE" --expected-head "$HIA_EXPECTED_HEAD" \
  --expected-tree "$(git rev-parse HEAD^{tree})" \
  --output "$HIA_DERIVATION/source-input" \
  2>&1 | tee "$HIA_DERIVATION/source-input.log"
