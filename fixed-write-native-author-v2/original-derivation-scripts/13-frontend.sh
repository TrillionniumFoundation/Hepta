set -euo pipefail
python -I -B tools/construct_hia_native_distribution_frontend.py \
  --source "$GITHUB_WORKSPACE" --bootstrap "$HIA_DERIVATION/bootstrap/bin" \
  --bootstrap-manifest "$HIA_DERIVATION/bootstrap/manifest.json" \
  --bootstrap-manifest-sha256 "$(sha256sum "$HIA_DERIVATION/bootstrap/manifest.json" | cut -d ' ' -f 1)" \
  --initial-root-receipt "$HIA_DERIVATION/original-roots/original-roots.json" \
  --initial-root-receipt-sha256 "$(sha256sum "$HIA_DERIVATION/original-roots/original-roots.json" | cut -d ' ' -f 1)" \
  --expected-head "$HIA_EXPECTED_HEAD" --expected-tree "$(git rev-parse HEAD^{tree})" \
  --authoring-report "$HIA_DERIVATION/authoring/report.json" \
  --authoring-report-sha256 "$(sha256sum "$HIA_DERIVATION/authoring/report.json" | cut -d ' ' -f 1)" \
  --output "$HIA_DERIVATION/frontend" 2>&1 | tee "$HIA_DERIVATION/frontend.log"
