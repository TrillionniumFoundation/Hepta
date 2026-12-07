# Actual formal verification observations

These files were recovered from the retained validation-evidence archive after
the execution environment reset. Their complete bytes and SHA-256 match the
observations made before the reset. Recovery is not a rerun and is not a new
whole-language qualification.

`REPORT.json` is a new recovery manifest identifying the actual raw files. The
original all-models REPORT has no schema field; it was preserved without edits.
The successful kernel checked seven models and 114 unique source theorems with
Lean 4.19.0. The successful axiom inventory is limited to propext, Quot.sound,
and Classical.choice. These logic axioms remain part of the proof foundation.

The selected/register/initialization qualification reports retain their actual
positive results and 2/3/3 negative controls. The initial postprocessor failure
log is preserved: Lean succeeded, but the first reader counted duplicate
`#print axioms` observations incorrectly. The later report identifies unique
theorem names and consistent duplicate observations.

`raw/AllRetainedModels.lean` is the exact kernel input. Reproduction entry points
and pinned toolchain instructions are in the repository
[formal README](../../../../formal/README.md). `replay_retained_models.py` is the
original independent audit driver; its recorded temporary paths are historical
and must be adapted to a new isolated replay directory.

`raw/safe-core-tests.log` records 63 tests: 61 passed, two Clang-dependent
integration cases skipped. `check_direct_loaded_mapping.py` and its actual JSON
result separately document direct-code/GNU-ld sealed-memfd identity checks,
numeric descriptor reuse, stale loader-cache rejection, and the correct new
mapping returning 7 - 2 = 5. They do not turn the skipped integration cases into
passes.

Check the retained bytes without executing target code:

```sh
python - <<'PY'
import hashlib, json
from pathlib import Path
root = Path('docs/evidence/hia-audit-20261206/formal')
report = json.loads((root / 'REPORT.json').read_bytes())
for row in report['files']:
    data = (root / row['path']).read_bytes()
    assert len(data) == row['bytes']
    assert hashlib.sha256(data).hexdigest() == row['sha256']
print('retained evidence bytes match')
PY
```

These mathematical models do not prove the production Python checker, complete
ISA refinement, whole-language soundness, arbitrary agent machine plans, FFI
caller assumptions, OS or hardware. The architecture audit records those open
bridges explicitly.
