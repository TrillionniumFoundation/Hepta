"""Copy successful source-generation evidence into immutable Git objects only."""
import time
STARTED = time.monotonic()
import argparse
import ast
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import traceback
import urllib.error
import urllib.request

MAX_PART_BYTES = 262144
API = 'https://api.github.com/repos/TrillionniumFoundation/Hepta/'
POST_PATHS = {'git/blobs', 'git/trees', 'git/commits'}
NEXT_WRITE = 0.0
CALLS = []
CREATED = {}
TOKEN = None
DEADLINE = STARTED + 600
OUTPUT = None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError('immutable Git API redirects are not admitted')


HTTP = urllib.request.build_opener(NoRedirect())


def require(value, message):
    if not value:
        raise ValueError(message)


def tick():
    require(time.monotonic() < DEADLINE, 'new metadata-only 600 second object publication deadline')


def digest(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def wire(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False,
                       sort_keys=True, indent=2) + '\n').encode()


def save(name, value):
    raw = wire(value)
    path = OUTPUT / name
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    require(path.read_bytes() == raw, 'publication record differs')
    return digest(raw)


def request(method, path, payload=None):
    global NEXT_WRITE
    require((method == 'POST' and path in POST_PATHS)
            or (method == 'GET' and re.fullmatch(
                r'git/(blobs|trees|commits)/[0-9a-f]{40}(\?recursive=1)?', path)),
            'only immutable Git object API paths are admitted')
    tick()
    if method == 'POST':
        delay = NEXT_WRITE - time.monotonic()
        if delay > 0:
            require(delay < DEADLINE - time.monotonic(), 'write pacing exceeds publication deadline')
            time.sleep(delay)
        tick()
        NEXT_WRITE = time.monotonic() + 1.0
    body = None if payload is None else json.dumps(payload, separators=(',', ':')).encode()
    entry = {'method': method, 'path': path, 'started_monotonic': time.monotonic(),
             'request_body': None if body is None else digest(body)}
    CALLS.append(entry)
    headers = {'Accept': 'application/vnd.github+json',
               'Authorization': 'Bearer ' + TOKEN,
               'X-GitHub-Api-Version': '2022-11-28',
               'User-Agent': 'hia-cloud143-reviewed-source-originals'}
    if body is not None:
        headers['Content-Type'] = 'application/json'
    try:
        req = urllib.request.Request(API + path, data=body, headers=headers, method=method)
        with HTTP.open(req, timeout=min(15.0, DEADLINE - time.monotonic())) as response:
            entry['status'] = response.status
            chunks = []
            response_bytes = 0
            while True:
                tick()
                chunk = response.read(65536)
                if not chunk:
                    break
                response_bytes += len(chunk)
                require(response_bytes <= 32 * 1024 * 1024,
                        'immutable Git API response exceeds the explicit 32 MiB bound')
                chunks.append(chunk)
            raw = b''.join(chunks)
        tick()
        entry['response'] = digest(raw)
        value = json.loads(raw)
        if type(value) is dict and type(value.get('sha')) is str:
            entry['sha'] = value['sha']
        return value
    except BaseException as error:
        # Headers, token and authenticated Request are never serialized.
        entry['error_type'] = type(error).__name__
        if isinstance(error, urllib.error.HTTPError):
            entry['status'] = error.code
        raise RuntimeError('immutable Git object API failed: ' + method + ' ' + path) from None
    finally:
        entry['elapsed_seconds'] = time.monotonic() - entry['started_monotonic']


def blob(raw):
    expected = digest(raw)
    sha = expected['git_blob']
    if sha in CREATED:
        require(CREATED[sha] == expected, 'object digest collision in publication input')
        return sha
    result = request('POST', 'git/blobs', {
        'content': base64.b64encode(raw).decode('ascii'), 'encoding': 'base64'})
    require(result.get('sha') == sha, 'created blob SHA differs')
    got = request('GET', 'git/blobs/' + sha)
    require(got.get('sha') == sha and got.get('encoding') == 'base64',
            'blob readback metadata differs')
    original = base64.b64decode(''.join(got['content'].split()), validate=True)
    require(original == raw and got.get('size') == len(raw), 'full blob bytes differ')
    CREATED[sha] = expected
    return sha


def safe_name(name):
    require(type(name) is str and bool(name), 'invalid artifact path type')
    path = PurePosixPath(name)
    require(bool(path.parts) and not path.is_absolute() and path.as_posix() == name
            and all(part not in ('', '.', '..') for part in path.parts), 'invalid artifact path')
    return name


def complete_owner(value, seconds):
    return (type(value.get('returncode')) is int
            and type(value.get('supervisor_returncode')) is int
            and value.get('status') == 'OWNED_PROCESS_COMPLETED'
            and value.get('returncode') == value.get('supervisor_returncode') == 0
            and value.get('qualification_seconds') == seconds
            and value.get('cleanup_seconds') == 3
            and value.get('exit_observed_before_deadline') is True
            and value.get('timed_out') is False
            and value.get('cleanup', {}).get('complete') is True
            and value['cleanup'].get('observed_echild') is True
            and value['cleanup'].get('remaining_direct_children') == [])


def read_exact(common, root, name, expected=None):
    safe_name(name)
    path = root / name
    require(path.resolve(strict=True) == path, 'evidence path uses a symbolic link')
    before = common.pin(path)
    if expected is not None:
        require(before == {k: expected[k] for k in ('bytes', 'sha256', 'git_blob', 'native9')},
                'indexed execution original changed: ' + name)
    raw = path.read_bytes()
    require(digest(raw) == {k: before[k] for k in ('bytes', 'sha256', 'git_blob')}
            and common.pin(path) == before, 'complete original read changed: ' + name)
    return raw, before


def file_parts(name, raw, number, entries):
    parts = []
    for index, offset in enumerate(range(0, max(1, len(raw)), MAX_PART_BYTES)):
        piece = raw[offset:offset + MAX_PART_BYTES]
        encoded = base64.b64encode(piece) + b'\n'
        sha = blob(encoded)
        path = 'originals/%04d/%05d.base64' % (number, index)
        entries.append({'path': path, 'mode': '100644', 'type': 'blob', 'sha': sha})
        parts.append({'path': path, 'offset': offset, **digest(piece),
                      'encoded': digest(encoded)})
    return {'path': name, **digest(raw), 'parts': parts}


def validate_tree(tree_sha, expected_rows):
    value = request('GET', 'git/trees/' + tree_sha + '?recursive=1')
    require(value.get('sha') == tree_sha and value.get('truncated') is False,
            'complete Git tree readback required')
    rows = []
    for entry in value['tree']:
        if entry['type'] == 'tree':
            continue
        require(entry['type'] == 'blob', 'unexpected Git leaf kind')
        rows.append({'path': entry['path'], 'mode': entry['mode'],
                     'git_blob': entry['sha'], 'bytes': entry['size']})
    require(sorted(rows, key=lambda r: r['path'])
            == [{k: r[k] for k in ('path', 'mode', 'git_blob', 'bytes')}
                for r in sorted(expected_rows, key=lambda r: r['path'])],
            'full created tree differs from actual source rows')
    return value


