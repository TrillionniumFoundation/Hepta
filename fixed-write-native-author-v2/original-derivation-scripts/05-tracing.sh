set -euo pipefail
strace -D -f --seccomp-bpf -qq -e trace=execve,execveat \
  -o "$HIA_DERIVATION/trace-preflight.trace" /usr/bin/true \
  > "$HIA_DERIVATION/trace-preflight.stdout" 2> "$HIA_DERIVATION/trace-preflight.stderr"
python -I -B - <<'PY'
import os
from pathlib import Path
root = Path(os.environ['HIA_DERIVATION'])
assert not (root / 'trace-preflight.stderr').read_bytes()
assert b'execve("/usr/bin/true"' in (root / 'trace-preflight.trace').read_bytes()
PY
