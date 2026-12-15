"""Prepare only an unbound source52 successor; no test or native execution."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

BASE = Path(__file__).resolve().parent


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def replace(source, old, new, log, label):
    assert source.count(old) == 1, (label, source.count(old))
    log.append({'label': label, 'before': old, 'after': new})
    return source.replace(old, new)


old = (BASE / 'source52-original/observe_current1913.py').read_text()
old_workflow = (BASE / 'source52-original/.github/workflows/hia-current1913-source.yml').read_text()
assert pin(old.encode())['git_blob'] == '9ccba5481b01d5be6d11db9accf3a5a1202b66a8'
assert pin(old_workflow.encode())['git_blob'] == '959ef35f04b27fe6e42b7ffa157f70ae9e2713b2'
source = old
changes = []
for before, after, label in (
    ('    "head": "5b9134b9c512d7c273149db8d0ecb88d017ce196",', '    "head": None,', 'final source HEAD'),
    ('    "tree": "a9bf82a65c945918194e53c88372e963c432f960",', '    "tree": None,', 'final source tree'),
    ('    "source_count": 11247,', '    "source_count": None,', 'final complete source count'),
    ('    "source_bytes": 704642940,', '    "source_bytes": None,', 'final complete source bytes'),
    ('RUNNER_BRANCH = "audit/hia-authority-entry-source-actions-38b4-v1"',
     '# Complete actual contract bytes and its exact changed native inputs are bound at freeze.\n'
     'PENDING_NATIVE_CONTRACT_PIN = None\nEXPECTED_CHANGED_NATIVE_INPUTS = None\n'
     'RUNNER_BRANCH = "audit/hia-final-common-source-actions-38b4-v1"', 'new branch and pending exact input declarations'),
    ('require(pin(contract_raw) == {"bytes": 376045, "sha256":\n            "879af6888e246eb424be61e7c0be4947f5c348e1d3e0c731286ced74f81c7222"}',
     'require(pin(contract_raw) == PENDING_NATIVE_CONTRACT_PIN', 'actual committed pending contract pin'),
    ('require(changed_inputs == ["docs/HIA_NATIVE_SOURCE_AUTHORITY.json",\n'
     '                               "examples/hia_bootstrap/cold_qualification_driver.hepta",\n'
     '                               "examples/hia_bootstrap/release_build_entry.hepta"]',
     'require(changed_inputs == EXPECTED_CHANGED_NATIVE_INPUTS', 'complete exact actual pending native input list'),
):
    source = replace(source, before, after, changes, label)
guard = (
    'if any(value is None for value in (INPUT["head"], INPUT["tree"], INPUT["source_count"],\n'
    '        INPUT["source_bytes"], PENDING_NATIVE_CONTRACT_PIN, EXPECTED_CHANGED_NATIVE_INPUTS)):\n'
    '    raise ValueError("final source52 input identity and exact pending contract relation are unbound")\n'
)
source = replace(source, 'if EVIDENCE.exists() or TMP.exists():',
                 guard + 'if EVIDENCE.exists() or TMP.exists():', changes, 'unbound refusal before any write or test')
inverse = source
for row in reversed(changes):
    assert inverse.count(row['after']) == 1, row['label']
    inverse = inverse.replace(row['after'], row['before'])
assert inverse == old

workflow = old_workflow
workflow_changes = []
for before, after, label in (
    ('name: Current1913 fixed authority and release-entry source controls',
     'name: Final common source original fifty-two controls', 'display name'),
    ('      - audit/hia-authority-entry-source-actions-38b4-v1',
     '      - audit/hia-final-common-source-actions-38b4-v1', 'single future runner branch'),
    ('  group: hia-authority-entry-source-actions-38b4-v1',
     '  group: hia-final-common-source-actions-38b4-v1', 'independent concurrency group'),
    ('          ref: 5b9134b9c512d7c273149db8d0ecb88d017ce196',
     '          ref: UNBOUND_FINAL_PRODUCT_COMMIT', 'unbound product checkout'),
):
    workflow = replace(workflow, before, after, workflow_changes, label)
inverse_workflow = workflow
for row in reversed(workflow_changes):
    assert inverse_workflow.count(row['after']) == 1
    inverse_workflow = inverse_workflow.replace(row['after'], row['before'])
assert inverse_workflow == old_workflow

old_tree, new_tree = ast.parse(old), ast.parse(source)
functions = lambda text, tree: {n.name: ast.get_source_segment(text, n) for n in tree.body if isinstance(n, ast.FunctionDef)}
assert functions(old, old_tree) == functions(source, new_tree)
begin = '\n    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]'
end = '    report["passed"] = True\n'
owner = old[old.index(begin) + 1:old.index(end, old.index(begin)) + len(end)]
assert old.count(owner) == source.count(owner) == 1
assert pin(owner.encode())['bytes'] == 2144
assert pin(owner.encode())['sha256'] == '676e0ff104eb97552f33198c9104b476e90ff521576f469bf13093f1fa57881e'
tail = old[old.index('\nexcept BaseException as error:\n'):]
assert source.endswith(tail)
new_files = {'observe_current1913.py': source,
             '.github/workflows/hia-current1913-source.yml': workflow}
old_files = {'observe_current1913.py': old,
             '.github/workflows/hia-current1913-source.yml': old_workflow}
for name, text in new_files.items():
    path = BASE / 'source52-after' / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
diff = ''.join(''.join(difflib.unified_diff(old_files[n].splitlines(keepends=True), s.splitlines(keepends=True),
                fromfile='a/' + n, tofile='b/' + n)) for n, s in new_files.items())
(BASE / 'SOURCE52.diff').write_text(diff)
report = {
    'schema': 'hepta.audit.final-source52-runner-static.v1', 'status': 'PASS_STATIC_UNBOUND',
    'old_runner': '6a481ae730e2a0f674c24c2844640ffa719e82ea',
    'old_run': 49522808508, 'old_job': 152466485990,
    'before': {n: pin(s.encode()) for n, s in old_files.items()},
    'after': {n: pin(s.encode()) for n, s in new_files.items()},
    'complete_source_inverse_equal': True, 'complete_workflow_inverse_equal': True,
    'functions_complete_bytes_unchanged': len(functions(old, old_tree)),
    'owner': pin(owner.encode()), 'except_finally_tail': pin(tail.encode()),
    'observer_replacements': changes, 'workflow_replacements': workflow_changes,
    'tests': 52, 'skips_allowed': 0, 'test_seconds': 180, 'cleanup_seconds': [3, 3],
    'native_source_count': 1913, 'native_contract_inputs': 1912,
    'current_authority_exact_pin_unchanged': True,
    'difference_list_is_not_generalized_to_arbitrary_count': True,
    'final_contract_not_modified_by_this_reader': True,
    'source_gate_grants_no_native_qualification': True,
    'tests_executed': False, 'native_executed': False, 'workflow_or_ref_created': False,
    'diff': pin(diff.encode()),
}
(BASE / 'SOURCE52_REVIEW.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'after': report['after'], 'diff': report['diff'],
                  'functions_unchanged': report['functions_complete_bytes_unchanged']}, indent=2))
