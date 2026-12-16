"""Retain normal source authoring and bounded symbolic observations, no native execution."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import os
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'source'
OUT = HERE / 'source-observation-001'
BASE = 'd03881fc5279169b9c0a4ceb53241d75d258f1fc'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def capture(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError('source is not regular')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read()
        after = os.fstat(fd)
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
        if any(getattr(before, k) != getattr(after, k) for k in fields):
            raise ValueError('source changed during capture')
        return raw, {'path': str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name,
                     **pin(raw), 'physical': {k: getattr(after, k) for k in fields}}
    finally:
        os.close(fd)


def save(name, raw):
    with (OUT / name).open('xb') as stream:
        stream.write(raw)


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def main():
    os.umask(0o077)
    OUT.mkdir(mode=0o700)
    started = time.monotonic_ns()
    result = {'schema': 'hepta.audit.cold-sha-eight-source-observation.v1',
              'source_head': BASE, 'status': 'STARTED', 'native_calls': 0,
              'external_assembler_calls': 0, 'normal_product_selection_changed': False,
              'performance_claimed': False, 'whole_cold_qualified': False,
              'executed_python_code_attested': False}
    paths = []
    before = []
    error = None
    try:
        actual = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()
        if actual != BASE:
            raise ValueError('fixed source checkout differs')
        raw_tree = subprocess.check_output(['git', 'ls-tree', '-r', '-z', 'HEAD'], cwd=ROOT)
        entries = {}
        for entry in raw_tree.split(b'\0'):
            if not entry:
                continue
            head, name = entry.split(b'\t', 1)
            mode, kind, digest = head.decode().split()
            entries[name.decode()] = (mode, kind, digest)
        paths = [ROOT / path for path in entries if path.endswith('.py')]
        paths += [ROOT / 'tools/hia_cold_sha_rolling_eight.py',
                  ROOT / 'tests/test_hia_cold_sha_rolling_eight.py',
                  Path(__file__).resolve()]
        for path in paths:
            _, observed = capture(path)
            if observed['path'] in entries and observed['git_blob'] != entries[observed['path']][2]:
                raise ValueError('tracked source differs: ' + observed['path'])
            before.append(observed)
        save('SOURCE_BEFORE.json', json_bytes(before))
        if any(key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST') for key in os.environ):
            raise ValueError('unexpected installed provider selection')
        sys.path.insert(0, str(ROOT))
        from hepta import hia_default_native
        if hia_default_native._capture_package() is not None:
            raise ValueError('source author requires the unchanged portable checkout')
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from tools.generate_hia_cold_sha_alias import document, rolling_nonalias_source
        from tools.hia_cold_sha_rolling_eight import source_program
        from tests.test_hia_cold_sha_rolling_schedule import DAG, observe
        old = rolling_nonalias_source()
        new = source_program(old)
        result['variants'] = {}
        for label, source in (('original', old), ('candidate', new)):
            doc = document(source, 'cold_sha256_nonalias_rolling', literal_operands=True)
            hia = render_assembly(doc).encode()
            canonical = assemble_program(hia).canonical_bytes
            if label == 'original':
                expected = ROOT / 'examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta'
                expected_raw, expected_observed = capture(expected)
                if hia != expected_raw or expected_observed['git_blob'] != entries[str(expected.relative_to(ROOT))][2]:
                    raise ValueError('complete original normal HIA did not reproduce')
            save(label + '.source.py.txt', source.encode())
            save(label + '.hepta', hia)
            save(label + '.canonical.json', canonical)
            blocks = [b for f in doc['functions'] for b in f['blocks']]
            edges = [e for b in blocks for e in ([b['term']] if b['term']['op'] == 'jump'
                     else [b['term']['then'], b['term']['else']] if b['term']['op'] == 'branch' else [])]
            result['variants'][label] = {
                'source': pin(source.encode()), 'hia': pin(hia), 'canonical': pin(canonical),
                'functions': len(doc['functions']), 'blocks': len(blocks),
                'operations': sum(len(b['ops']) for b in blocks),
                'max_block_local_slots': max(len(b['params']) + sum(len(op['out']) for op in b['ops']) for b in blocks),
                'max_edge_arguments': max(len(e['args']) for e in edges),
                'core_round_trip_checked_by_existing_normal_author': True,
            }
        dag = DAG()
        old_machine, expected = observe(ast.parse(old), dag)
        new_machine, actual = observe(ast.parse(new), dag)
        if (expected != actual or old_machine.loads != new_machine.loads
                or old_machine.writes != new_machine.writes):
            raise ValueError('complete symbolic state or ordered memory trace differs')
        symbolic = {'schema': 'hepta.audit.cold-sha-eight-symbolic-observation.v1',
                    'initial_words': 148, 'shared_expression_dag': dag.nodes,
                    'original': expected, 'candidate': actual,
                    'original_loads': old_machine.loads, 'candidate_loads': new_machine.loads,
                    'original_writes': old_machine.writes, 'candidate_writes': new_machine.writes,
                    'original_loops': old_machine.loops, 'candidate_loops': new_machine.loops,
                    'interpreter': pin((ROOT / 'tests/test_hia_cold_sha_rolling_schedule.py').read_bytes()),
                    'native_or_hardware_semantics_proved': False}
        save('SEMANTIC_OBSERVATIONS.json', json_bytes(symbolic))
        save('SOURCE.diff', ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
             fromfile='original-four-round-source', tofile='candidate-eight-round-source')).encode())
        result.update(status='SOURCE_CANDIDATE_PASS', complete_original_hia_reproduced=True,
                      symbolic_final_words=148, ordered_schedule_writes=64,
                      ordered_state_loads=170, ordered_state_writes=72,
                      complete_ordered_memory_trace_equal=True,
                      old_loop_visits=list(range(16, 64, 4)), new_loop_visits=list(range(16, 64, 8)))
        imports = []
        for module in list(sys.modules.values()):
            name = getattr(module, '__file__', None)
            if name and str(name).startswith(str(ROOT) + '/') and name.endswith('.py'):
                _, observed = capture(Path(name))
                if observed not in before:
                    raise ValueError('executed source not in complete captured input map')
                imports.append(observed['path'])
        result['actual_imported_local_sources'] = sorted(set(imports))
    except BaseException as exc:
        error = exc
        result['status'] = 'FAIL'
        result['error'] = {'type': type(exc).__name__, 'message': str(exc)}
    finally:
        after = [capture(path)[1] for path in paths]
        save('SOURCE_AFTER.json', json_bytes(after))
        result['complete_input_bytes_and_physical_identity_unchanged'] = before == after
        if before != after:
            result['status'] = 'FAIL'
        result['source_records'] = len(before)
        result['wall_ns'] = time.monotonic_ns() - started
        save('RESULT.json', json_bytes(result))
    print(json.dumps(result, sort_keys=True))
    if error is not None:
        raise error
    if result['status'] != 'SOURCE_CANDIDATE_PASS':
        raise RuntimeError('source candidate observation failed')


if __name__ == '__main__':
    main()
