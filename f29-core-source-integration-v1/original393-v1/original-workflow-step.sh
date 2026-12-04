set -euo pipefail
python -B tools/qualify_hia_current_source_generation.py --source . --output "$RUNNER_TEMP/hia-retained-original393-source" \
  2>&1 | tee "$RUNNER_TEMP/hia-retained-original393-source.log"
