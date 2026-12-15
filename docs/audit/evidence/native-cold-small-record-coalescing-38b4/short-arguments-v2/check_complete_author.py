"""Run the original complete policy author and normal HIA document renderer.

No emitted native program is executed. The entire tracked source tree is read
and checked before/after. Both original and candidate use the actual original
author/helper modules from the fixed aa912 checkout.
"""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
import traceback

BASE = Path(__file__).resolve().parent
SOURCE = Path('/tmp/runtime-aa912-journal-component-38b4-v2/source')
HEAD = 'aa91273099b1b7e4b358d7e4e19bb2b3263753d3'
TREE = '4631ffb3b1c0f1459361e0c22c1bf33d5c4dc94b'

def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()}

def git(*args):
    return subprocess.check_output(['git', '-C', str(SOURCE), *args])

def snapshot():
    assert git('rev-parse', 'HEAD').decode().strip() == HEAD
    assert git('rev-parse', 'HEAD^{tree}').decode().strip() == TREE
    assert git('status', '--porcelain=v1', '--untracked-files=all') == b''
    entries = git('ls-tree', '-r', '-z', 'HEAD').split(b'\0')
    rows = {}
    total = 0
    for record in filter(None, entries):
        header, raw_path = record.split(b'\t', 1)
        mode, kind, digest = header.decode().split()
        name = raw_path.decode()
        assert kind == 'blob' and mode in ('100644', '100755')
        path = SOURCE / name
        info = path.lstat()
        assert path.is_file() and not path.is_symlink() and info.st_nlink == 1
        data = path.read_bytes()
        actual = pin(data)
        assert actual['git_blob'] == digest
        assert bool(info.st_mode & 0o111) == (mode == '100755')
        rows[name] = {**actual, 'mode': mode,
                      'physical': [str(v) for v in (info.st_dev, info.st_ino, info.st_size,
                                                   info.st_mtime_ns, info.st_ctime_ns, info.st_mode)]}
        total += len(data)
    assert len(rows) == 11239 and total == 704286500
    encoded = (json.dumps(rows, sort_keys=True, separators=(',', ':')) + '\n').encode()
    return rows, {'files': len(rows), 'bytes': total, 'map': pin(encoded)}

result = {'schema': 'hepta.audit.small-record-complete-normal-author.v1',
          'source_head': HEAD, 'source_tree': TREE,
          'native_product_executed': False, 'normal_full_build_qualified': False,
          'native_performance_gain_proved': False}
started = time.monotonic_ns()
before = None
try:
    before, result['before'] = snapshot()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(SOURCE))
    from tools import generate_hia_cold_qualification_driver as driver
    spec = importlib.util.spec_from_file_location('small_record_candidate_38b4', BASE / 'hia_cold_small_record_coalescing.py')
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    assert Path(driver.__file__).resolve() == SOURCE / 'tools/generate_hia_cold_qualification_driver.py'
    original = driver.policy_source()
    changed = candidate.coalesce_small_records(original)
    assert candidate.original_source(changed) == original
    old_functions = {n.name: ast.get_source_segment(original, n) for n in ast.parse(original).body}
    new_functions = {n.name: ast.get_source_segment(changed, n) for n in ast.parse(changed).body}
    assert set(old_functions) == set(new_functions)
    assert [name for name in old_functions if old_functions[name] != new_functions[name]] == ['journal']
    original_document = driver.document(original, 'cold_qualification_driver')
    changed_document = driver.document(changed, 'cold_qualification_driver')
    original_hia = driver.render_assembly(original_document).encode()
    changed_hia = driver.render_assembly(changed_document).encode()
    checked_in = (SOURCE / 'examples/hia_bootstrap/cold_qualification_driver.hepta').read_bytes()
    result['original_render'] = pin(original_hia)
    result['checked_in_original'] = pin(checked_in)
    assert original_hia == checked_in
    for name, data in (('ORIGINAL_POLICY.py', original.encode()), ('CANDIDATE_POLICY.py', changed.encode()),
                       ('ORIGINAL_DRIVER.hepta', original_hia), ('CANDIDATE_DRIVER.hepta', changed_hia)):
        (BASE / name).write_bytes(data)
    modules = {}
    for name, module in sorted(sys.modules.items()):
        file = getattr(module, '__file__', None)
        if file:
            path = Path(file).resolve()
            if path.is_relative_to(SOURCE) and path.is_file():
                modules[name] = {'path': str(path.relative_to(SOURCE)), **pin(path.read_bytes())}
    result.update(status='COMPLETE_AUTHOR_AND_NORMAL_RENDER_PASS_NATIVE_PENDING',
                  original_policy=pin(original.encode()), candidate_policy=pin(changed.encode()),
                  candidate_hia=pin(changed_hia), original_hia=pin(original_hia),
                  candidate_transform=pin((BASE / 'hia_cold_small_record_coalescing.py').read_bytes()),
                  complete_inverse_equal=True, functions=len(old_functions),
                  changed_functions=['journal'], loaded_source_modules=modules)
except BaseException as error:
    result.update(status='AUTHOR_CHECK_FAILED', error_type=type(error).__name__, error=str(error),
                  traceback=traceback.format_exc())
finally:
    try:
        after, result['after'] = snapshot()
        result['all_source_bytes_and_physical_unchanged'] = before == after
        assert before == after
    except BaseException as error:
        result.update(status='AUTHOR_CHECK_FAILED', after_error=traceback.format_exc())
    result['elapsed_ns'] = time.monotonic_ns() - started
    (BASE / 'COMPLETE_AUTHOR_RESULT.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'loaded_source_modules'}, sort_keys=True))
if result['status'] != 'COMPLETE_AUTHOR_AND_NORMAL_RENDER_PASS_NATIVE_PENDING':
    raise SystemExit(1)
