"""Complete the reviewed F23 successor source set, without native execution."""
from pathlib import Path
import ast
import base64
import copy
import difflib
import gzip
import hashlib
import json

BASE = Path(__file__).resolve().parent
ROOT = BASE / 'candidate'
ROWS = {r['path']: r for r in json.loads((BASE / 'f23-files.json').read_bytes())}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

names = ['examples/hia_bootstrap/core_edit/publication_program.hepta',
         'examples/hia_bootstrap/core_edit/publication_policy.hepta',
         'tools/hia_core_edit_publish_program.S',
         'examples/hia_bootstrap/core_edit/adapter_templates_b.hepta',
         'examples/hia_bootstrap/nominal_constructor_publication_adapters.hepta']
contract_path = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
before = (BASE / 'before' / contract_path).read_bytes()
assert pin(before)['git_blob'] == '5364d671dfd2ba22e17073e34d69892cfb8249d4'
original = json.loads(before)
assert len(original['source_identity']['files']) == 1896
after = before
leaf_changes = {}
for name in names:
    old = (BASE / 'before' / name).read_bytes()
    new = (ROOT / name).read_bytes()
    old_sha, new_sha = pin(old)['sha256'], pin(new)['sha256']
    assert pin(old)['git_blob'] == ROWS[name]['sha']
    assert original['source_identity']['files'][name] == old_sha
    assert after.count(old_sha.encode()) == 1
    after = after.replace(old_sha.encode(), new_sha.encode())
    leaf_changes[name] = {'before': old_sha, 'candidate': new_sha}
current = json.loads(after)
assert len(current['source_identity']['files']) == 1896
restored = copy.deepcopy(current)
for name, leaf in leaf_changes.items():
    assert restored['source_identity']['files'][name] == leaf['candidate']
    restored['source_identity']['files'][name] = leaf['before']
assert restored == original
archive_path = 'examples/hia_bootstrap/cold_master_archive.hepta'
assert current['source_identity']['files'][archive_path] == original['source_identity']['files'][archive_path]
target = ROOT / contract_path
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(after)

# Turn the already executed 13 source controls into a normal test module.
# The original F23 sources and original complete reference bytes are immutable
# test fixtures; no producer or native artifact is imported or executed.
test_path = 'tests/test_hia_core_publication_policy.py'
assert test_path not in ROWS
test_before = (BASE / 'test_source_policy.py').read_text()
test_after = test_before.replace('import copy\n', 'import copy\nimport base64\nimport gzip\n')
test_after = test_after.replace('ROOT = Path(__file__).resolve().parent\n',
                                'ROOT = Path(__file__).resolve().parents[1]\n')
fixtures = {}
for label in ('publication_program', 'publication_policy'):
    raw = (BASE / 'before/examples/hia_bootstrap/core_edit' / (label + '.hepta')).read_bytes()
    fixtures[label] = dict(pin(raw), gzip_base64=base64.b64encode(gzip.compress(raw, mtime=0)).decode())
fixture_text = '\nORIGINAL_F23 = ' + repr(fixtures) + '\n'
fixture_text += '\nREFERENCE_SOURCE = base64.b64decode(' + repr(base64.b64encode((BASE/'reference/valid.hepta').read_bytes()).decode()) + ')\n'
fixture_text += 'REFERENCE_STDOUT = ' + repr({name:(BASE/'reference'/(name+'.expected.stdout')).read_bytes()
                                          for name in ('existing-file','symlink-parent')}) + '\n'
