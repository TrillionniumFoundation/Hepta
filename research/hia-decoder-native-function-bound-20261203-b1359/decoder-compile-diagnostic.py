import hashlib
import json
import pathlib
import subprocess
import sys
import time

root = pathlib.Path('/workspace/scratch/b1359c98bba6/hepta-decoder')
out = pathlib.Path('/workspace/scratch/b1359c98bba6/decoder-native-compile-v1')
out.mkdir(mode=0o700, exist_ok=False)
sys.path.insert(0, str(root))
from tools.qualify_hia_selfhost import compile_stage
from tools.generate_hia_safe_core_x64_decode import document
from hepta.hia_agent_assembly import render_assembly

source_name = 'examples/hia_bootstrap/safe_core_x64_decode.hepta'
author_name = 'tools/generate_hia_safe_core_x64_decode.py'
compiler = pathlib.Path('/workspace/scratch/b1359c98bba6/selfhost-d9-failure/cold-B3-original.flat')
compiler_before = compiler.read_bytes()
assert len(compiler_before) == 641344
assert hashlib.sha256(compiler_before).hexdigest() == 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip() == 'd9d8e465703fa1cbb866b1d05b98a4ee6b54184e'
names = subprocess.check_output(['git', 'diff', '--name-only'], cwd=root, text=True).splitlines()
assert names == [source_name, author_name], names
before = {name: (root / name).read_bytes() for name in names}
original = subprocess.check_output(['git', 'show', 'HEAD:' + source_name], cwd=root)
assert len(original) == 406221
assert hashlib.sha256(original).hexdigest() == 'b68b0cc57ac6a0e98f6645fd78bc0eead69257ff5bfb267aa766ab8ec4895809'
current = before[source_name]
generated = document()
assert len(generated['functions']) == 128
assert render_assembly(generated).encode() == current
rows = []
for label, source, must_pass in [('original', original, False), ('current', current, True)]:
    directory = out / label
    directory.mkdir(mode=0o700)
    started = time.monotonic_ns()
    try:
        image, receipt = compile_stage(directory, 'safe-core-x64-decode', compiler, source)
        passed = True
        image_bytes = image.read_bytes()
    except AssertionError as error:
        passed = False
        (directory / 'failure.txt').write_text(str(error) + '\n')
        receipt = json.loads((directory / 'safe-core-x64-decode.receipt.json').read_text())
        image_bytes = b''
    row = {'case': label, 'passed': passed, 'expected_pass': must_pass,
           'elapsed_ns': time.monotonic_ns() - started,
           'input_bytes': len(source), 'input_sha256': hashlib.sha256(source).hexdigest(),
           'function_count': source.count(b'\nfn '),
           'core_u32': receipt.get('core_u32'), 'workspace_header': receipt.get('workspace_header'),
           'native_limits': receipt.get('limits'), 'return_encoding': receipt.get('return_encoding'),
           'native_elapsed_ns': receipt.get('native_elapsed_ns'),
           'image_bytes': len(image_bytes), 'image_sha256': hashlib.sha256(image_bytes).hexdigest(),
           'source_unchanged': receipt.get('source_unchanged'),
           'forbidden_compiler_modules_loaded': receipt.get('forbidden_compiler_modules_loaded')}
    rows.append(row)
    (out / 'RESULT.json').write_text(json.dumps(rows, indent=2, sort_keys=True) + '\n')
    print(json.dumps(row), flush=True)
    assert passed == must_pass, row
assert compiler.read_bytes() == compiler_before
assert {name: (root / name).read_bytes() for name in names} == before
(out / 'SUMMARY.json').write_text(json.dumps({'diagnostic_passed': True,
    'base_head': 'd9d8e465703fa1cbb866b1d05b98a4ee6b54184e',
    'compiler_unchanged': True, 'changed_author_and_generated_source_unchanged_during_execution': True,
    'compiler_limits_changed': False, 'new_common_cold_qualified': False,
    'whole_release_qualified': False}, indent=2, sort_keys=True) + '\n')
