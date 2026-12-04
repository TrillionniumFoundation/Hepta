set -euo pipefail
python -B - <<'PY'
import os
from pathlib import Path
from tools.build_hia_json_preflight import build
from tools.hia_cold_compiler import compiler_from_cold_report
parent = Path(os.environ['RUNNER_TEMP'])
cold = parent / 'hia-cold.json'
compiler = compiler_from_cold_report(cold)
manifests = {
    'HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST': build(parent / 'core-verified-decoder', compiler, cold, candidate='safe-core-x64-decode'),
    'HEPTA_HIA_CNF_MANIFEST': build(parent / 'core-verified-cnf', compiler, cold, candidate='cnf'),
}
with Path(os.environ['GITHUB_ENV']).open('a') as stream:
    for key, path in manifests.items():
        stream.write(key + '=' + str(path) + '\n')
PY