def validate_related_controls(common, config, root, retained, maintained):
    selectors = common.INPUT['related_selectors']
    require(selectors == ['tests.test_hia_derived_refresh', 'tests.test_hia_construction_refresh',
                          'tests.test_hia_current_native_source_authority', 'tests.test_hia_integrated_workflow'],
            'four complete original selectors differ')
    require(maintained['full_refresh_passed'] is True and maintained['related_controls_passed'] is True
            and maintained['cli_source_controls_passed'] is True
            and maintained['cli_module_discovery_complete'] is True
            and maintained['cli_native_execution_qualified'] is False
            and maintained['proof_source_controls_passed'] is True
            and maintained['source_map_source_controls_passed'] is True
            and maintained['source_map_module_discovery_complete'] is True
            and maintained['source_map_native_execution_qualified'] is False
            and maintained['json_spans_source_controls_passed'] is True
            and maintained['json_spans_module_discovery_complete'] is True
            and maintained['json_spans_native_execution_qualified'] is False
            and maintained['optimized_direct_module_discovery_complete'] is True
            and maintained['optimized_direct_module_tests_executed'] is False
            and maintained['optimized_direct_native_execution_qualified'] is False
            and maintained['migration_source_controls_passed'] is True
            and maintained['migration_native_execution_qualified'] is False
            and maintained['program_native_module_discovery_complete'] is True
            and maintained['program_native_module_tests_executed'] is False
            and maintained['program_native_execution_qualified'] is False
            and maintained['capacity_dag_source_controls_passed'] is True
            and maintained['capacity_dag_native_execution_qualified'] is False,
            'original maintenance or CLI/proof/source-map/JSON spans/migration completion flags are not true')
    gate = common.pin(common.SOURCE / 'tools/run_hia_unittest_gate.py')
    require({k: gate[k] for k in ('bytes', 'sha256', 'git_blob')} == common.INPUT['related_gate_source'],
            'complete nonempty anomaly-free original gate source differs')
    child = ast.parse((common.AUTOMATION / 'MAINTENANCE_CHILD.py').read_bytes())
    discovery_literals = [ast.literal_eval(node.value) for node in child.body
                          if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name)
                          and t.id == 'DISCOVERY_CODE' for t in node.targets)]
    require(len(discovery_literals) == 1 and type(discovery_literals[0]) is str,
            'actual discovery source literal differs')
    expected = [
        ('refresh', [config['python'], '-B', 'tools/refresh_hia_derived.py', '--write',
                     '--report', str(root / 'maintenance/REFRESH_REPORT.json')], 1800),
        ('related-discovery', [config['python'], '-B', '-c', discovery_literals[0], json.dumps(selectors)], 180),
        ('related-full', [config['python'], '-B', 'tools/run_hia_unittest_gate.py', *selectors], 180),
        ('cli-source-discovery', [config['python'], '-B', '-c', discovery_literals[0],
                                  json.dumps(common.INPUT['cli_source_selectors'])], 180),
        ('cli-source-full', [config['python'], '-B', 'tools/run_hia_unittest_gate.py',
                             *common.INPUT['cli_source_selectors']], 180),
        ('cli-module-discovery', [config['python'], '-B', '-c', discovery_literals[0],
                                  json.dumps(common.INPUT['cli_module_selectors'])], 180),
        ('proof-source-discovery', [config['python'], '-B', '-c', discovery_literals[0],
                                    json.dumps(common.INPUT['proof_source_selectors'])], 180),
        ('proof-source-full', [config['python'], '-B', 'tools/run_hia_unittest_gate.py',
                               *common.INPUT['proof_source_selectors']], 180),
        ('source-map-source-discovery', [config['python'], '-B', '-c', discovery_literals[0],
                                         json.dumps(common.INPUT['source_map_source_selectors'])], 180),
        ('source-map-source-full', [config['python'], '-B', 'tools/run_hia_unittest_gate.py',
                                    *common.INPUT['source_map_source_selectors']], 180),
        ('source-map-module-discovery', [config['python'], '-B', '-c', discovery_literals[0],
                                         json.dumps(common.INPUT['source_map_module_selectors'])], 180),
        ('json-spans-source-discovery', [config['python'], '-B', '-c', discovery_literals[0],
                                         json.dumps(common.INPUT['json_spans_source_selectors'])], 180),
        ('json-spans-source-full', [config['python'], '-B', 'tools/run_hia_unittest_gate.py',
                                    *common.INPUT['json_spans_source_selectors']], 180),
        ('json-spans-module-discovery', [config['python'], '-B', '-c', discovery_literals[0],
                                         json.dumps(common.INPUT['json_spans_module_selectors'])], 180),
        ('optimized-direct-module-discovery', [config['python'], '-B', '-c', discovery_literals[0],
                                                json.dumps(common.INPUT['optimized_direct_module_selectors'])], 180),
        ('migration-source-discovery', [config['python'], '-B', '-c', discovery_literals[0],
                                        json.dumps(common.INPUT['migration_source_selectors'])], 180),
        ('migration-source-full', [config['python'], '-B', 'tools/run_hia_unittest_gate.py',
                                   *common.INPUT['migration_source_selectors']], 180),
        ('program-native-module-discovery', [config['python'], '-B', '-c', discovery_literals[0],
                                             json.dumps(common.INPUT['program_native_module_selectors'])], 180),
        ('capacity-dag-source-discovery', [config['python'], '-B', '-c', discovery_literals[0],
                                           json.dumps(common.INPUT['capacity_dag_source_selectors'])], 180),
        ('capacity-build-source-full', [config['python'], '-B', 'tools/run_hia_unittest_gate.py',
                                        'tests.test_hia_build_profiles'], 180),
        ('capacity-contract-source-full', [config['python'], '-B', 'tools/run_hia_unittest_gate.py',
                                           'tests.test_hia_selfhost_contract.SelfhostContractTests'], 180),
        ('dag-replay-source-full', [config['python'], '-B', 'tools/run_hia_unittest_gate.py',
                                    'tests.test_hia_lean_module_replay'], 180)]
    require(len(maintained['commands']) == len(expected), 'maintenance command result count differs')
    for record, (label, argv, maximum) in zip(maintained['commands'], expected):
        require(record['label'] == label and record['argv'] == argv
                and type(record.get('returncode')) is int and record['returncode'] == 0
                and type(record['budget_seconds']) in (int, float)
                and 0 < record['budget_seconds'] <= maximum
                and 0 <= record['elapsed_seconds'] < record['budget_seconds'],
                'actual original maintenance/control command differs: ' + label)
        for stream in ('stdout', 'stderr'):
            require(record[stream] == retained['maintenance/' + label + '.' + stream][1],
                    'actual complete command stream pin differs: ' + label + '.' + stream)
    discovery = json.loads(retained['maintenance/related-discovery.stdout'][0])
    ids = discovery['ids']
    require(discovery['selectors'] == selectors and type(discovery['count']) is int
            and type(ids) is list and discovery['count'] == len(ids) > 0
            and all(type(name) is str and '_FailedTest' not in name
                    and any(name.startswith(selector + '.') for selector in selectors) for name in ids)
            and len(ids) == len(set(ids))
            and maintained['related_natural_count'] == len(ids)
            and maintained['related_natural_ids'] == retained['maintenance/related-discovery.stdout'][1],
            'complete natural discovery differs')
    stderr = retained['maintenance/related-full.stderr'][0].decode('utf-8')
    started = re.findall(r'(?m)^[^\r\n()]+ \(([^()\r\n]+)\)(?: \.\.\.|[ \t]*\r?$)', stderr)
    summaries = re.findall(r'(?m)^Ran (\d+) tests? in [0-9.]+s\r?$', stderr)
    require(started == ids and summaries == [str(len(ids))]
            and re.search(r'\nOK\s*\Z', stderr) is not None,
            'complete original natural test order or final clean summary differs')
    cli = validate_cli_controls(common.INPUT, retained, maintained)
    proof = validate_proof_controls(common.INPUT, retained, maintained)
    source_map = validate_source_map_controls(common.INPUT, retained, maintained)
    json_spans = validate_json_spans_controls(common.INPUT, retained, maintained)
    optimized_direct = validate_optimized_direct_discovery(common.INPUT, retained, maintained)
    migration = validate_migration_controls(common.INPUT, retained, maintained)
    program_native = validate_program_native_discovery(common.INPUT, retained, maintained)
    capacity_dag = validate_capacity_dag_controls(common.INPUT, retained, maintained)
    return {'selectors': selectors, 'count': len(ids), 'ids': ids, 'cli': cli,
            'proof_source': proof, 'source_map_source': source_map,
            'json_spans_source': json_spans, 'optimized_direct_module_discovery': optimized_direct,
            'migration_source': migration,
            'program_native_module_discovery': program_native,
            'capacity_dag_source': capacity_dag,
            'actual_gate_source': {k: gate[k] for k in ('bytes', 'sha256', 'git_blob')}}


