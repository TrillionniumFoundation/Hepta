"""Prepare an unexecuted source successor of the original NDU constructor."""
from pathlib import Path
import ast
from copy import deepcopy
import difflib
import hashlib
import json

HERE = Path(__file__).resolve().parent
CURRENT = HERE.parents[1] / 'root-vm-current-profile-001/source'
NAME = 'tools/build_hia_current_base_ndu.py'
ORIGINAL = 'tools/build_hia_current_composition_ndu.py'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def functions(raw):
    lines = raw.decode().splitlines(True)
    return {n.name: ''.join(lines[n.lineno - 1:n.end_lineno]).encode()
            for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef)}

def constants(raw):
    result = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                result[node.targets[0].id] = ast.literal_eval(node.value)
            except (TypeError, ValueError):
                pass
    return result

def main():
    original = (CURRENT / ORIGINAL).read_bytes()
    assert len(original) == 34094 and pin(original)['sha256'] == '19bddd2913950b9c9f7f517e2729822b1c27ccb8a9947c0988c87e73bb6c402e'
    old = original.decode()
    edits = [
        ('"""Construct a declared current NDU source successor without cold qualification.',
         '"""Construct the synchronized-base NDU source successor without cold qualification.'),
        ('SOURCE_BASE = "3e8a19ac0a74378d7cff1a4e708b4fc54f16dd45"',
         'SOURCE_BASE = "1c220c2be4a640d2861fea48610cb55d8998d1d3"'),
        ('OWNED_PATHS = frozenset((\n    "tools/build_hia_current_composition_ndu.py",\n    "tests/test_hia_current_composition_ndu.py",\n    "tools/hia_selfhost_contract.py",\n    "MANIFEST.in",\n))',
         'OWNED_PATHS = frozenset(("tools/build_hia_current_base_ndu.py",))'),
        ('RANK = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"\n',
         'RANK = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"\nPREDECESSOR = "docs/hia_current_composition_ndu_evidence/predecessor-contract.json"\n'),
        ('{"bytes": 451157, "sha256": "f04bd06d91ec335044393f9ca0e15ca4a22d3034ebaa21dde4fcc087d71cfecc"}',
         '{"bytes": 449947, "sha256": "43bc2e8bb490f50327427b760d0ffd5d4367cbc286bd1080e1f266ef8be5d8e3"}'),
        ('ROOT_RECEIPT = {"bytes": 2059, "sha256": "be2029ae3dc8301a852db910ba4ef02b0424951941fc6f2a8464c4ecb321258e"}',
         'ROOT_RECEIPT = {"bytes": 2241, "sha256": "7a114ff03f1538c330a919a9be0287e28e70f882e2891d7d90635d4b7c6c78e0"}'),
        ('AUTHORITY = {"bytes": 114992, "sha256": "0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924"}',
         'AUTHORITY = {"bytes": 115076, "sha256": "e7f397672b56dd9a0cd5db61bad16b79954520a19ea658db20f4fdf3e77c4a38"}'),
        ('"source successor changes paths outside its four owned files"',
         '"source successor changes paths outside its one owned constructor"'),
        ('len(json.loads(authority_raw)["paths"]) == 1913,\n                "complete current 1913-source authority differs"',
         'len(json.loads(authority_raw)["paths"]) == 1914,\n                "complete current 1914-source authority differs"'),
        ('        previous_raw = source(RANK)\n',
         '        previous_raw = source(PREDECESSOR)\n'),
        ('        builds = new_builds()\n',
         '        builds = new_builds(root / PREDECESSOR)\n'),
    ]
    result = old
    for before, after in edits:
        assert result.count(before) == 1, before
        result = result.replace(before, after, 1)
    restored = result
    for before, after in reversed(edits):
        assert restored.count(after) == 1, after
        restored = restored.replace(after, before, 1)
    assert restored == old
    candidate = result.encode()
    ast.parse(candidate)
    old_functions, new_functions = functions(original), functions(candidate)
    assert set(old_functions) == set(new_functions)
    changed_functions = [n for n in old_functions if old_functions[n] != new_functions[n]]
    assert changed_functions == ['build']
    old_build, new_build = old_functions['build'].decode(), new_functions['build'].decode()
    build_edits = [(a, b) for a, b in edits if a in old_build]
    for before, after in reversed(build_edits):
        assert new_build.count(after) == 1
        new_build = new_build.replace(after, before, 1)
    assert new_build == old_build
    old_ast, new_ast = ast.parse(original), ast.parse(candidate)
    ob = next(n for n in old_ast.body if isinstance(n, ast.FunctionDef) and n.name == 'build')
    nb = next(n for n in new_ast.body if isinstance(n, ast.FunctionDef) and n.name == 'build')
    def nested(raw, body):
        lines = raw.decode().splitlines(True)
        return {n.name: ''.join(lines[n.lineno - 1:n.end_lineno]).encode()
                for n in ast.walk(body) if isinstance(n, ast.FunctionDef) and n is not body}
    assert nested(original, ob) == nested(candidate, nb)
    c = constants(candidate)
    previous_path = CURRENT / c['PREDECESSOR']
    previous_raw = previous_path.read_bytes()
    previous = json.loads(previous_raw)
    current_rank_raw = (CURRENT / c['RANK']).read_bytes()
    current_rank = json.loads(current_rank_raw)
    sources = {name: (CURRENT / name).read_bytes() for name in previous['source_files']}
    assert len(sources) == 89 and set(sources) == set(current_rank['source_files'])
    changed_from_current = [name for name, raw in sources.items()
                            if hashlib.sha256(raw).hexdigest() != current_rank['source_files'][name]]
    assert changed_from_current == ['examples/hia_bootstrap/core_admission.hepta']
    # Only pure source declaration functions are evaluated; build/main are absent.
    selected_names = {'require', 'pin', 'canonical', 'source_declaration'}
    selected = [n for n in new_ast.body if isinstance(n, ast.FunctionDef) and n.name in selected_names]
    namespace = {'sha256': hashlib.sha256, 'json': json, 'deepcopy': deepcopy,
                 'PREVIOUS': c['PREVIOUS'], 'SOURCE_CHANGES': c['SOURCE_CHANGES']}
    exec(compile(ast.Module(body=selected, type_ignores=[]), '<pure-ndu-source-declaration>', 'exec'), namespace)
    declaration = namespace['source_declaration'](previous_raw, sources)
    assert declaration['source_files'] == {name: hashlib.sha256(raw).hexdigest() for name, raw in sources.items()}
    controls = []
    def refuse(label, prior, selected_sources):
        try:
            namespace['source_declaration'](prior, selected_sources)
        except ValueError as error:
            controls.append({'name': label, 'expected_refusal_observed': True, 'message': str(error)})
        else:
            raise AssertionError('source control accepted: ' + label)
    refuse('complete predecessor mutation', previous_raw + b' ', sources)
    missing = dict(sources)
    missing.pop('examples/hia_bootstrap/core_admission.hepta')
    refuse('missing synchronized source', previous_raw, missing)
    changed = dict(sources)
    unaffected = next(name for name in sources if name not in c['SOURCE_CHANGES'])
    changed[unaffected] += b'\n'
    refuse('undeclared source mutation', previous_raw, changed)
    changed = dict(sources)
    changed['examples/hia_bootstrap/core_admission.hepta'] += b'\n'
    refuse('new base complete bytes mutation', previous_raw, changed)
    authority_raw = (CURRENT / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes()
    assert {k: pin(authority_raw)[k] for k in ('bytes', 'sha256')} == c['AUTHORITY']
    assert len(json.loads(authority_raw)['paths']) == 1914
    receipt_path = HERE.parent / 'preseed-current-source-peer-001/root-transport-locators.json'
    receipt_raw = receipt_path.read_bytes()
    assert {k: pin(receipt_raw)[k] for k in ('bytes', 'sha256')} == c['ROOT_RECEIPT']
    receipt = json.loads(receipt_raw)
    historical_report = json.loads(__import__('gzip').decompress(
        (CURRENT / 'docs/hia_current_composition_ndu_evidence/report.json.gz').read_bytes()))
    historical_roots = {Path(name).name: value for name, value in historical_report['captured_inputs'].items()
                        if '/original-roots/' in name and Path(name).name != 'original-roots.json'}
    assert len(historical_roots) == len(receipt['bootstrap']) == 7
    root_rows = []
    for row in receipt['bootstrap']:
        raw = Path(row['path']).read_bytes()
        actual = {k: pin(raw)[k] for k in ('bytes', 'sha256')}
        assert actual == {k: row[k] for k in actual} == historical_roots[row['name']]
        assert Path(row['path']).stat().st_mode & 0o777 == 0o500
        root_rows.append({'name': row['name'], **pin(raw)})
    original_path, candidate_path = HERE / 'original' / ORIGINAL, HERE / 'source' / NAME
    for path, raw in ((original_path, original), (candidate_path, candidate)):
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)
        path.chmod(0o600)
        assert path.read_bytes() == raw
    diff = ''.join(difflib.unified_diff(old.splitlines(True), result.splitlines(True),
                                      fromfile=ORIGINAL, tofile=NAME)).encode()
    (HERE / 'SOURCE.diff').write_bytes(diff)
    (HERE / 'EDITS.json').write_bytes(encoded([{'before': a, 'after': b} for a, b in edits]))
    report = {
        'schema': 'hepta.current-base-ndu.source-successor.v1', 'status': 'STATIC_AND_PURE_SOURCE_CONTROLS_PASS_UNEXECUTED',
        'source_base': c['SOURCE_BASE'], 'owned_paths': [NAME], 'original': pin(original), 'candidate': pin(candidate),
        'source_diff': pin(diff), 'complete_forward_inverse_exact': True,
        'original_top_level_functions': len(old_functions), 'changed_top_level_functions': changed_functions,
        'unchanged_top_level_functions': {n: pin(raw) for n, raw in old_functions.items() if n != 'build'},
        'all_nested_build_functions_full_bytes_unchanged': True,
        'nested_build_functions': len(nested(original, ob)),
        'build_only_changes': [{'before': a, 'after': b} for a, b in build_edits],
        'actual_predecessor': {'path': c['PREDECESSOR'], **pin(previous_raw)},
        'retained_current_rank': {'path': c['RANK'], **pin(current_rank_raw)},
        'actual_current_sources': {n: pin(raw) for n, raw in sources.items()},
        'source_domain': 89, 'changed_from_retained_current': changed_from_current,
        'unchanged_from_retained_current': 88, 'changed_from_v99': c['SOURCE_CHANGES'], 'unchanged_from_v99': 86,
        'pure_source_controls': controls, 'positive_complete_current_declaration_passed': True,
        'root_receipt': {'path': str(receipt_path), **pin(receipt_raw)},
        'seven_original_root_pins_exact': root_rows,
        'actual_authority': {**pin(authority_raw), 'paths': 1914},
        'preserved_boundaries': {'rank_roles': 21, 'products': 5, 'publications': 8,
                                 'complete_constructions': 2, 'normalizer_constructions': 3,
                                 'call_seconds': 120, 'phase_seconds': 180, 'flat_seconds': 20, 'seed_seconds': 30},
        'source_modified': False, 'native_calls': 0, 'whole_cold_qualified': False,
        'installed_entry_executed': False, 'historical_qualification_reused': False,
    }
    raw = encoded(report)
    (HERE / 'REVIEW.json').write_bytes(raw)
    for name in ('SOURCE.diff', 'EDITS.json', 'REVIEW.json'):
        (HERE / name).chmod(0o600)
    print(json.dumps({'candidate': pin(candidate), 'diff': pin(diff), 'review': pin(raw),
                      'controls': len(controls), 'native_calls': 0}, sort_keys=True))

if __name__ == '__main__':
    main()
