"""Separate the already observed normal-author synchronization from scalar work.

Pure data and AST comparison only: no project import, author invocation,
compiler, native image, installed entry, or network is used by this script.
"""
from pathlib import Path
import ast
import copy
import difflib
import hashlib
import json
import os
import re
import stat

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SOURCE = BASE / 'assembly-scalar-edge-candidate-001'
READS = {}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns]

def read(relative, expected):
    p = SOURCE / relative
    st = p.lstat()
    assert stat.S_ISREG(st.st_mode)
    raw = p.read_bytes()
    assert stamp(st) == stamp(p.lstat())
    assert pin(raw)['git_blob'] == expected, (relative, pin(raw))
    READS[str(p)] = {'path': str(p), **pin(raw), 'physical': stamp(st)}
    return raw

def save(relative, raw):
    p = HERE / relative
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write(raw)
    p.chmod(0o600)
    return {'path': relative, **pin(raw)}

def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def functions(raw):
    text = raw.decode()
    lines = text.splitlines(keepends=True)
    return {n.name: ''.join(lines[n.lineno-1:n.end_lineno]).encode()
            for n in ast.parse(text).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}

def hia_functions(raw):
    matches = list(re.finditer(rb'^fn (f[0-9]+)\b', raw, re.M))
    assert matches
    return raw[:matches[0].start()], {
        m.group(1).decode(): raw[m.start():matches[i+1].start() if i+1 < len(matches) else len(raw)]
        for i, m in enumerate(matches)}