def validate_cli_controls(inputs, retained, maintained):
    source = inputs['cli_source_selectors']
    module = inputs['cli_module_selectors']
    require(source == ['tests.test_hia_cli_native.CliSourceTests']
            and module == ['tests.test_hia_cli_native']
            and inputs['cli_controls_seconds'] == 180
            and inputs['cli_native_execution_qualified'] is False,
            'explicit CLI source/discovery scope differs')
    expected_source = inputs['cli_expected_source_ids']
    expected_native = inputs['cli_expected_native_ids']
    expected_module = inputs['cli_expected_module_ids']
    require(type(expected_source) is list and type(expected_native) is list
            and type(expected_module) is list
            and len(expected_source) == len(set(expected_source)) == 28
            and len(expected_native) == len(set(expected_native)) == 41
            and len(expected_module) == len(set(expected_module)) == 69
            and all(type(name) is str and name.startswith(source[0] + '.')
                    and '_FailedTest' not in name for name in expected_source)
            and all(type(name) is str and name.startswith(module[0] + '.CliNativeTests.')
                    and '_FailedTest' not in name for name in expected_native)
            and [name for name in expected_module if name.startswith(source[0] + '.')] == expected_source
            and [name for name in expected_module if name.startswith(module[0] + '.CliNativeTests.')] == expected_native
            and set(expected_module) == set(expected_source) | set(expected_native),
            'CLI expected natural domains or partition differ')
    source_discovery = json.loads(retained['maintenance/cli-source-discovery.stdout'][0])
    module_discovery = json.loads(retained['maintenance/cli-module-discovery.stdout'][0])
    require(source_discovery == {'selectors': source, 'count': 28, 'ids': expected_source}
            and type(source_discovery['count']) is int
            and module_discovery == {'selectors': module, 'count': 69, 'ids': expected_module}
            and type(module_discovery['count']) is int,
            'actual complete CLI natural discovery differs')
    require(maintained['cli_source_natural_count'] == 28
            and maintained['cli_module_natural_count'] == 69
            and maintained['cli_native_discovered_count'] == 41
            and maintained['cli_source_natural_ids'] == retained['maintenance/cli-source-discovery.stdout'][1]
            and maintained['cli_module_natural_ids'] == retained['maintenance/cli-module-discovery.stdout'][1],
            'CLI report and complete discovery bindings differ')
    stderr = retained['maintenance/cli-source-full.stderr'][0].decode('utf-8')
    started = re.findall(r'(?m)^[^\r\n()]+ \(([^()\r\n]+)\)(?: \.\.\.|[ \t]*\r?$)', stderr)
    summaries = re.findall(r'(?m)^Ran (\d+) tests? in [0-9.]+s\r?$', stderr)
    require(started == expected_source and summaries == ['28']
            and re.search(r'\nOK\s*\Z', stderr) is not None,
            'complete CLI source order or original strict-gate result differs')
    return {'source_selectors': source, 'source_count': 28, 'source_ids': expected_source,
            'module_selectors': module, 'module_discovered_count': 69,
            'module_discovered_ids': expected_module, 'native_discovered_count': 41,
            'native_discovered_ids': expected_native, 'native_execution_qualified': False}


def validate_proof_controls(inputs, retained, maintained):
    selectors = inputs['proof_source_selectors']
    expected = inputs['proof_expected_source_ids']
    require(selectors == ['tests.test_hia_optimization_scalar_agent',
                          'tests.test_hia_optimization_resource_agent']
            and inputs['proof_controls_seconds'] == 180
            and type(inputs['proof_expected_source_count']) is int
            and inputs['proof_expected_source_count'] == 24
            and type(expected) is list
            and len(expected) == len(set(expected)) == 24
            and all(type(name) is str and '_FailedTest' not in name
                    and any(name.startswith(selector + '.') for selector in selectors)
                    for name in expected)
            and all(any(name.startswith(selector + '.') for name in expected)
                    for selector in selectors),
            'complete proof source selectors or expected natural domain differ')
    discovery = json.loads(retained['maintenance/proof-source-discovery.stdout'][0])
    require(discovery == {'selectors': selectors, 'count': 24, 'ids': expected}
            and type(discovery['count']) is int
            and maintained['proof_source_controls_passed'] is True
            and type(maintained['proof_source_natural_count']) is int
            and maintained['proof_source_natural_count'] == 24
            and maintained['proof_source_natural_ids']
                == retained['maintenance/proof-source-discovery.stdout'][1],
            'proof report and full natural discovery binding differ')
    stderr = retained['maintenance/proof-source-full.stderr'][0].decode('utf-8')
    started = re.findall(r'(?m)^[^\r\n()]+ \(([^()\r\n]+)\)(?: \.\.\.|[ \t]*\r?$)', stderr)
    summaries = re.findall(r'(?m)^Ran (\d+) tests? in [0-9.]+s\r?$', stderr)
    require(started == expected and summaries == ['24']
            and re.search(r'\nOK\s*\Z', stderr) is not None,
            'complete proof source natural order or original strict-gate result differs')
    return {'selectors': selectors, 'count': 24, 'ids': expected,
            'native_execution_qualified': False, 'formal_qualified': False}


