set -euo pipefail
python -I -B tools/hia_native_cold_prepare.py \
  --source "$GITHUB_WORKSPACE" --base "$HIA_EXPECTED_HEAD" \
  --preseed "$HIA_DERIVATION/preseed" --output "$HIA_DERIVATION/preparation" \
  2>&1 | tee "$HIA_DERIVATION/preparation.log"
python -I -B - <<'PY'
from pathlib import Path
from hashlib import sha256
import json, os, subprocess
root = Path(os.environ['HIA_DERIVATION'])
seeds = json.loads((root / 'preseed/report.json').read_bytes())
prep = json.loads((root / 'preparation/report.json').read_bytes())
assert seeds['passed'] and len(seeds['sources']) == 14 and len(seeds['invocations']) == 53
assert prep['passed'] and not prep['changed_sources'] and prep['source_count'] == 1897
assert prep['phase_count'] == 60 and prep['qualification_nodes'] == 479882
expected_manifest = (root / 'source-input/source-manifest.hiasxm').read_bytes()
captured = json.loads((root / 'source-input/report.json').read_bytes())
identity = json.loads((root / 'source-identity.json').read_bytes())
assert captured['source_before'] == captured['source_after'] == identity
assert identity['head'] == os.environ['HIA_EXPECTED_HEAD']
assert captured['all_git_blob_and_descriptor_bytes_verified'] is True
assert captured['manifest'] == {'bytes': len(expected_manifest), 'sha256': sha256(expected_manifest).hexdigest()}
assert (root / 'preparation/source-manifest.hiasxm').read_bytes() == expected_manifest
assert prep['source_manifest'] == captured['manifest']
assert not subprocess.check_output(['/usr/bin/git', 'status', '--porcelain=v1', '--untracked-files=no'])
PY
