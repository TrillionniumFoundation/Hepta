set -euo pipefail
python -I -B tools/author_hia_native_distribution_frontend.py \
  --source "$GITHUB_WORKSPACE" --expected-head "$HIA_EXPECTED_HEAD" \
  --expected-tree "$(git rev-parse HEAD^{tree})" --output "$HIA_DERIVATION/authoring" \
  2>&1 | tee "$HIA_DERIVATION/authoring.log"