def validate_source_map_controls(inputs, retained, maintained):
    source = inputs['source_map_source_selectors']
    module = inputs['source_map_module_selectors']
    native = inputs['source_map_native_selectors']
    require(source == [
                'tests.test_hia_complete_source_map.AgentCompleteSourceMapTests',
                'tests.test_hia_complete_source_map.CompleteSourceMapAssemblyTests',
                'tests.test_hia_complete_source_map.CompleteSourceMapSelectionTests',
                'tests.test_hia_complete_source_map.CompleteSourceMapTests',
                'tests.test_hia_module_source_map.ModuleSourceMapSourceTests']
            and module == ['tests.test_hia_complete_source_map', 'tests.test_hia_module_source_map']
            and native == ['tests.test_hia_module_source_map.ModuleSourceMapNativeTests']
            and inputs['source_map_controls_seconds'] == 180
            and inputs['source_map_native_execution_qualified'] is False,
            'source-map source/native selectors or budget differ')
    expected_source = inputs['source_map_expected_source_ids']
    expected_native = inputs['source_map_expected_native_ids']
    expected_module = inputs['source_map_expected_module_ids']
    for names, count, selectors in (
            (expected_source, 69, source), (expected_native, 22, native),
            (expected_module, 91, module)):
        require(type(names) is list and len(names) == len(set(names)) == count
                and all(type(name) is str and '_FailedTest' not in name
                        and any(name.startswith(selector + '.') for selector in selectors)
                        for name in names)
                and all(any(name.startswith(selector + '.') for name in names)
                        for selector in selectors),
                'complete expected source-map natural domain differs')
    require(set(expected_source).isdisjoint(expected_native)
            and set(expected_module) == set(expected_source) | set(expected_native)
            and [name for name in expected_module if name in set(expected_source)] == expected_source
            and [name for name in expected_module if name in set(expected_native)] == expected_native,
            'source-map source/native partition or order differs')
    source_discovery = json.loads(retained['maintenance/source-map-source-discovery.stdout'][0])
    module_discovery = json.loads(retained['maintenance/source-map-module-discovery.stdout'][0])
    require(source_discovery == {'selectors': source, 'count': 69, 'ids': expected_source}
            and type(source_discovery['count']) is int
            and module_discovery == {'selectors': module, 'count': 91, 'ids': expected_module}
            and type(module_discovery['count']) is int
            and maintained['source_map_source_controls_passed'] is True
            and maintained['source_map_module_discovery_complete'] is True
            and maintained['source_map_native_execution_qualified'] is False
            and type(maintained['source_map_source_natural_count']) is int
            and maintained['source_map_source_natural_count'] == 69
            and type(maintained['source_map_module_natural_count']) is int
            and maintained['source_map_module_natural_count'] == 91
            and type(maintained['source_map_native_discovered_count']) is int
            and maintained['source_map_native_discovered_count'] == 22
            and maintained['source_map_source_natural_ids']
                == retained['maintenance/source-map-source-discovery.stdout'][1]
            and maintained['source_map_module_natural_ids']
                == retained['maintenance/source-map-module-discovery.stdout'][1],
            'source-map reports and complete discovery bindings differ')
    stderr = retained['maintenance/source-map-source-full.stderr'][0].decode('utf-8')
    started = re.findall(r'(?m)^[^\r\n()]+ \(([^()\r\n]+)\)(?: \.\.\.|[ \t]*\r?$)', stderr)
    summaries = re.findall(r'(?m)^Ran (\d+) tests? in [0-9.]+s\r?$', stderr)
    require(started == expected_source and summaries == ['69']
            and re.search(r'\nOK\s*\Z', stderr) is not None,
            'complete source-map natural order or original strict-gate result differs')
    return {'source_selectors': source, 'source_count': 69, 'source_ids': expected_source,
            'module_selectors': module, 'module_discovered_count': 91,
            'module_discovered_ids': expected_module, 'native_selectors': native,
            'native_discovered_count': 22, 'native_discovered_ids': expected_native,
            'native_execution_qualified': False}


def validate_json_spans_controls(inputs, retained, maintained):
    source = inputs['json_spans_source_selectors']
    module = inputs['json_spans_module_selectors']
    native = inputs['json_spans_native_selectors']
    require(source == [
                'tests.test_hia_json_source_spans.JsonPositionsTests',
                'tests.test_hia_json_source_spans.CompositeOriginalTextTests']
            and module == ['tests.test_hia_json_source_spans']
            and native == ['tests.test_hia_json_source_spans.ModuleOriginalTextTests']
            and inputs['json_spans_controls_seconds'] == 180
            and inputs['json_spans_native_execution_qualified'] is False,
            'json-spans source/native selectors or budget differ')
    expected_source = inputs['json_spans_expected_source_ids']
    expected_native = inputs['json_spans_expected_native_ids']
    expected_module = inputs['json_spans_expected_module_ids']
    for names, count, selectors in (
            (expected_source, 11, source), (expected_native, 3, native),
            (expected_module, 14, module)):
        require(type(names) is list and len(names) == len(set(names)) == count
                and all(type(name) is str and '_FailedTest' not in name
                        and any(name.startswith(selector + '.') for selector in selectors)
                        for name in names)
                and all(any(name.startswith(selector + '.') for name in names)
                        for selector in selectors),
                'complete expected json-spans natural domain differs')
    require(set(expected_source).isdisjoint(expected_native)
            and set(expected_module) == set(expected_source) | set(expected_native)
            and [name for selector in source for name in expected_module
                 if name.startswith(selector + '.')] == expected_source
            and [name for name in expected_module if name in set(expected_native)] == expected_native,
            'json-spans source/native partition or order differs')
    source_discovery = json.loads(retained['maintenance/json-spans-source-discovery.stdout'][0])
    module_discovery = json.loads(retained['maintenance/json-spans-module-discovery.stdout'][0])
    require(source_discovery == {'selectors': source, 'count': 11, 'ids': expected_source}
            and type(source_discovery['count']) is int
            and module_discovery == {'selectors': module, 'count': 14, 'ids': expected_module}
            and type(module_discovery['count']) is int
            and maintained['json_spans_source_controls_passed'] is True
            and maintained['json_spans_module_discovery_complete'] is True
            and maintained['json_spans_native_execution_qualified'] is False
            and type(maintained['json_spans_source_natural_count']) is int
            and maintained['json_spans_source_natural_count'] == 11
            and type(maintained['json_spans_module_natural_count']) is int
            and maintained['json_spans_module_natural_count'] == 14
            and type(maintained['json_spans_native_discovered_count']) is int
            and maintained['json_spans_native_discovered_count'] == 3
            and maintained['json_spans_source_natural_ids']
                == retained['maintenance/json-spans-source-discovery.stdout'][1]
            and maintained['json_spans_module_natural_ids']
                == retained['maintenance/json-spans-module-discovery.stdout'][1],
            'json-spans reports and complete discovery bindings differ')
    stderr = retained['maintenance/json-spans-source-full.stderr'][0].decode('utf-8')
    started = re.findall(r'(?m)^[^\r\n()]+ \(([^()\r\n]+)\)(?: \.\.\.|[ \t]*\r?$)', stderr)
    summaries = re.findall(r'(?m)^Ran (\d+) tests? in [0-9.]+s\r?$', stderr)
    require(started == expected_source and summaries == ['11']
            and re.search(r'\nOK\s*\Z', stderr) is not None,
            'complete json-spans natural order or original strict-gate result differs')
    return {'source_selectors': source, 'source_count': 11, 'source_ids': expected_source,
            'module_selectors': module, 'module_discovered_count': 14,
            'module_discovered_ids': expected_module, 'native_selectors': native,
            'native_discovered_count': 3, 'native_discovered_ids': expected_native,
            'native_execution_qualified': False}


def capacity_dag_source_domain(inputs):
    fixed = [
        ('capacity-build-source-full', 'tests.test_hia_build_profiles', 18),
        ('capacity-contract-source-full', 'tests.test_hia_selfhost_contract.SelfhostContractTests', 31),
        ('dag-replay-source-full', 'tests.test_hia_lean_module_replay', 140)]
    selectors = inputs['capacity_dag_source_selectors']
    expected = inputs['capacity_dag_expected_source_ids']
    groups = inputs['capacity_dag_source_groups']
    require(selectors == [selector for _, selector, _ in fixed]
            and type(inputs['capacity_dag_controls_seconds']) is int
            and inputs['capacity_dag_controls_seconds'] == 180
            and type(inputs['capacity_dag_expected_source_count']) is int
            and inputs['capacity_dag_expected_source_count'] == 189
            and inputs['capacity_dag_native_execution_qualified'] is False
            and type(groups) is list and len(groups) == len(fixed)
            and type(expected) is list and len(expected) == 189
            and all(type(name) is str and '_FailedTest' not in name for name in expected)
            and len(set(expected)) == 189,
            'complete capacity and DAG source selector or natural domain differs')
    joined = []
    for group, (label, selector, count) in zip(groups, fixed):
        require(type(group) is dict and set(group) == {'label', 'selector', 'count', 'ids'}
                and group['label'] == label and group['selector'] == selector
                and type(group['count']) is int and group['count'] == count
                and type(group['ids']) is list and len(group['ids']) == count
                and all(type(name) is str and '_FailedTest' not in name
                        and name.startswith(selector + '.') for name in group['ids'])
                and len(set(group['ids'])) == count and group['ids'] == sorted(group['ids']),
                'complete capacity and DAG source group differs: ' + label)
        joined.extend(group['ids'])
    require(joined == expected, 'capacity and DAG natural group order differs')
    return {'selectors': selectors, 'count': 189, 'ids': expected, 'groups': groups}


