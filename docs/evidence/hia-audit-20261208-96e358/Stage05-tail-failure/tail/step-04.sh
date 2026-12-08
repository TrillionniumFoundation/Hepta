set -euo pipefail
python -B -m tests.test_hia_nominal_constructor_runtime "$installed/hia-nominal-constructor" \
  --oracle-images "$RUNNER_TEMP/core-edit/nominal-constructor" --ordinary "$installed/hia"
