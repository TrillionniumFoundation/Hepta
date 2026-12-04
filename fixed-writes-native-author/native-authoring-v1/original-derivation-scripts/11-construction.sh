set -euo pipefail
python -I -B - <<'PY'
import json, os
from pathlib import Path
root = Path(os.environ['HIA_DERIVATION'])
snapshot = {'cpu_count': os.cpu_count(), 'affinity': sorted(os.sched_getaffinity(0)),
            'load_average': os.getloadavg(),
            'pressure': {name: (Path('/proc/pressure') / name).read_text() for name in ('cpu', 'memory', 'io')},
            'memory': Path('/proc/meminfo').read_text(),
            'cgroup': {name: (Path('/sys/fs/cgroup') / name).read_text()
                       for name in ('cpu.max', 'cpu.stat', 'memory.max')
                       if (Path('/sys/fs/cgroup') / name).is_file()}}
(root / 'construction-hardware-before.json').write_text(json.dumps(snapshot, indent=2) + '\n')
print(json.dumps(snapshot))
PY
python -I -B tools/hia_native_cold_construct.py \
  --source "$GITHUB_WORKSPACE" --head "$HIA_EXPECTED_HEAD" \
  --preparation "$HIA_DERIVATION/preparation" --preseed "$HIA_DERIVATION/preseed" \
  --output "$HIA_DERIVATION/build" 2>&1 | tee "$HIA_DERIVATION/construction.log"
