"""Extract the original fresh-preseed owner and validator into a single-stage observer."""
from pathlib import Path
import ast
import hashlib
import json

HERE = Path(__file__).resolve().parent

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def main():
    original = (HERE / 'observe_normal61.original.py').read_bytes()
    assert pin(original)['git_blob'] == 'f665e5917a66792980fd34953da0cb08631f77ba'
    lines = original.decode().splitlines(True)
    nodes = ast.parse(original).body
    functions = {n.name: ''.join(lines[n.lineno-1:n.end_lineno]) for n in nodes if isinstance(n, ast.FunctionDef)}
    retained = ('pin', 'git_at', 'git', 'save', 'state', 'stamp', 'ordinary', 'capture', 'retain',
                'require', 'canonical', 'blob', 'physical_source_snapshot', 'validate_fresh_preseed', 'run_fresh_preseed')
    constants = {}
    for node in nodes:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                constants[node.targets[0].id] = ast.literal_eval(node.value)
            except (TypeError, ValueError):
                pass
    header = '''"""Observe only the original normal fresh-preseed stage on a new fixed source.

The complete original owner and validator are retained. The prior source53,
preseed, preparation and construct results are not transferred. The root agent
owns all source mutation and the subsequent ordinary normal11 stage.
"""
from pathlib import Path
import gzip, hashlib, json, os, platform, re, signal, stat, subprocess, sys, time, traceback

HERE = Path(__file__).resolve().parent
CONFIG_PIN = None
SOURCE = None
HEAD = None
TREE = None
SOURCE_COUNT = None
SOURCE_BYTES = None
OUT = HERE / 'attempt001'
TMP = HERE / 'attempt001-tmp'
SUPPLIER = OUT / 'inputs'
PRESEED = OUT / 'fresh-preseed'
captured = {}
report = {}
env = {}

'''
    for key in ('PREPARATION_OWNER_PIN', 'ROOT_ROWS', 'EXPECTED_SEED_SOURCES', 'EXPECTED_SEED_CALLS', 'EXPECTED_PRODUCTS'):
        header += key + ' = ' + repr(constants[key]) + '\n'
    body = '\n\n'.join(functions[name] for name in retained) + '\n\n'
    tail = '''def main():
    global SOURCE, HEAD, TREE, SOURCE_COUNT, SOURCE_BYTES, env, report
    require(CONFIG_PIN is not None, 'new source bindings are UNBOUND; no native stage may run')
    config_raw = ordinary(HERE / 'INPUTS.json')[0]
    require(pin(config_raw) == {k: CONFIG_PIN[k] for k in ('bytes', 'sha256')}
            and blob(config_raw) == CONFIG_PIN['git_blob'], 'bound configuration bytes differ')
    cfg = json.loads(config_raw)
    for key in ('source', 'head', 'tree', 'source_count', 'source_bytes', 'authority'):
        require(cfg[key] is not None, 'source-ready binding missing: ' + key)
    SOURCE = Path(cfg['source']).absolute()
    HEAD, TREE, SOURCE_COUNT, SOURCE_BYTES = (cfg[k] for k in ('head', 'tree', 'source_count', 'source_bytes'))
    require(sys.platform == 'linux' and sys.version_info[:2] == (3, 12) and platform.machine() == 'x86_64',
            'original Linux CPython 3.12 compiler host required')
    require(not OUT.exists() and not TMP.exists(), 'unique fresh-preseed output already exists')
    require(not HERE.is_relative_to(SOURCE) and not SOURCE.is_relative_to(HERE), 'source and observer overlap')
    require(cfg['normal_scope'] == {'invocations': 61, 'source_roles': 16, 'products': 6,
                                  'historical_roots': 7, 'per_call_seconds': 30,
                                  'owner_seconds': 600, 'term_seconds': 3, 'kill_seconds': 3},
            'original finite scope or limits changed')
    os.umask(0o022)
    OUT.mkdir(mode=0o700)
    TMP.mkdir(mode=0o700)
    SUPPLIER.mkdir(mode=0o700)
    os.environ['TMPDIR'] = str(TMP)
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.environ['PYTHONNOUSERSITE'] = '1'
    sys.dont_write_bytecode = True
    env = dict(os.environ)
    env.pop('HIA_ARTIFACT_TOKEN', None)
    for key in ('PYTHONPATH', 'PYTHONHOME', 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE',
                'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
        env.pop(key, None)
    env.update(PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1',
               GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null', TMPDIR=str(TMP))
    started = time.monotonic()
    report = {'schema': 'hepta.audit.current-source-original-fresh61.v1', 'status': 'RUNNING',
        'source': str(SOURCE), 'source_head': HEAD, 'source_tree': TREE,
        'fresh_preseed_attempted': False, 'fresh_preseed_passed': False,
        'native_preparation_attempted': False, 'normal11_owner': 'root',
        'source_control_tests_reexecuted': False, 'source53_qualification_claimed': False,
        'prior_preseed_execution_reused': False, 'prior_qualification_transferred': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
        'installed_entry_executed': False, 'calls': [], 'limits': cfg['normal_scope'],
        'local_component_observation': True, 'github_actions_run_claimed': False}
    before = None
    try:
        available = sorted(os.sched_getaffinity(0))
        require(bool(available), 'runner has no allowed CPU')
        selected_cpu = available[0]
        os.sched_setaffinity(0, {selected_cpu})
        require(os.sched_getaffinity(0) == {selected_cpu}, 'original single CPU affinity not applied')
        prior_nice = os.getpriority(os.PRIO_PROCESS, 0)
        if prior_nice < 10:
            os.nice(10 - prior_nice)
        report['environment'] = {'python': sys.version, 'executable': sys.executable,
            'platform': platform.platform(), 'cpu_affinity_before': available,
            'cpu_affinity_actual': sorted(os.sched_getaffinity(0)), 'nice_before': prior_nice,
            'nice_actual': os.getpriority(os.PRIO_PROCESS, 0), 'cpu_quota_changed': False, 'new_memory_limit': None}
        own = retain(Path(__file__).absolute())
        retain(HERE / 'INPUTS.json', CONFIG_PIN)
        retain(HERE / 'observe_normal61.original.py', cfg['original_observer'])
        marker = b'    begin, timed = time.monotonic(), False\\n'
        starts = [m.start() for m in re.finditer(re.escape(marker), own)]
        require(len(starts) == 1 and pin(own[starts[0]:starts[0]+1347]) == PREPARATION_OWNER_PIN,
                'complete original 600+3+3 owner block differs')
        report['original_fresh_preseed_owner'] = PREPARATION_OWNER_PIN
        report['state_before'] = state(SOURCE)
        require(report['state_before']['head'] == HEAD and report['state_before']['head_tree'] == TREE
                and report['state_before']['status'] == '', 'source-ready Git state differs')
        before, report['source_before'] = capture('SOURCE_BEFORE', True)
        report['preseed_source_physical_before'] = physical_source_snapshot('PRESEED_PHYSICAL_BEFORE', before)
        authority = retain(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json', cfg['authority'])
        document = json.loads(authority)
        require(set(document) == {'schema', 'paths'} and document['paths'] == sorted(set(document['paths']))
                and len(document['paths']) == cfg['authority']['paths'], 'actual authority inventory differs')
        for name, expected in EXPECTED_SEED_SOURCES.items():
            retain(SOURCE / name, expected)
        for name, expected in cfg['source_authors'].items():
            retain(SOURCE / name, expected)
        receipt_raw = retain(Path(cfg['root_receipt']['path']), cfg['root_receipt'])
        receipt = json.loads(receipt_raw)
        require([{k: r[k] for k in ('name', 'bytes', 'sha256')} for r in receipt['bootstrap']] == ROOT_ROWS,
                'original seven-root manifest differs')
        for row in receipt['bootstrap']:
            retain(Path(row['path']), row)
        root_receipt = SUPPLIER / 'root-transport-locators.json'
        with root_receipt.open('xb') as stream:
            stream.write(receipt_raw)
        retain(root_receipt, cfg['root_receipt'])
        report['root_manifest'] = {'path': str(root_receipt), **pin(receipt_raw)}
        save()
        first_error = None
        after_error = None
        try:
            run_fresh_preseed(root_receipt)
            validate_fresh_preseed()
        except BaseException:
            first_error = sys.exc_info()
        finally:
            try:
                if (PRESEED / 'report.json').is_file():
                    raw = ordinary(PRESEED / 'report.json')[0]
                    report['original_preseed_terminal_report'] = {'path': str(PRESEED / 'report.json'), **pin(raw)}
            except BaseException:
                after_error = sys.exc_info()
                report['preseed_report_read_error'] = traceback.format_exc()
            try:
                after, report['preseed_source_after'] = capture('PRESEED_SOURCE_AFTER', True)
                require(after == before and state(SOURCE) == report['state_before'], 'preseed changed source bytes or Git state')
                report['preseed_source_physical_after'] = physical_source_snapshot('PRESEED_PHYSICAL_AFTER', after)
                first, last = report['preseed_source_physical_before'], report['preseed_source_physical_after']
                require({k: v for k, v in first.items() if k != 'path'} == {k: v for k, v in last.items() if k != 'path'},
                        'preseed changed source physical identity')
                report['preseed_source_unchanged'] = True
            except BaseException:
                if after_error is None:
                    after_error = sys.exc_info()
                report['preseed_source_after_error'] = traceback.format_exc()
                report['preseed_source_unchanged'] = False
        if first_error is not None:
            raise first_error[1].with_traceback(first_error[2])
        if after_error is not None:
            raise after_error[1].with_traceback(after_error[2])
        require(len(report['calls']) == 1 and report['fresh_preseed_passed'], 'one original preseed stage required')
        report['status'] = 'PASS'
    except BaseException:
        report['status'] = 'FAIL'
        report['error'] = traceback.format_exc()
        traceback.print_exc()
    finally:
        errors = []
        if before is not None:
            try:
                after, report['source_after'] = capture('SOURCE_AFTER', True)
                require(after == before and state(SOURCE) == report['state_before'], 'final source changed')
            except BaseException:
                errors.append({'phase': 'final-source', 'error': traceback.format_exc()})
        after_captured = {}
        for path, expected in captured.items():
            try:
                raw, info = ordinary(Path(path))
                actual = {'pin': pin(raw), 'stamp': stamp(info),
                          'physical_identity_required': expected['physical_identity_required']}
                after_captured[path] = actual
                require(actual['pin'] == expected['pin'] and
                        (not expected['physical_identity_required'] or actual['stamp'] == expected['stamp']), path)
            except BaseException:
                errors.append({'phase': 'captured-input', 'path': path, 'error': traceback.format_exc()})
        report['captured_inputs_before'] = captured
        report['captured_inputs_after'] = after_captured
        report['all_captured_inputs_attempted'] = True
        report['postflight_errors'] = errors
        if errors:
            report['status'] = 'FAIL'
        report['wall_seconds'] = time.monotonic() - started
        save()
        print(json.dumps({k: report.get(k) for k in ('status', 'source_head', 'fresh_preseed_passed',
              'preseed_source_unchanged', 'wall_seconds', 'whole_cold_qualified')}, sort_keys=True), flush=True)
    raise SystemExit(0 if report['status'] == 'PASS' else 1)

if __name__ == '__main__':
    main()
'''
    code = (header + body + tail).encode()
    ast.parse(code)
    target = HERE / 'observe_fresh61.unbound.py'
    with target.open('xb') as f:
        f.write(code)
    target.chmod(0o600)
    built_lines = code.decode().splitlines(True)
    built = {n.name: ''.join(built_lines[n.lineno-1:n.end_lineno])
             for n in ast.parse(code).body if isinstance(n, ast.FunctionDef)}
    assert all(built[name] == functions[name] for name in retained)
    marker = b'    begin, timed = time.monotonic(), False\n'
    start = code.index(marker)
    assert code.count(marker) == 1
    assert {k: pin(code[start:start+1347])[k] for k in ('bytes', 'sha256')} == constants['PREPARATION_OWNER_PIN']
    template = {'schema': 'hepta.current-fresh61.fixed-inputs.v1',
        'source': None, 'head': None, 'tree': None, 'source_count': None, 'source_bytes': None, 'authority': None,
        'source_authors': None, 'original_observer': pin(original),
        'root_receipt': {'path': str(HERE.parent / 'preseed-current-source-peer-001/root-transport-locators.json'),
                         'bytes': 2241, 'sha256': '7a114ff03f1538c330a919a9be0287e28e70f882e2891d7d90635d4b7c6c78e0',
                         'git_blob': '43cebd0d3efb6346f407a67969516b68ac15695d'},
        'normal_scope': {'invocations': 61, 'source_roles': 16, 'products': 6, 'historical_roots': 7,
                         'per_call_seconds': 30, 'owner_seconds': 600, 'term_seconds': 3, 'kill_seconds': 3}}
    for name, value in [('INPUTS.template.json', template), ('STATIC_REVIEW.json', {
        'schema': 'hepta.current-fresh61.unbound-static.v1', 'status': 'STATIC_ONLY_UNBOUND',
        'original': pin(original), 'observer': pin(code), 'retained_functions': list(retained),
        'all_15_complete_function_bytes_equal': True, 'original_owner_block': constants['PREPARATION_OWNER_PIN'],
        'original_61_call_inventory_equal': True, 'original_16_source_pins_equal': True,
        'original_6_products_equal': True, 'separate_normal11': True,
        'source_ready_received': False, 'native_calls': 0, 'installed_entry_executed': False,
        'source53_original_gate_reused': False, 'whole_cold_qualified': False,
        'adaptation': 'Local single-stage observer. Original owner, validation and complete source snapshots retained; GitHub transport and normal11 omitted because Root owns the new source and next stage. Keep single-CPU and nice-10 settings. Actual source fields and config pin remain unbound.'})]:
        raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
        with (HERE / name).open('xb') as f:
            f.write(raw)
        (HERE / name).chmod(0o600)
    print(json.dumps({'observer': pin(code), 'functions': len(retained), 'owner': constants['PREPARATION_OWNER_PIN'],
                      'config_unbound': True, 'native_calls': 0}, sort_keys=True))

if __name__ == '__main__':
    main()
