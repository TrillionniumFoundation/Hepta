"""Original, complete hosted-source modules against the isolated comparison candidate."""
from pathlib import Path
import hashlib
import json
import sys

BASE = Path(__file__).resolve().parent
ROOT = BASE / 'source-host-after'
sys.path.insert(0, str(BASE / 'source-before'))
from tests.hia_slot_operations_qualification_support import run_owned, clean_environment

def inventory():
    return {str(p.relative_to(ROOT)): {'bytes': p.stat().st_size,
            'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
            for p in sorted(ROOT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}

before = inventory()
directory = BASE / 'host-comparison-original-controls'
(BASE / 'host-comparison-original-controls-source-before.json').write_text(json.dumps(before, indent=2) + '\n')
modules = (
    'tests.test_hia_slot_vm_oracle_independence',
    'tests.test_hia_program_runtime_dispatch',
    'tests.test_hia_program_runtime_arithmetic',
    'tests.test_hia_program_runtime_prepared',
    'tests.test_hia_program',
)
result = run_owned([sys.executable, '-B', '-m', 'unittest', '-v', *modules],
                   cwd=ROOT, directory=directory, timeout_seconds=1800,
                   environment=clean_environment())
after = inventory()
(directory / 'source-before.json').write_text(json.dumps(before, indent=2) + '\n')
(directory / 'source-after.json').write_text(json.dumps(after, indent=2) + '\n')
report = {'scope': 'complete original hosted-source modules; no native execution or whole Source48 claim',
          'modules': modules, 'source_unchanged': before == after, 'owner': result}
(directory / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2), flush=True)
raise SystemExit(0 if before == after and result['exit_code'] == 0 else 1)
