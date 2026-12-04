python -I -B - <<'PY'
from pathlib import Path
import json, os
root = Path(os.environ['HIA_DERIVATION'])
root.mkdir(mode=0o700, parents=True, exist_ok=True)
steps = json.loads(os.environ['HIA_STEP_RESULTS'])
summary = {'schema': 'hepta.hia.native-source-derivation-ci-outcomes.v1',
           'expected_head': os.environ['HIA_EXPECTED_HEAD'],
           'steps': {name: {key: row.get(key) for key in ('outcome', 'conclusion')} for name, row in steps.items()},
           'source_derivation_only': True, 'whole_cold_qualified': False,
           'whole_native_delivery_qualified': False, 'production_authority_changed': False}
(root / 'ci-outcomes.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
print(json.dumps(summary, sort_keys=True))
PY
