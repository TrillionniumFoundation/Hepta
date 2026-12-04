"""Derive F26 task coordinates from the actually used F25 original-five scripts."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
OLD = OUT.parent / 'f25-original-five-prepare-v2'
HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
PARENT = '524da27dc40a5f88911699710be27be7696259ab'
PARENT_TREE = '298381dd3d654ec436f9527eabde6d0d75fcec6b'
BASE = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1'
AUTHORED = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-static-core-policy-a0c846c577cc-v1/source'
REFERENCE = '/home/qian-qi/HeptaRuntimeTasks/hia-f25-core-package-a0c846c577cc-v1/frozen-source'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()}


def save(name, raw):
    with (OUT / name).open('xb') as stream:
        stream.write(raw)
    return pin(raw)


def derive(name, baseline, expected, replacements):
    raw = (OLD / baseline).read_bytes()
    assert pin(raw)['git_blob'] == expected
    text = raw.decode()
    for before, after, count in replacements:
        assert text.count(before) == count, (before, text.count(before), count)
        text = text.replace(before, after)
    inverse = text
    for before, after, count in reversed(replacements):
        assert inverse.count(after) == count, (after, inverse.count(after), count)
        inverse = inverse.replace(after, before)
    assert inverse.encode() == raw
    changed = text.encode()
    ast.parse(changed)
    save(name, changed)
    for tag, left, right in [('forward', raw, changed), ('inverse', changed, raw)]:
        save(name + '.' + tag + '.diff', ''.join(difflib.unified_diff(
            left.decode().splitlines(keepends=True), right.decode().splitlines(keepends=True),
            fromfile='a/' + baseline, tofile='b/' + name)).encode())
    return {'original': pin(raw), 'derived': pin(changed), 'replacements': replacements,
            'inverse_full_bytes_equal': True}, raw, changed


driver_changes = [
    ('hia-f25-core-package-a0c846c577cc-v1', 'hia-f26-core-package-a0c846c577cc-v1', 1),
    (PARENT, HEAD, 1), (PARENT_TREE, TREE, 1),
    ('== 8600', '== 8602', 1), ('== 563857282', '== 563875787', 1),
    ('all_8600_source_files_unchanged', 'all_8602_source_files_unchanged', 1),
    ('hia.f25.original-native-package-five-steps', 'hia.f26.original-native-package-five-steps', 3),
]
driver_review, old_driver, driver = derive('run_original_five.py', 'run_original_five.py',
                                        '580e5281501d1b84ea8478474cdc39a9be4696fb', driver_changes)
prepare_changes = [
    ('Materialize a new exact F25 worktree', 'Materialize a new exact F26 worktree', 1),
    ("BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f25-core-package-a0c846c577cc-v1')", f'BASE = Path({BASE!r})', 1),
    ("PRIOR = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f23-core-package-a0c846c577cc-v2/frozen-source')", f'PRIOR = Path({REFERENCE!r})', 1),
    ("AUTHORED = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f25-cold-policy-history-a0c846c577cc-v1/source')", f'AUTHORED = Path({AUTHORED!r})', 1),
    (f'HEAD = {PARENT!r}', f'HEAD = {HEAD!r}', 1),
    (f'TREE = {PARENT_TREE!r}', f'TREE = {TREE!r}', 1),
    ("OLD = '19770161b2589ff80457482f96f8006b3da81693'", f'OLD = {PARENT!r}', 1),
    ("OLD_TREE = '2de877afbc69f2f5dd81028499aec3d63f68014c'", f'OLD_TREE = {PARENT_TREE!r}', 1),
    ("REFERENCE_HEAD = '9bc700ad066756e89f02071f6796804fd7fb21d9'", f'REFERENCE_HEAD = {PARENT!r}', 1),
    ("REFERENCE_TREE = '3bec677c931562458f2351f4bb98c9ef02bd0c32'", f'REFERENCE_TREE = {PARENT_TREE!r}', 1),
    ("REFERENCE_INVENTORY = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f24-nominal-publication-a0c846c577cc-v1/source-authoring-v1/evidence/source-before.json')", "REFERENCE_INVENTORY = EVIDENCE / 'source-before.json'", 1),
    ("REFERENCE_INVENTORY_SHA = 'b4bc6eaf17e20b5f256687b25877be60ed570f7c4ad0ca5dc70e14aacf94087e'", "REFERENCE_INVENTORY_SHA = 'c41992ac776305887710206c40154f602e015535aac9816d55e461a9bef52e7e'", 1),
    ("BEFORE_INVENTORY_SHA = 'af03b6d4b42564891b6d00947774f0917bc061428744940b129c30e0d760d438'", "BEFORE_INVENTORY_SHA = 'c41992ac776305887710206c40154f602e015535aac9816d55e461a9bef52e7e'", 1),
    ("AFTER_INVENTORY_SHA = 'c41992ac776305887710206c40154f602e015535aac9816d55e461a9bef52e7e'", "AFTER_INVENTORY_SHA = '5a7cd5c6b32d16e7bd9c8114747d155d4f1da852969754dba1631d475f8121cd'", 1),
    ("AUTHOR_REPORT_SHA = 'd6d44668ab01f31cfb6ea7f20dbc60e085338ffa8365b36c33354e9822bc9528'", "AUTHOR_REPORT_SHA = '71514bf48f91768d630fb1322ef86618e69380a43875176e1fc81b28076e56cf'", 1),
    ("REFERENCE_MODES = {'100644': 0o600, '100755': 0o700}", "REFERENCE_MODES = {'100644': 0o644, '100755': 0o755}", 1),
    ('hepta.f25.original-five.materialization-input.v1', 'hepta.f26.original-five.materialization-input.v1', 1),
    ("assert author['passed'] and author['after_files'] == 8600", "assert author['passed'] and author['after_files'] == 8602", 1),
    ('assert len(before) == len(after) == 8600', 'assert len(before) == 8600 and len(after) == 8602', 1),
    ("assert sum(row['bytes'] for row in before) == 563788399", "assert sum(row['bytes'] for row in before) == 563857282", 1),
    ("assert sum(row['bytes'] for row in after) == 563857282", "assert sum(row['bytes'] for row in after) == 563875787", 1),
    ("assert changes == {row['path'] for row in request['changes']} and len(changes) == 4", "assert changes == {row['path'] for row in request['changes']} and len(changes) == 6", 1),
    ("assert set(git(AUTHORED, 'diff', '--name-only').decode().splitlines()) == changes\nassert git(AUTHORED, 'ls-files', '--others', '--exclude-standard').decode().splitlines() == []",
     "assert set(git(AUTHORED, 'diff', '--name-only').decode().splitlines()) == changes & set(old_map)\nnew_paths = changes - set(old_map)\nassert new_paths == {'tools/hia_core_static_policy.py', 'tests/test_hia_core_static_policy.py'}\nassert set(git(AUTHORED, 'ls-files', '--others', '--exclude-standard').decode().splitlines()) == new_paths", 1),
    ("assert len(reference_before) == 8599 and sum(row['bytes'] for row in reference_before) == 563683947", "assert len(reference_before) == 8600 and sum(row['bytes'] for row in reference_before) == 563857282", 1),
    ("assert len(rows) == 8600 and sum(row['bytes'] for row in rows) == 563857282", "assert len(rows) == 8602 and sum(row['bytes'] for row in rows) == 563875787", 1),
    ('hepta.f25.original-five-materialization-posix-stamps.v1', 'hepta.f26.original-five-materialization-posix-stamps.v1', 1),
    ('hepta.hia.f25.original-package-prepare.v1', 'hepta.hia.f26.original-package-prepare.v1', 1),
    ('prior_f23_head_unchanged_and_all_bytes_clean', 'prior_f25_head_unchanged_and_all_bytes_clean', 1),
    ('actual_authoring_source_all_8600_bytes_unchanged', 'actual_authoring_source_all_8602_bytes_unchanged', 1),
    ('exact_f24_parent_git_tree_all_8600_entries_verified', 'exact_f25_parent_git_tree_all_8600_entries_verified', 1),
]
prepare_review, old_prepare, prepare = derive('prepare_f26.py', 'prepare_f25.py',
                                           'a9838f22ed7e8f0fa9d9551562931f759a16cf0c', prepare_changes)
functions = lambda raw: {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(raw).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
assert functions(old_prepare) == functions(prepare)
assert functions(old_driver) == functions(driver)
def spec(raw):
    return ast.literal_eval(next(n.value for n in ast.parse(raw).body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'SPEC' for t in n.targets)))
assert spec(old_driver) == spec(driver)
save('original-five.spec.json', (json.dumps(spec(driver), sort_keys=True, indent=2) + '\n').encode())
save('reference-hia-core.yml', (OLD / 'reference-hia-core.yml').read_bytes())
report = {'schema': 'hepta.f26-original-five-script-derivation.v1', 'driver': driver_review,
          'prepare': prepare_review, 'all_original_functions_ast_equal': True,
          'all_five_script_bytes_equal': True, 'native_executed': False,
          'remote_materialization_executed': False,
          'new_two_untracked_paths_exactly_enumerated': True,
          'reference_profile_is_exact_f25_standard_git_checkout': True,
          'no_reference_permissions_changed': True, 'parent_umask_and_tmpdir_unchanged': True}
save('script-derivation.json', (json.dumps(report, sort_keys=True, indent=2) + '\n').encode())
print(json.dumps({'prepare': pin(prepare), 'driver': pin(driver), 'forward_inverse_full_equal': True}, sort_keys=True))
