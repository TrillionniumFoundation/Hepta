"""Read original compiler inputs and fixed source contracts; never run a target."""
from pathlib import Path
import ast
from collections import Counter
import hashlib
import json
import zipfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[3]
PRODUCT = HERE.parent / 'source/examples/hia_bootstrap'
CAPTURE = HERE.parent / 'capture-attempt001'
EMISSION = BASE / 'current-budgeted-native-emission-001'
ARCHIVE = BASE / 'normal61-original-review-001/ORIGINAL_ARTIFACT.zip'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def capture(path):
    raw = path.read_bytes()
    return raw, {'path': str(path), **pin(raw)}

def main():
    observed = []
    contracts = {}
    for expected in json.loads((HERE / 'INPUT_GIT.json').read_bytes()):
        path = HERE / expected['path']
        raw, row = capture(path)
        assert row['git_blob'] == expected['git_blob'], expected['path']
        observed.append(row)
        contracts[path.stem] = raw.decode()
    base_tree = ast.parse(contracts['seed-base'])
    assignments = {}
    for node in base_tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)):
            assignments[node.targets[0].id] = node.value.value
    program = ast.parse(assignments['PROGRAM'])
    scalar = next(f for f in program.body if isinstance(f, ast.FunctionDef) and f.name == 'scalar_admit')
    first = scalar.body[0]
    assert isinstance(first, ast.If) and isinstance(first.test, ast.BoolOp)
    refused = []
    for value in first.test.values:
        assert (isinstance(value, ast.Compare) and isinstance(value.left, ast.Name)
                and value.left.id == 'op' and len(value.ops) == 1
                and isinstance(value.ops[0], ast.Eq) and len(value.comparators) == 1
                and isinstance(value.comparators[0], ast.Constant))
        refused.append(value.comparators[0].value)
    assert refused == [4, 5, 6, 7, 8, 11, 26]
    assert ast.dump(first.body[0]) == ast.dump(ast.parse('return 0').body[0])
    # These are source-shape checks of the declared composition, not an execution.
    assert "cold_program('bulk')" in contracts['seed-profile-cold']
    assert 'def program(*,division=False):' in contracts['seed-profile-bulk']
    assert "'bulk': bulk_program" in contracts['seed-cold']
    assert "'op == 4 or op == 5 or op == 6 or op == 11 or op == 26'" in contracts['seed-div']
    assert 'if op == 7 or op == 8:' in contracts['seed-div']
    assert 'failure(o, w, 4)' in contracts['seed-div']
    assert "candidate='borrowed-module-linker'" in contracts['build-borrowed-linker']
    assert 'sources = admit_cold_build(compiler_bytes, raw)' in contracts['build-json-preflight']
    assert 'image, receipt = compile_stage(output, protocol, compiler, source)' in contracts['build-json-preflight']
    records = {}
    for role in ('frontend', 'object', 'linker'):
        hia, hrow = capture(PRODUCT / ('current_budgeted_word_' + role + '.hepta'))
        core, crow = capture(CAPTURE / ('canonical_' + role + '.json'))
        native_core, nrow = capture(EMISSION / 'calls' / (role + '-core.stdout.bin'))
        assert native_core == core
        projected, prow = capture(EMISSION / 'calls' / (role + '-flat.stdin.bin'))
        observed.extend((hrow, crow, nrow, prow))
        value = json.loads(core)
        counts = Counter(op['op'] for fn in value['functions'] for block in fn['blocks'] for op in block['ops'])
        text = hia.decode()
        div = 'int.div' in text or 'int.rem' in text
        bulk = 'buffer.move_within' in text
        word = 'buffer.store.u64.le' in text or 'buffer.store.u64.be' in text
        endian = 'buffer.load.u64.be' in text or 'buffer.store.u64.be' in text
        assert not endian and not word and not bulk
        selected = 'div' if div else 'v1'
        records[role] = {'hia': hrow, 'canonical_core': crow, 'native_core': nrow,
            'projected_input': prow, 'op_histogram': dict(sorted(counts.items())),
            'declared_preseed_requirement': {'div': div, 'bulk': bulk, 'word': word, 'endian': endian},
            'profile_from_original_declared_rule': selected}
    assert records['linker']['op_histogram']['int.div.checked'] == 5
    assert records['linker']['op_histogram']['int.rem.checked'] == 2
    raw, source_row = capture(HERE / 'seed_div_backend.hepta')
    assert source_row['git_blob'] == '09b0adc57a4363827e35fa8f139eddbe1647bc57'
    observed.append(source_row)
    emission_raw, emission_row = capture(EMISSION / 'RESULT.json')
    emitted = json.loads(emission_raw)
    assert emitted['status'] == 'FAIL'
    assert emitted['error'] == 'RuntimeError: native source build failed: linker-flat'
    observed.append(emission_row)
    selected_members = {}
    with zipfile.ZipFile(ARCHIVE) as archive:
        assert not any('seed-div' in name or 'seed_div' in name for name in archive.namelist())
        for name in ('fresh-preseed/bootstrap/hia-seed-backend',
                     'fresh-preseed/products/seed_backend_filter_packer-v1.tool'):
            member = archive.read(name)
            selected_members[name] = pin(member)
    output = {'schema': 'hepta.budgeted-linker-source-profile-data-readback.v1',
        'status': 'DATA_SOURCE_CONTRACT_REVIEW_PASS',
        'original_emission_status': 'FAIL', 'original_result': emission_row,
        'source_candidate': '3dafdf1b1fbe8839121d961bf23e2c81563598a1',
        'retained_source_basis': '1c4823c96d1223ced35020124fc4467e92bdf9c5',
        'base_scalar_refused_opcodes': refused, 'actual_programs': records,
        'correct_declared_linker_profile': 'div', 'division_source': source_row,
        'original_archive_members_read_and_crc_checked': selected_members,
        'existing_div_image_in_original_archive': False,
        'scope': 'A sufficient source-level incompatibility is established. Empty native stderr does not locate the exact first rejecting machine instruction.',
        'normal_complete_linker_build_requires_admitted_cold_compiler': True,
        'three_authored_programs_modified': False, 'capacity_changed': False,
        'new_native_or_target_execution': False, 'whole_cold_qualified': False,
        'originals_observed': observed}
    # Re-read every observed source/data file after analysis, preserving identity as content only.
    for row in observed:
        assert pin(Path(row['path']).read_bytes()) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
    (HERE / 'RESULT.json').write_text(json.dumps(output, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': output['status'], 'linker_profile': 'div',
                      'original_emission_status': 'FAIL', 'native_executed': False}))

if __name__ == '__main__':
    main()
