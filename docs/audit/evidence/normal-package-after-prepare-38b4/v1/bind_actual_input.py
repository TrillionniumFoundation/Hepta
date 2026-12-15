"""Bind the ordinary runner to the original prepared-source package input."""
from pathlib import Path
import difflib
import json

from prepare_unbound import ROOT, PINS, BRANCH, pin, replace_assignments, functions

SOURCE = {
    'head': 'eef512b1173168e3dac589ffc03b816ce419d3df',
    'tree': '0591696d1114d0eb275c7137e6e144d52d2f44fc',
    'files': 11342,
    'bytes': 709247002,
}


def main():
    original = {name: (ROOT/'original'/name).read_text() for name in PINS}
    candidate = {name: (ROOT/'unbound'/name).read_text() for name in PINS}
    observer_name = 'observe_normal_package.py'
    workflow_name = '.github/workflows/hia-normal-package.yml'
    candidate[observer_name] = replace_assignments(candidate[observer_name], {'HEAD': SOURCE['head'], 'TREE': SOURCE['tree']})
    candidate[workflow_name] = candidate[workflow_name].replace('UNBOUND_ACTUAL_PREPARED_PACKAGE_INPUT', SOURCE['head'])
    assert 'UNBOUND_ACTUAL_PREPARED_PACKAGE_INPUT' not in candidate[workflow_name]
    observer_pin = pin(candidate[observer_name].encode())
    workflow_pin = pin(candidate[workflow_name].encode())
    binding = json.loads(candidate['INPUTS.json'])
    binding.update(source=SOURCE, observer=observer_pin, workflow=workflow_pin)
    candidate['INPUTS.json'] = json.dumps(binding, indent=2)+'\n'
    candidate['publish_normal_package_data.py'] = replace_assignments(candidate['publish_normal_package_data.py'], {
        'INPUTS_PIN': pin(candidate['INPUTS.json'].encode()), 'BRANCH': BRANCH,
        'SOURCE': SOURCE, 'OBSERVER': observer_pin,
    })
    checks = {}
    for name in ('observe_normal_package.py', 'publish_normal_package_data.py', 'prepare_package_input.py'):
        before, after = functions(original[name]), functions(candidate[name])
        assert before == after, name
        checks[name] = {'all_function_text_exact': True, 'count': len(before)}
    assert candidate['prepare_package_input.py'] == original['prepare_package_input.py']
    # The full workflow differs only in branch, concurrency/artifact label and
    # actual input reference. The prior environment-context repair is retained.
    reverted = candidate[workflow_name].replace(SOURCE['head'], 'c5ba1b963bc6c0b993c4b0ed79591526fa154d94')
    reverted = reverted.replace('hia-after-normal53-package', 'hia-current53-normal-package')
    assert reverted == original[workflow_name]
    diff = ''.join(''.join(difflib.unified_diff(original[name].splitlines(True), candidate[name].splitlines(True), fromfile='original/'+name, tofile='bound/'+name)) for name in sorted(candidate))
    (ROOT/'BOUND.diff').write_text(diff)
    for name, source in candidate.items():
        destination = ROOT/'bound'/name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(source)
    review = {
        'schema': 'hepta.normal-package-actual-input-binding-review.v1',
        'source': SOURCE, 'branch': BRANCH,
        'original_runner': '487d5e2da2320fa6c4cb1378e6677737e58e540d',
        'actual_normal_origin': {'run_id': 49641799235, 'job_id': 152890420155, 'attempt': 1,
            'prepared_tree': '1c8a5caf317421b486277a752763c17ecbdf3707',
            'prepared_commit': '1c2a56cd0d69558526491609db3df3e5b4a1ed2b',
            'contract_git_blob': '2fa1194ce6553599acf497cb2a426aa2dbf67139'},
        'files': {name: pin(raw.encode()) for name, raw in candidate.items()},
        'functions': checks, 'preflight_whole_file_exact': True,
        'workflow_full_inverse_exact': True,
        'original_180_3_3_and_eight_controls_retained': True,
        'source_gate_qualification_transferred': False,
        'whole_cold_qualified': False,
        'workflow_activated': False,
        'product_executed_by_binding': False,
        'diff': pin(diff.encode()),
    }
    (ROOT/'BOUND_REVIEW.json').write_text(json.dumps(review, indent=2, sort_keys=True)+'\n')
    print(json.dumps(review))


if __name__ == '__main__':
    main()