def validate_capacity_dag_controls(inputs, retained, maintained):
    domain = capacity_dag_source_domain(inputs)
    discovery = json.loads(retained['maintenance/capacity-dag-source-discovery.stdout'][0])
    require(discovery == {'selectors': domain['selectors'], 'count': 189, 'ids': domain['ids']}
            and type(discovery['count']) is int
            and maintained['capacity_dag_source_controls_passed'] is True
            and maintained['capacity_dag_native_execution_qualified'] is False
            and type(maintained['capacity_dag_source_natural_count']) is int
            and maintained['capacity_dag_source_natural_count'] == 189
            and type(maintained['capacity_dag_source_group_counts']) is list
            and all(type(count) is int for count in maintained['capacity_dag_source_group_counts'])
            and maintained['capacity_dag_source_group_counts'] == [18, 31, 140]
            and maintained['capacity_dag_source_selectors'] == domain['selectors']
            and maintained['capacity_dag_source_natural_ids']
                == retained['maintenance/capacity-dag-source-discovery.stdout'][1],
            'capacity and DAG report and full natural discovery binding differ')
    for group in domain['groups']:
        stderr = retained['maintenance/' + group['label'] + '.stderr'][0].decode('utf-8')
        started = re.findall(r'(?m)^[^\r\n()]+ \(([^()\r\n]+)\)(?: \.\.\.|[ \t]*\r?$)', stderr)
        summaries = re.findall(r'(?m)^Ran (\d+) tests? in [0-9.]+s\r?$', stderr)
        require(started == group['ids'] and summaries == [str(group['count'])]
                and re.search(r'\nOK\s*\Z', stderr) is not None,
                'complete capacity and DAG source natural order or strict-gate result differs: ' + group['label'])
    return {**domain, 'native_execution_qualified': False, 'formal_qualified': False}


def validate_capacity_dag_outer(final, maintained):
    for document in (final, maintained):
        require(document['capacity_dag_source_controls_passed'] is True
                and document['capacity_dag_native_execution_qualified'] is False
                and type(document['capacity_dag_source_natural_count']) is int
                and document['capacity_dag_source_natural_count'] == 189
                and type(document['capacity_dag_source_group_counts']) is list
                and all(type(count) is int for count in document['capacity_dag_source_group_counts'])
                and document['capacity_dag_source_group_counts'] == [18, 31, 140]
                and document['capacity_dag_source_selectors'] == [
                    'tests.test_hia_build_profiles',
                    'tests.test_hia_selfhost_contract.SelfhostContractTests',
                    'tests.test_hia_lean_module_replay'],
                'outer capacity and DAG completion or qualification boundary differs')
    require(final['capacity_dag_source_natural_ids'] == maintained['capacity_dag_source_natural_ids'],
            'outer capacity and DAG complete natural discovery binding differs')


def validate_migration_controls(inputs, retained, maintained):
    selectors = inputs['migration_source_selectors']
    expected = inputs['migration_expected_source_ids']
    classes = [
        ('MigrationBehaviorEntryTests', 4),
        ('MigrationBehaviorRelationTests', 18),
        ('ModernMigrationBehaviorTests', 20),
        ('ModernMigrationEntryTests', 3),
        ('UpgradeTests', 6)]
    require(selectors == ['tests.test_hia_core_upgrade']
            and type(inputs['migration_controls_seconds']) is int
            and inputs['migration_controls_seconds'] == 180
            and type(inputs['migration_expected_source_count']) is int
            and inputs['migration_expected_source_count'] == 51
            and inputs['migration_native_execution_qualified'] is False
            and type(expected) is list and len(expected) == len(set(expected)) == 51
            and all(type(name) is str and '_FailedTest' not in name
                    and name.startswith('tests.test_hia_core_upgrade.') for name in expected)
            and expected == sorted(expected)
            and [sum(name.startswith('tests.test_hia_core_upgrade.' + cls + '.')
                     for name in expected) for cls, _ in classes]
                == [count for _, count in classes],
            'complete migration source selector or natural domain differs')
    discovery = json.loads(retained['maintenance/migration-source-discovery.stdout'][0])
    require(discovery == {'selectors': selectors, 'count': 51, 'ids': expected}
            and type(discovery['count']) is int
            and maintained['migration_source_controls_passed'] is True
            and maintained['migration_native_execution_qualified'] is False
            and type(maintained['migration_source_natural_count']) is int
            and maintained['migration_source_natural_count'] == 51
            and maintained['migration_source_natural_ids']
                == retained['maintenance/migration-source-discovery.stdout'][1],
            'migration report and full natural discovery binding differ')
    stderr = retained['maintenance/migration-source-full.stderr'][0].decode('utf-8')
    started = re.findall(r'(?m)^[^\r\n()]+ \(([^()\r\n]+)\)(?: \.\.\.|[ \t]*\r?$)', stderr)
    summaries = re.findall(r'(?m)^Ran (\d+) tests? in [0-9.]+s\r?$', stderr)
    require(started == expected and summaries == ['51']
            and re.search(r'\nOK\s*\Z', stderr) is not None,
            'complete migration source natural order or original strict-gate result differs')
    return {'selectors': selectors, 'count': 51, 'ids': expected,
            'native_execution_qualified': False, 'formal_qualified': False}


def validate_migration_outer(final, maintained):
    require(final['migration_source_controls_passed'] is True
            and final['migration_native_execution_qualified'] is False
            and maintained['migration_source_controls_passed'] is True
            and maintained['migration_native_execution_qualified'] is False,
            'outer migration completion or qualification boundary differs')
    require(type(final['migration_source_natural_count']) is int
            and type(maintained['migration_source_natural_count']) is int
            and final['migration_source_natural_count']
                == maintained['migration_source_natural_count'] == 51
            and final['migration_source_natural_ids']
                == maintained['migration_source_natural_ids'],
            'outer migration complete natural discovery binding differs')