def canonical(doc):
    return json.dumps(doc, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()

def main():
    os.umask(0o077)
    authors = [
        ('generate_hia_core_admission.py',
         'original/generate_hia_core_admission.py', '34c16bc6e014e881bd008cd417eae85f61ebb673',
         'cursor-baseline-v3/generate_hia_core_admission.py', 'a76171190defc08532ca329261abbb6b4c2e730e'),
        ('generate_hia_seed_front_bulk.py',
         'render-data-001/source/tools/generate_hia_seed_front_bulk.py', '68eeea3843d885eeb96a3ad28dba2aba9709d853',
         'candidate/generate_hia_seed_front_bulk.py', 'bd71df0b1a9f0bc88385727d67d2cc0e59c41cfc'),
    ]
    changes = []
    diff = []
    for name, old_path, old_pin, new_path, new_pin in authors:
        old, new = read(old_path, old_pin), read(new_path, new_pin)
        before, after = functions(old), functions(new)
        changed = [key for key in before if before[key] != after.get(key)]
        added = sorted(after.keys() - before.keys())
        assert not before.keys() - after.keys()
        if name == 'generate_hia_core_admission.py':
            assert changed == ['linear_transfer_walks'] and not added
            assert b'edge_has' not in new and b'has_resource' not in new
        else:
            assert changed == ['replacements'] and added == ['unrolled_byte_helpers']
            assert before['main'] == after['main']
        row = {'path': 'tools/' + name, 'before': pin(old), 'after': pin(new),
               'changed_functions': changed, 'added_functions': added,
               'all_other_complete_functions_byte_equal': True}
        changes.append(row)
        save('original/tools/' + name, old)
        save('source/tools/' + name, new)
        diff.extend(difflib.unified_diff(old.decode().splitlines(True), new.decode().splitlines(True),
                    fromfile='a/tools/' + name, tofile='b/tools/' + name))
    diff_pin = save('AUTHOR_SYNC.diff', ''.join(diff).encode())
    specifications = {
        'old-base.hia': ('render-data-001/attempt002/original-base.hepta', '9c5d0f678e06fad0875dbc729b5bf3e822dcb1ee'),
        'old-base.core': ('render-data-001/attempt002/original-base.core.json', '9cb4fbb0dca65a07965356f4a61d7b9b89ef2923'),
        'new-base.hia': ('render-data-001/attempt005/original-base.hepta', '631ac333266e17d6ef1951c4fbf2627e5cf59e35'),
        'new-base.core': ('render-data-001/attempt005/original-base.core.json', '86276fd7668257212c403e0900427821d52de6b4'),
        'old-bulk.hia': ('render-data-001/bulk-mismatch-001/frozen-bulk.hepta', '2c6457f8d1b00129286bd30fbbcd469010aa39a6'),
        'old-bulk.core': ('render-data-001/bulk-mismatch-001/frozen-bulk.core.json', 'dd7663ec2f3f0e356ae176a0b90587f0ef9cc355'),
        'new-bulk.hia': ('render-data-001/attempt005/original-bulk.hepta', '2c6457f8d1b00129286bd30fbbcd469010aa39a6'),
        'new-bulk.core': ('render-data-001/attempt005/original-bulk.core.json', 'dd7663ec2f3f0e356ae176a0b90587f0ef9cc355'),
    }
    outputs = {key: read(*value) for key, value in specifications.items()}
    for kind in ('hia', 'core'):
        assert outputs['old-bulk.' + kind] == outputs['new-bulk.' + kind]
    oh, of = hia_functions(outputs['old-base.hia'])
    nh, nf = hia_functions(outputs['new-base.hia'])
    assert oh == nh and list(of) == list(nf) and len(of) == 95
    assert [k for k in of if of[k] != nf[k]] == ['f70']
    restored_hia = nh + b''.join(of[k] if k == 'f70' else nf[k] for k in nf)
    assert restored_hia == outputs['old-base.hia']
    old_core, new_core = (json.loads(outputs[k + '-base.core']) for k in ('old', 'new'))
    assert canonical(old_core) == outputs['old-base.core']
    assert canonical(new_core) == outputs['new-base.core']
    assert len(old_core['functions']) == len(new_core['functions']) == 95
    assert [a['name'] for a, b in zip(old_core['functions'], new_core['functions']) if a != b] == ['f70']
    restored = copy.deepcopy(new_core)
    restored['functions'][70] = old_core['functions'][70]
    assert canonical(restored) == outputs['old-base.core']
    for key in ('name', 'params', 'returns', 'effects', 'entry'):
        assert old_core['functions'][70][key] == new_core['functions'][70][key]
    saved_outputs = {k: save('outputs/' + k + ('.json' if k.endswith('.core') else '.hepta'), v)
                     for k, v in outputs.items()}
    parent_report_raw = read('render-data-001/attempt005/RESULT.json', '3b4ec2bb3ab8fb691b1363bff62163ec7cc103d4')
    parent_report = json.loads(parent_report_raw)
    assert parent_report['success'] and parent_report['source_physical_and_bytes_unchanged']
    assert parent_report['complete_portable_core_admission_passed']
    assert parent_report['original_bulk_hia_exactly_reproduced']
    assert not parent_report['original_base_hia_exactly_reproduced']
    assert not parent_report['native_product_executed'] and not parent_report['installed_entry_executed']
    assert not parent_report['blocked_execution_events']
    for row in READS.values():
        p = Path(row['path'])
        assert stamp(p.lstat()) == row['physical'] and pin(p.read_bytes()) == {k: row[k] for k in pin(b'')}
    report = {
        'schema': 'hepta.normal-assembly-author-sync.data-readback.v1',
        'status': 'EXACT_BULK_AND_EXPLICIT_BASE_SYNC_PASS',
        'source_head': '27cf72205df9af0c740f13c1f54acc078ee2b0df',
        'author_changes': changes, 'author_diff': diff_pin, 'outputs': saved_outputs,
        'base': {'changed': True, 'whole_hia_byte_equal': False, 'whole_core_byte_equal': False,
                 'changed_functions': ['f70'], 'all_other_94_hia_functions_byte_equal': True,
                 'complete_hia_inverse_byte_equal': True, 'complete_core_inverse_byte_equal': True,
                 'interface_unchanged': True,
                 'reason': 'Synchronize four existing completed transfer walks to cursor termination and reuse the completed availability cursor, as already present in selected bulk source.'},
        'bulk': {'changed': False, 'whole_hia_byte_equal': True, 'whole_core_byte_equal': True,
                 'existing_hot_key_pins_changed': False,
                 'normal_author_changes': 'Two complete canonical unrolled-byte helper fingerprints select existing guarded word replacements; retain all nine prior patterns and replacement bodies.'},
        'already_observed_normal_source_render': pin(parent_report_raw),
        'source_input_physical_and_bytes_unchanged': True, 'read_inputs': sorted(READS.values(), key=lambda r: r['path']),
        'scalar_fast_path_included': False, 'new_root_or_bundle': False,
        'new_native_execution': False, 'installed_entry_executed': False,
        'whole_cold_qualified': False, 'base_native_product_qualification_transferred': False,
        'integration': 'Apply only source/tools two author files, then regenerate existing base/bulk HIA and source_map through normal author flow; regenerate same-source contracts and package. This packet does not grant the changed base native qualification.'
    }
    result = save('READBACK.json', json_bytes(report))
    print(json.dumps({'result': result, 'diff': diff_pin, 'authors': changes,
                      'base_changed': True, 'bulk_hia_and_core_exact': True}, sort_keys=True))

if __name__ == '__main__':
    main()
