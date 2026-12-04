set -euo pipefail
python -I -B tools/export_hia_native_cold_bootstrap.py \
  --source "$GITHUB_WORKSPACE" --expected-head "$HIA_EXPECTED_HEAD" \
  --expected-tree "$(git rev-parse HEAD^{tree})" \
  --preseed "$HIA_DERIVATION/preseed" \
  --preseed-sha256 "$(sha256sum "$HIA_DERIVATION/preseed/report.json" | cut -d ' ' -f 1)" \
  --preparation "$HIA_DERIVATION/preparation" \
  --preparation-sha256 "$(sha256sum "$HIA_DERIVATION/preparation/report.json" | cut -d ' ' -f 1)" \
  --build "$HIA_DERIVATION/build" \
  --build-sha256 "$(sha256sum "$HIA_DERIVATION/build/qualification.json" | cut -d ' ' -f 1)" \
  --output "$HIA_DERIVATION/bootstrap" 2>&1 | tee "$HIA_DERIVATION/bootstrap.log"