def validate_program_native_discovery(inputs, retained, maintained):
    selectors = inputs['program_native_module_selectors']
    expected = inputs['program_native_expected_module_ids']
    expected_new = inputs['program_native_new_regression_ids']
    classes = [('DirectExecutionTests', 11), ('DirectObjectTests', 18), ('DirectSystemLinkerTests', 2)]
    require(selectors == ['tests.test_hia_program_native']
            and type(inputs['program_native_discovery_seconds']) is int
            and inputs['program_native_discovery_seconds'] == 180
            and inputs['program_native_module_tests_executed'] is False
            and inputs['program_native_execution_qualified'] is False
            and type(expected) is list and all(type(name) is str and '_FailedTest' not in name
                and name.startswith('tests.test_hia_program_native.') for name in expected)
            and len(expected) == len(set(expected)) == 31 and expected == sorted(expected)
            and [sum(name.startswith('tests.test_hia_program_native.' + cls + '.')
                     for name in expected) for cls, _ in classes] == [count for _, count in classes]
            and expected_new == [
        'tests.test_hia_program_native.DirectObjectTests.test_actual_cleanup_error_preserves_failure_and_closes_publication_fd',
        'tests.test_hia_program_native.DirectObjectTests.test_actual_post_close_changes_are_not_withdrawn_as_our_output',
        'tests.test_hia_program_native.DirectObjectTests.test_actual_receipt_and_cleanup_deadlines_cover_v8_v9_outputs',
        'tests.test_hia_program_native.DirectObjectTests.test_actual_selected_native_tail_has_no_hosted_withdrawal_fallback',
        'tests.test_hia_program_native.DirectObjectTests.test_actual_staged_withdrawal_refusal_is_not_retried_after_cleanup']
            and all(name in expected for name in expected_new),
            'complete low-level native module selector or regression domain differs')
    discovery = json.loads(retained['maintenance/program-native-module-discovery.stdout'][0])
    require(discovery == {'selectors': selectors, 'count': 31, 'ids': expected}
            and type(discovery['count']) is int
            and maintained['program_native_module_discovery_complete'] is True
            and maintained['program_native_module_tests_executed'] is False
            and maintained['program_native_execution_qualified'] is False
            and type(maintained['program_native_module_natural_count']) is int
            and maintained['program_native_module_natural_count'] == 31
            and maintained['program_native_module_natural_ids']
                == retained['maintenance/program-native-module-discovery.stdout'][1],
            'low-level native complete discovery or execution boundary differs')
    return {'module_selectors': selectors, 'module_discovered_count': 31,
            'module_discovered_ids': expected, 'new_regression_ids': expected_new,
            'module_tests_executed': False, 'native_execution_qualified': False}


def validate_program_native_outer(final, maintained):
    require(final['program_native_module_discovery_complete'] is True
            and final['program_native_module_tests_executed'] is False
            and final['program_native_execution_qualified'] is False
            and maintained['program_native_module_discovery_complete'] is True
            and maintained['program_native_module_tests_executed'] is False
            and maintained['program_native_execution_qualified'] is False,
            'outer low-level native discovery or execution boundary differs')
    require(type(final['program_native_module_natural_count']) is int
            and type(maintained['program_native_module_natural_count']) is int
            and final['program_native_module_natural_count']
                == maintained['program_native_module_natural_count'] == 31
            and final['program_native_module_natural_ids']
                == maintained['program_native_module_natural_ids'],
            'outer low-level native complete discovery binding differs')


def validate_optimized_direct_discovery(inputs, retained, maintained):
    optimized_module = inputs['optimized_direct_module_selectors']
    optimized_source = inputs['optimized_direct_source_selectors']
    optimized_native = inputs['optimized_direct_native_selectors']
    expected_optimized_module = inputs['optimized_direct_expected_module_ids']
    expected_optimized_source = inputs['optimized_direct_expected_source_ids']
    expected_optimized_native = inputs['optimized_direct_expected_native_ids']
    require(optimized_module == ['tests.test_hia_optimization_scalar_cfg']
            and optimized_source == ['tests.test_hia_optimization_scalar_cfg.ModernScalarOptimizationTests']
            and optimized_native == [
                'tests.test_hia_optimization_scalar_cfg.OptimizedDirectBuildTests',
                'tests.test_hia_optimization_scalar_cfg.OptimizedDirectScalarCallBuildTests',
                'tests.test_hia_optimization_scalar_cfg.OptimizedDirectWord64CallBuildTests']
            and type(inputs['optimized_direct_discovery_seconds']) is int
            and inputs['optimized_direct_discovery_seconds'] == 180
            and inputs['optimized_direct_module_tests_executed'] is False
            and inputs['optimized_direct_native_execution_qualified'] is False,
            'optimized-direct complete module discovery scope differs')
    for names, count, selectors in (
            (expected_optimized_source, 13, optimized_source),
            (expected_optimized_native, 31, optimized_native),
            (expected_optimized_module, 44, optimized_module)):
        require(type(names) is list and all(type(name) is str for name in names)
                and len(names) == len(set(names)) == count
                and all('_FailedTest' not in name
                        and any(name.startswith(selector + '.') for selector in selectors)
                        for name in names)
                and all(any(name.startswith(selector + '.') for name in names)
                        for selector in selectors),
                'optimized-direct complete expected natural domain differs')
    require(set(expected_optimized_source).isdisjoint(expected_optimized_native)
            and set(expected_optimized_module) == set(expected_optimized_source) | set(expected_optimized_native)
            and expected_optimized_module == sorted(expected_optimized_module)
            and [name for name in expected_optimized_module if name in set(expected_optimized_source)]
                == expected_optimized_source
            and [name for name in expected_optimized_module if name in set(expected_optimized_native)]
                == expected_optimized_native
            and [sum(name.startswith(selector + '.') for name in expected_optimized_native)
                 for selector in optimized_native] == [14, 8, 9]
            and inputs['optimized_direct_new_regression_id']
                == 'tests.test_hia_optimization_scalar_cfg.OptimizedDirectBuildTests.'
                   'test_actual_post_close_publication_changes_keep_their_full_identity'
            and inputs['optimized_direct_new_regression_id'] in expected_optimized_native,
            'optimized-direct expected partition, order, or new native regression differs')
    discovery = json.loads(retained['maintenance/optimized-direct-module-discovery.stdout'][0])
    require(discovery == {'selectors': optimized_module, 'count': 44, 'ids': expected_optimized_module}
            and type(discovery['count']) is int
            and maintained['optimized_direct_module_discovery_complete'] is True
            and maintained['optimized_direct_module_tests_executed'] is False
            and maintained['optimized_direct_native_execution_qualified'] is False
            and type(maintained['optimized_direct_module_natural_count']) is int
            and maintained['optimized_direct_module_natural_count'] == 44
            and type(maintained['optimized_direct_source_discovered_count']) is int
            and maintained['optimized_direct_source_discovered_count'] == 13
            and type(maintained['optimized_direct_native_discovered_count']) is int
            and maintained['optimized_direct_native_discovered_count'] == 31
            and maintained['optimized_direct_module_natural_ids']
                == retained['maintenance/optimized-direct-module-discovery.stdout'][1],
            'optimized-direct complete discovery or execution boundary differs')
    return {'module_selectors': optimized_module, 'module_discovered_count': 44,
            'module_discovered_ids': expected_optimized_module,
            'source_selectors': optimized_source, 'source_discovered_count': 13,
            'source_discovered_ids': expected_optimized_source,
            'native_selectors': optimized_native, 'native_discovered_count': 31,
            'native_discovered_ids': expected_optimized_native,
            'new_native_regression_id': inputs['optimized_direct_new_regression_id'],
            'module_tests_executed': False, 'native_execution_qualified': False}


def validate_optimized_direct_outer(final, maintained):
    require(final['optimized_direct_module_discovery_complete'] is True
            and final['optimized_direct_module_tests_executed'] is False
            and final['optimized_direct_native_execution_qualified'] is False
            and maintained['optimized_direct_module_discovery_complete'] is True
            and maintained['optimized_direct_module_tests_executed'] is False
            and maintained['optimized_direct_native_execution_qualified'] is False,
            'outer optimized-direct execution boundary differs')
    for key, expected in (('optimized_direct_module_natural_count', 44),
                          ('optimized_direct_source_discovered_count', 13),
                          ('optimized_direct_native_discovered_count', 31)):
        require(type(final[key]) is type(maintained[key]) is int
                and final[key] == maintained[key] == expected,
                'outer optimized-direct discovery count differs: ' + key)
    require(final['optimized_direct_module_natural_ids']
                == maintained['optimized_direct_module_natural_ids'],
            'outer optimized-direct complete discovery binding differs')