fixture_text += '''
def original_f23(name):
    record = ORIGINAL_F23[name]
    raw = gzip.decompress(base64.b64decode(record['gzip_base64'], validate=True))
    assert len(raw) == record['bytes']
    assert hashlib.sha256(raw).hexdigest() == record['sha256']
    assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\\0' + raw).hexdigest() == record['git_blob']
    return raw

'''
anchor = '\n\ndef put(buffer, at, value):'
assert test_after.count(anchor) == 1
test_after = test_after.replace(anchor, fixture_text + anchor)
old_setup = "                path = ROOT / version / 'examples/hia_bootstrap/core_edit' / (name + '.hepta')\n                cls.programs[version, name] = assemble_program(path.read_bytes())"
new_setup = "                raw = (original_f23(name) if version == 'before' else\n                       (ROOT / 'examples/hia_bootstrap/core_edit' / (name + '.hepta')).read_bytes())\n                cls.programs[version, name] = assemble_program(raw)"
assert test_after.count(old_setup) == 1
test_after = test_after.replace(old_setup, new_setup)
old_source = "(ROOT / 'reference/valid.hepta').read_bytes()"
assert test_after.count(old_source) == 1
test_after = test_after.replace(old_source, 'REFERENCE_SOURCE')
old_stdout = "(ROOT / 'reference' / (name + '.expected.stdout')).read_bytes()"
assert test_after.count(old_stdout) == 1
test_after = test_after.replace(old_stdout, 'REFERENCE_STDOUT[name]')
old_tail = test_after[test_after.index("if __name__ == '__main__':"):]
test_after = test_after[:-len(old_tail)] + "if __name__ == '__main__':\n    unittest.main(verbosity=2)\n"
ast.parse(test_after)
target = ROOT / test_path
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(test_after)
# Exact restoration proves fixture plumbing did not change any assertion body.
restored_tests = test_after.replace(new_setup, old_setup)
restored_tests = restored_tests.replace('REFERENCE_SOURCE)', old_source + ')')
restored_tests = restored_tests.replace('expected = REFERENCE_STDOUT[name]', 'expected = ' + old_stdout)
old_class = next(n for n in ast.parse(test_before).body if isinstance(n, ast.ClassDef))
new_class = next(n for n in ast.parse(restored_tests).body if isinstance(n, ast.ClassDef))
assert ast.dump(old_class, include_attributes=False) == ast.dump(new_class, include_attributes=False)

changed = sorted(names + [contract_path, 'tests/test_hia_core_publication_runtime.py', test_path])
records = []
forward = []
inverse = []
for name in changed:
    old = (BASE / 'before' / name).read_bytes() if name in ROWS else b''
    new = (ROOT / name).read_bytes()
    if name in ROWS:
        assert pin(old)['git_blob'] == ROWS[name]['sha']
    records.append({'path': name, 'before': pin(old) if name in ROWS else None, 'candidate': pin(new)})
    forward.extend(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),
                                      fromfile='a/'+name if name in ROWS else '/dev/null',tofile='b/'+name))
    inverse.extend(difflib.unified_diff(new.decode().splitlines(True),old.decode().splitlines(True),
                                      fromfile='b/'+name,tofile='a/'+name if name in ROWS else '/dev/null'))
(BASE/'complete-candidate-forward.diff').write_text(''.join(forward))
(BASE/'complete-candidate-inverse.diff').write_text(''.join(inverse))
report = {'schema':'nominal-source-successor-candidate-v1',
          'base_commit':'9bc700ad066756e89f02071f6796804fd7fb21d9',
          'base_tree':'3bec677c931562458f2351f4bb98c9ef02bd0c32',
          'files':records,'changed_paths':changed,'native_source_domain_count':1897,
          'native_contract_file_identity_count':1896,'contract_changed_leaves':leaf_changes,
          'archive_F23_leaf_retained':current['source_identity']['files'][archive_path],
          'all_other_contract_values_unchanged':True,
          'contract_candidate_method':'Exact five source-identity SHA leaves replaced in original F23 native contract bytes; native producer confirmation still required.',
          'hosted_contract_generator_used':False,'native_contract_regenerated':False,
          'new_control_test_assertion_bodies_after_fixture_inverse_identical':True,
          'original_runtime_test_change':'Only existing import/assembly full reference replay tuple branch adds program; all original cases and budgets remain.',
          'native_executed':False,'full_original_gate_qualified':False}
(BASE/'complete-candidate.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'paths':changed,'native_changed_source_leaves':len(leaf_changes),
                  'new_control_test_bytes':(ROOT/test_path).stat().st_size,
                  'contract_git_blob':pin(after)['git_blob'],'native_executed':False}))
