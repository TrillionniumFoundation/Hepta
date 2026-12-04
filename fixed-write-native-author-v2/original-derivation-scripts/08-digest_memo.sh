set -euo pipefail
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_cold_chunk_digest_memo tests.test_hia_cold_driver_frame \
  tests.test_hia_cold_bulk_word tests.test_hia_cold_driver_frame_current \
  2>&1 | tee "$HIA_DERIVATION/digest-memo-source-tests.log"
mkdir "$HIA_DERIVATION/digest-memo-empty-cache"
python -I -B -X "pycache_prefix=$HIA_DERIVATION/digest-memo-empty-cache" - <<'PY_FRAME' \
  2>&1 | tee "$HIA_DERIVATION/digest-memo-native-frame.log"
import os, runpy, sys
from pathlib import Path
source = Path(os.environ['GITHUB_WORKSPACE'])
output = Path(os.environ['HIA_DERIVATION'])
sys.path.insert(0, str(source))
sys.argv = ['tools.qualify_hia_cold_driver_frame',
            '--bootstrap', str(output / 'original-roots'),
            '--output', str(output / 'digest-memo-native-frame'),
            '--mode', 'current-source-compiler']
runpy.run_module('tools.qualify_hia_cold_driver_frame', run_name='__main__')
PY_FRAME
