"""Compare exact snapshot functions on the official build_py output layout."""
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import statistics
import time
from unittest.mock import patch

WORK = Path(__file__).resolve().parent
SOURCE = Path('/tmp/hia-core-b931-root-r32')
PACKAGE = WORK / 'installed' / 'hepta'
BEFORE = (WORK / 'hia_arm64_scalar.before.py').read_bytes()
AFTER = (SOURCE / 'hepta' / 'hia_arm64_scalar.py').read_bytes()

def reject(message):
    raise ValueError(message)

def load(raw):
    tree = ast.parse(raw)
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef)
             and n.name == '_package_source_snapshot']
    assert len(nodes) == 1
    scope = {'Path': Path, 'os': os, 'json': json, 'sha256': sha256,
             '_reject': reject, '__file__': str(PACKAGE / 'hia_arm64_scalar.py')}
    exec(compile(ast.Module(body=nodes, type_ignores=[]),
                 '<actual-package-source-snapshot>', 'exec'), scope)
    return scope['_package_source_snapshot']

def other_statements(raw):
    return [ast.dump(n, include_attributes=False) for n in ast.parse(raw).body
            if not (isinstance(n, ast.FunctionDef) and n.name == '_package_source_snapshot')]

assert other_statements(BEFORE) == other_statements(AFTER)
assert (PACKAGE / 'hia_arm64_scalar.py').read_bytes() == AFTER
functions = {'before': load(BEFORE), 'after': load(AFTER)}
selected = [p for p in sorted(PACKAGE.rglob('*.py'))
            if p.relative_to(PACKAGE).parts[0] != '_data']
expected_rows = {p.relative_to(PACKAGE).as_posix(): sha256(p.read_bytes()).hexdigest()
                 for p in selected}
expected = sha256(json.dumps(expected_rows, sort_keys=True,
                            separators=(',', ':')).encode()).hexdigest()
instrumented = {}
for name, function in functions.items():
    scanned, read = [], []
    original_scan, original_read = os.scandir, Path.read_bytes
    def scan(path):
        scanned.append(Path(path).relative_to(PACKAGE).as_posix())
        return original_scan(path)
    def read_file(path):
        read.append(path.relative_to(PACKAGE).as_posix())
        return original_read(path)
    with patch.object(os, 'scandir', side_effect=scan), patch.object(Path, 'read_bytes', read_file):
        result = function()
    assert result == expected
    assert read == sorted(expected_rows)
    instrumented[name] = {'scandir_calls': len(scanned),
                          'resource_scandir_calls': sum(p == '_data' or p.startswith('_data/') for p in scanned),
                          'fresh_source_file_reads': len(read), 'directories': scanned,
                          'snapshot_sha256': result}

samples = []
for group in range(7):
    for label in ('before', 'after', 'after', 'before'):
        start = time.perf_counter_ns()
        result = functions[label]()
        elapsed = time.perf_counter_ns() - start
        assert result == expected
        samples.append({'group': group, 'label': label, 'elapsed_ns': elapsed,
                        'snapshot_sha256': result})
summary = {}
for label in functions:
    values = [v['elapsed_ns'] for v in samples if v['label'] == label]
    summary[label] = {'calls': len(values), 'median_ns': statistics.median(values),
                      'mean_ns': statistics.mean(values), 'min_ns': min(values), 'max_ns': max(values)}
files = {}
for p in sorted(PACKAGE.rglob('*')):
    if p.is_file():
        raw = p.read_bytes()
        files[p.relative_to(PACKAGE).as_posix()] = {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
report = {
    'schema': 'hepta.arm64.package-source-snapshot.component-comparison.v1',
    'source_parent': 'b9319740f37d115735655490a5f3a89a5132cd19',
    'before_source': {'bytes': len(BEFORE), 'sha256': sha256(BEFORE).hexdigest()},
    'after_source': {'bytes': len(AFTER), 'sha256': sha256(AFTER).hexdigest()},
    'only_package_snapshot_function_changed': True,
    'python': platform.python_version(), 'platform': platform.platform(),
    'layout': 'official setup.py build_py output; uninstalled local component comparison',
    'file_inventory': files, 'instrumented': instrumented,
    'samples': samples, 'summary': summary,
    'median_relative_reduction': 1 - summary['after']['median_ns'] / summary['before']['median_ns'],
    'all_snapshot_values_equal': True, 'fresh_file_reads_each_call': len(selected),
    'cache_flush_performed': False, 'full_worker_or_producer_qualified': False,
    'native_execution': False, 'service_installed': False,
}
(WORK / 'snapshot-comparison.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({k: report[k] for k in ('summary', 'median_relative_reduction',
                                      'all_snapshot_values_equal', 'fresh_file_reads_each_call')}))
print(json.dumps({label: {k: v for k, v in data.items() if k != 'directories'}
                  for label, data in instrumented.items()}))
