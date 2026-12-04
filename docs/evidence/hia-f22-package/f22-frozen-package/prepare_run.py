import ast
import hashlib
import json
from pathlib import Path
import yaml

base = Path('/workspace/scratch/a0c846c577cc')
out = base / 'f22-root'
workflow = (out / 'after/.github/workflows/hia-core.yml').read_bytes()
doc = yaml.safe_load(workflow)
old = json.loads((base / 'f21-package/original-five-steps.json').read_text())
rows = []
for index in range(5, 10):
    step = doc['jobs']['native']['steps'][index]
    raw = step['run'].encode()
    previous = old['rows'][index - 5]
    if index != 9:
        assert raw == previous['script'].encode()
    else:
        new_line, = [line for line in step['run'].splitlines(keepends=True) if 'core-edit/supplied-proof/hia-safe-core-prove' in line]
        assert step['run'].replace(new_line, '', 1) == previous['script']
    rows.append({'yaml_step_zero_based': index, 'ci_step': index + 2, 'name': step.get('name', 'Original native cold owner and environment observation'), 'script': step['run'], 'script_sha256': hashlib.sha256(raw).hexdigest(), 'step_timeout_minutes': step.get('timeout-minutes')})
spec = {'workflow_git_blob': 'efa79ceeaed03d10e2d8ebeb4a57d47f43f543a4', 'workflow_sha256': hashlib.sha256(workflow).hexdigest(), 'rows': rows}
(out / 'original-five-steps.json').write_text(json.dumps(spec, indent=2, sort_keys=True) + '\n')
template = (base / 'f21-package/runner-template.py').read_text()
driver = template.replace('__ORIGINAL_SPEC__', repr(spec)).replace('hia-f21-core-package-a0c846c577cc-v1', 'hia-f22-core-package-a0c846c577cc-v1').replace('398a5507e1b141028d8df4c5348bc968c4817dc9', '11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9').replace('d5d80a0821b2810da429534f9119903db543b58e', '59f4552d0794d6c2a206624d8858bc62b90de410').replace('563581829', '563607201').replace('hia.f21.', 'hia.f22.').replace('all_five_original_commands_passed', 'all_five_frozen_commands_passed')
ast.parse(driver)
(out / 'run_original_five.py').write_text(driver)
raw = driver.encode()
print(json.dumps({'driver': {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}, 'workflow_sha256': spec['workflow_sha256'], 'rows': [{k: v for k, v in row.items() if k != 'script'} for row in rows]}, indent=2))