def main(argv=None):
    global TOKEN, OUTPUT
    parser = argparse.ArgumentParser()
    parser.add_argument('--ready', choices=('false', 'true'), default='false')
    parser.add_argument('--evidence', required=True)
    args = parser.parse_args(argv)
    if args.ready != 'true':
        print(json.dumps({'status': 'INACTIVE', 'ready': False, 'git_objects_created': 0}), flush=True)
        return 2
    result = {'schema': 'hepta.audit.cloud143-git-object-publication.v1',
              'status': 'FAIL', 'metadata_budget_seconds': 600,
              'refs_updated': False, 'source_qualification_inherited': False,
              'historical_h4021_status': 'UNKNOWN', 'objects_created': [],
              'closure_failures': []}
    retained = {}
    common = None
    before_domains = None
    try:
        tick()
        require(os.environ.get('GITHUB_ACTIONS') == 'true', 'actual GitHub runner required')
        root = Path(args.evidence).resolve(strict=True)
        require(root.parent == Path(os.environ['RUNNER_TEMP']).resolve(strict=True),
                'original evidence root differs')
        source = Path(os.environ['GITHUB_WORKSPACE']).resolve(strict=True)
        require(Path(__file__).resolve().parent == source / '.github/hia-cloud143',
                'actual normal publication source differs')
        config_raw = (root / 'CONFIG.json').read_bytes()
        config = json.loads(config_raw)
        require(config['source'] == str(source) and config['evidence_root'] == str(root)
                and config['github']['sha'] == os.environ['GITHUB_SHA']
                and config['github']['repository'] == 'TrillionniumFoundation/Hepta',
                'actual generation environment differs')
        require(not (root / 'LATE_DELIVERY.json').exists(), 'late original source generation')
        os.environ['HIA_CLOUD143_CONFIG'] = str(root / 'CONFIG.json')
        sys.path.insert(0, str(source / '.github/hia-cloud143'))
        import COMMON as common
        require(common.INPUT['git_object_publication_seconds'] == 600,
                'new metadata publication budget differs')
        final_raw, final_pin = read_exact(common, root, 'FINAL.json')
        final = json.loads(final_raw)
        require(final['status'] == 'PASS' and final['closure_failures'] == []
                and final['whole_budget_seconds'] == 2040 and final['elapsed_seconds'] < 2040,
                'original source gate did not finish within its unchanged budget')
        index_raw, index_pin = read_exact(common, root, 'ARTIFACT_INDEX.json')
        index = json.loads(index_raw)
        require(index['excluded_self_and_final'] == ['ARTIFACT_INDEX.json', 'FINAL.json', 'LATE_DELIVERY.json'],
                'original artifact index scope differs')
        originals = index['files']
        names = [safe_name(row['path']) for row in originals]
        require(len(names) == len(set(names)) and not set(names).intersection(
                ('ARTIFACT_INDEX.json', 'FINAL.json', 'LATE_DELIVERY.json')),
                'duplicate or self-referential original index')
        actual = set()
        for path in root.rglob('*'):
            mode = path.lstat().st_mode
            require(stat.S_ISREG(mode) or stat.S_ISDIR(mode),
                    'execution evidence contains a symbolic link or special file')
            if stat.S_ISREG(mode):
                actual.add(path.relative_to(root).as_posix())
        require(actual == set(names) | {'ARTIFACT_INDEX.json', 'FINAL.json'},
                'execution originals were added or omitted')
        require(final['artifact_index'] == index_pin, 'final artifact index binding differs')
        originals += [{'path': 'FINAL.json', **final_pin},
                      {'path': 'ARTIFACT_INDEX.json', **index_pin}]
        originals.sort(key=lambda r: r['path'])
        for row in originals:
            raw, observed = read_exact(common, root, row['path'], row)
            retained[row['path']] = (raw, observed)
        prep = json.loads(retained['prepare/REPORT.json'][0])
        maintained = json.loads(retained['maintenance/REPORT.json'][0])
        require(final['prepare'] == retained['prepare/REPORT.json'][1]
                and final['maintenance'] == retained['maintenance/REPORT.json'][1],
                'final original phase report bindings differ')
        for phase, seconds in (('prepare', 180), ('maintenance', 1800)):
            owner = json.loads(retained[phase + '/RETURNED.json'][0])
            require(complete_owner(owner, seconds), 'original process owner incomplete: ' + phase)
            receipt = retained[phase + '/owner.json'][0]
            require(hashlib.sha256(receipt).hexdigest() == owner['receipt_sha256'],
                    'actual owner receipt differs: ' + phase)
        require(prep['status'] == maintained['status'] == 'PASS'
                and prep['closure_failures'] == maintained['closure_failures'] == []
                and prep['head'] == config['github']['sha']
                and maintained['full_refresh_passed'] and maintained['related_controls_passed']
                and maintained['completed_stages'] == 143, 'complete source-only gate relation differs')
        commands = json.loads(retained['maintenance/ORIGINAL_COMMANDS.json'][0])
        common.ensure_original_sequence(commands)
        refresh = json.loads(retained['maintenance/REFRESH_REPORT.json'][0])
        require(refresh['status'] == 'CURRENT' and len(refresh['author_records']) == 143,
                'actual original author records incomplete')
        for (label, arguments), record in zip(commands, refresh['author_records']):
            require(record['stage'] == label and record['arguments'] == arguments
                    and record['returncode'] == 0, 'original author record differs')
        related = validate_related_controls(common, config, root, retained, maintained)
        require(type(final['proof_source_natural_count']) is int
                and final['proof_source_natural_count'] == maintained['proof_source_natural_count']
                and final['proof_source_natural_ids'] == maintained['proof_source_natural_ids'],
                'outer final proof discovery binding differs')
        require(type(final['source_map_source_natural_count']) is int
                and final['source_map_source_natural_count'] == maintained['source_map_source_natural_count']
                and type(final['source_map_module_natural_count']) is int
                and final['source_map_module_natural_count'] == maintained['source_map_module_natural_count']
                and type(final['source_map_native_discovered_count']) is int
                and final['source_map_native_discovered_count'] == maintained['source_map_native_discovered_count']
                and final['source_map_source_natural_ids'] == maintained['source_map_source_natural_ids']
                and final['source_map_module_natural_ids'] == maintained['source_map_module_natural_ids']
                and final['source_map_native_execution_qualified'] is False,
                'outer final source-map discovery binding differs')
        require(type(final['json_spans_source_natural_count']) is int
                and final['json_spans_source_natural_count'] == maintained['json_spans_source_natural_count']
                and type(final['json_spans_module_natural_count']) is int
                and final['json_spans_module_natural_count'] == maintained['json_spans_module_natural_count']
                and type(final['json_spans_native_discovered_count']) is int
                and final['json_spans_native_discovered_count'] == maintained['json_spans_native_discovered_count']
                and final['json_spans_source_natural_ids'] == maintained['json_spans_source_natural_ids']
                and final['json_spans_module_natural_ids'] == maintained['json_spans_module_natural_ids']
                and final['json_spans_native_execution_qualified'] is False,
                'outer final JSON spans discovery binding differs')
        validate_optimized_direct_outer(final, maintained)
        validate_migration_outer(final, maintained)
        validate_program_native_outer(final, maintained)
        validate_capacity_dag_outer(final, maintained)
        before_domains = common.capture_domains()
        for name, value in before_domains.items():
            require(value == json.loads(retained['maintenance/' + name + '_AFTER.json'][0]),
                    'source/tool state changed after original gate: ' + name)
        output = root / 'git-object-publication'
        output.mkdir(mode=0o700)
        OUTPUT = output
        publication_before = save('SOURCE_TOOLS_BEFORE.json', before_domains)
        TOKEN = os.environ.pop('GH_TOKEN')
        require(bool(TOKEN), 'job-scoped contents-write token absent')
        tick()
        payload = json.loads(retained['maintenance/GENERATED_FILES.json'][0])
        before_rows = json.loads(retained['prepare/NORMAL_SOURCE_ROWS.json'][0])
        after_rows = json.loads(retained['maintenance/GENERATED_SOURCE_ROWS.json'][0])
        before_by = {row['path']: row for row in before_rows}
        after_by = {row['path']: row for row in after_rows}
        require(len(before_by) == len(after_by) == common.INPUT['expected_full_source_files']
                and set(before_by) == set(after_by), 'full source row domain differs')
        changed = [safe_name(row['path']) for row in payload]
        require(len(changed) == len(set(changed)) and changed == maintained['changed_outputs']
                and changed == final['changed_outputs'], 'declared generated output set differs')
        require(common.tree_for(before_rows)[0] == prep['tree']
                and common.tree_for(after_rows)[0] == maintained['candidate_tree'] == final['candidate_tree'],
                'complete source tree relation differs')
        declared = set(changed)
        for name in set(before_by) - declared:
            require(before_by[name] == after_by[name], 'non-generated source change: ' + name)
        edits = []
        for row in payload:
            name = row['path']
            require(name != common.INPUT['retirement_reference']['path']
                    and name not in common.INPUT['automation_paths'], 'immutable source cannot be published')
            old = row['before_utf8'].encode('utf-8')
            new = row['after_utf8'].encode('utf-8')
            require(digest(old) == row['before']
                    == {k: before_by[name][k] for k in ('bytes', 'sha256', 'git_blob')},
                    'actual generated before bytes differ: ' + name)
            require(digest(new) == row['after']
                    == {k: after_by[name][k] for k in ('bytes', 'sha256', 'git_blob')}
                    and row['mode'] == before_by[name]['mode'] == after_by[name]['mode'],
                    'actual generated after bytes or mode differ: ' + name)
            sha = blob(new)
            edits.append({'path': name, 'mode': row['mode'], 'type': 'blob', 'sha': sha})
        source_tree = request('POST', 'git/trees', {'base_tree': prep['tree'], 'tree': edits})['sha']
        require(source_tree == maintained['candidate_tree'], 'created generated tree differs')
        tree_readback = validate_tree(source_tree, after_rows)
        save('FULL_GENERATED_GIT_TREE_READBACK.json', tree_readback)
        entries = []
        files = []
        for number, row in enumerate(originals):
            tick()
            raw, physical = read_exact(common, root, row['path'], row)
            require(raw == retained[row['path']][0], 'retained original bytes differ')
            record = file_parts(row['path'], raw, number, entries)
            record['native9'] = physical['native9']
            files.append(record)
        after_domains = common.capture_domains()
        require(after_domains == before_domains, 'source/Python changed during immutable object copies')
        publication_after = save('SOURCE_TOOLS_AFTER.json', after_domains)
        for name, (raw, expected) in retained.items():
            current, _ = read_exact(common, root, name, expected)
            require(current == raw, 'execution original changed during immutable object copies')
        manifest = {'schema': 'hepta.audit.cloud143-complete-git-originals.v1',
                    'source_seed': prep['head'], 'source_seed_tree': prep['tree'],
                    'generated_source_tree': source_tree,
                    'related_controls': related,
                    'files': files, 'original_file_count': len(files),
                    'original_bytes': sum(row['bytes'] for row in files),
                    'publication_bookends': {
                        'before': publication_before, 'after': publication_after,
                        'equal': publication_before == publication_after,
                        'complete_payload_reconstruction': {
                            name: 'maintenance/' + name + '_AFTER.json'
                            for name in ('source', 'python_prefix', 'python_base')},
                        'serialization': 'canonical publisher wire of the three complete original JSON values'},
                    'part_encoding': 'base64 ASCII plus final LF, each decoded part at most 262144 bytes',
                    'qualification': 'original source maintenance only; no native/formal/release qualification',
                    'historical_h4021_status': 'UNKNOWN', 'refs_updated': False,
                    'original_budgets': {'prepare': 180, 'maintenance': 1800,
                                         'related': 180, 'cleanup': 3, 'whole': 2040}}
        manifest_raw = wire(manifest)
        manifest_sha = blob(manifest_raw)
        entries.append({'path': 'MANIFEST.json', 'mode': '100644', 'type': 'blob', 'sha': manifest_sha})
        evidence_tree = request('POST', 'git/trees', {'tree': entries})['sha']
        evidence_readback = request('GET', 'git/trees/' + evidence_tree + '?recursive=1')
        require(evidence_readback.get('truncated') is False,
                'full originals tree readback is truncated')
        observed = sorted((e['path'], e['mode'], e['type'], e['sha'])
                          for e in evidence_readback['tree'] if e['type'] != 'tree')
        require(observed == sorted((e['path'], e['mode'], e['type'], e['sha']) for e in entries),
                'complete originals tree differs')
        evidence_commit = request('POST', 'git/commits', {
            'message': 'Cloud143 original source-generation evidence; no product ref publication',
            'tree': evidence_tree, 'parents': []})['sha']
        source_commit = request('POST', 'git/commits', {
            'message': 'Cloud143 actual generated source candidate; root review required\n\n'
                       'Seed: ' + prep['head'] + '\nEvidence: ' + evidence_commit + '\n',
            'tree': source_tree, 'parents': [prep['head']]})['sha']
        for commit, tree, parents in ((evidence_commit, evidence_tree, []),
                                      (source_commit, source_tree, [prep['head']])):
            got = request('GET', 'git/commits/' + commit)
            require(got['sha'] == commit and got['tree']['sha'] == tree
                    and [p['sha'] for p in got['parents']] == parents,
                    'immutable commit readback differs')
        tick()
        result.update(status='PASS', seed=prep['head'], source_tree=source_tree,
                      source_commit=source_commit, evidence_tree=evidence_tree,
                      evidence_commit=evidence_commit, manifest_blob=manifest_sha,
                      manifest=digest(manifest_raw), original_file_count=len(files),
                      source_files=len(after_rows), source_bytes=sum(r['bytes'] for r in after_rows),
                      generated_paths=changed)
    except BaseException as error:
        result.update(error=repr(error), traceback=traceback.format_exc())
        traceback.print_exc()
    finally:
        TOKEN = None
        result['objects_created'] = sorted(CREATED)
        result['calls'] = CALLS
        result['elapsed_seconds'] = time.monotonic() - STARTED
        if result['elapsed_seconds'] >= 600:
            result['status'] = 'FAIL'
            result['closure_failures'].append('object publication metadata deadline')
        if OUTPUT is not None:
            save('RESULT.json', result)
        print(json.dumps(result, sort_keys=True), flush=True)
    if time.monotonic() >= DEADLINE:
        if OUTPUT is not None:
            save('LATE_DELIVERY.json', {'status': 'FAIL', 'budget_seconds': 600,
                                      'elapsed_seconds': time.monotonic() - STARTED})
        return 1
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
