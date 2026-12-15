"""Run source controls with only extracted source() and stdlib AST helpers.

The normal author, renderer, compiler, carrier and packer are never imported.
The selected source function is extracted as syntax and evaluated against the
pinned string inputs and retained pure source transformations.
"""
from pathlib import Path
from hashlib import sha1, sha256
import ast, contextlib, copy, io, json, runpy, time, types, unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
started = time.monotonic_ns()
captured = io.StringIO()
with contextlib.redirect_stdout(captured):
    base = runpy.run_path(str(ROOT / 'prepare_source.py'))
inline = runpy.run_path(str(ROOT / 'hia_cold_archive_get.py'))
archive = types.ModuleType('candidate_archive_source_only')
archive.__dict__.update({name: base[name] for name in (
    'accelerate', 'specialize', 'specialize_archive_payload',
    'specialize_archive_lz_word', 'specialize_archive_lz_branches')})
literal = base['literal']
archive.SOURCE = literal('tools/generate_hia_cold_master_archive.py', 'SOURCE')
archive.DECODER = literal('tools/generate_hia_cold_master_common.py', 'DECODER')
archive.BACKREF_HELPERS = literal('tools/hia_cold_journal_backrefs.py', 'HELPERS')
archive.helpers = lambda: base['helpers']
archive.inline_archive_get = inline['inline_archive_get']
author_path = ROOT / 'integration/tools/generate_hia_cold_master_archive.py'
author_tree = ast.parse(author_path.read_bytes())
source = next(n for n in author_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'source')
exec(compile(ast.Module(body=[source], type_ignores=[]), str(author_path), 'exec'), archive.__dict__)

namespace = {'ast': ast, 'copy': copy, 'sha256': sha256, 'unittest': unittest,
             'patch': patch, 'archive': archive,
             'SOURCE_BYTES': inline['SOURCE_BYTES'],
             'SOURCE_SHA256': inline['SOURCE_SHA256'],
             'CALL_SITES': inline['CALL_SITES']}
new_path = ROOT / 'integration/tests/test_hia_cold_archive_get.py'
new_tree = ast.parse(new_path.read_bytes())
new_class = next(n for n in new_tree.body if isinstance(n, ast.ClassDef))
exec(compile(ast.Module(body=[new_class], type_ignores=[]), str(new_path), 'exec'), namespace)

# Preserve the existing successful codec stage-boundary control. Its other
# three methods require normal HIA generation and are not executed here.
codec_path = ROOT / 'integration/tests/test_hia_cold_codec_loops.py'
codec_tree = ast.parse(codec_path.read_bytes())
selected = [n for n in codec_tree.body if isinstance(n, ast.FunctionDef)
            and n.name in ('original', 'codec_stage', 'functions')]
selected += [n for n in codec_tree.body if isinstance(n, ast.ClassDef)
             and n.name == 'ColdCodecStageBoundaryTests']
exec(compile(ast.Module(body=selected, type_ignores=[]), str(codec_path), 'exec'), namespace)
suite = unittest.TestSuite()
for name in ('ArchiveGetSourceTests', 'ColdCodecStageBoundaryTests'):
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(namespace[name]))
ids = [test.id() for group in suite for test in (group if isinstance(group, unittest.TestSuite) else [group])]
stream = io.StringIO()
result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
stderr = stream.getvalue().encode()
(ROOT / 'SOURCE_INTEGRATION_STDERR.txt').write_bytes(stderr)
inputs = {}
for p in (author_path, new_path, codec_path, ROOT / 'hia_cold_archive_get.py',
          ROOT / 'prepare_integration.py', ROOT / 'prepare_source.py', Path(__file__)):
    raw = p.read_bytes()
    inputs[str(p.relative_to(ROOT))] = {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
        'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
report = {'schema': 'hepta.archive-get-extracted-source-controls.v1',
          'source': '1c4823c96d1223ced35020124fc4467e92bdf9c5',
          'passed': result.wasSuccessful(), 'tests': result.testsRun,
          'failures': len(result.failures), 'errors': len(result.errors),
          'skipped': len(result.skipped), 'test_ids': ids, 'inputs': inputs,
          'wall_ns': time.monotonic_ns() - started,
          'source_function_extracted': True, 'normal_author_imported': False,
          'normal_author_executed': False, 'normal_HIA_generation_executed': False,
          'compiler_renderer_carrier_packer_imported': False,
          'native_VM_assembler_executed': False, 'whole_cold_qualified': False}
(ROOT / 'SOURCE_INTEGRATION_RESULT.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({k: v for k, v in report.items() if k != 'inputs'}, sort_keys=True))
if result.testsRun != 6 or not result.wasSuccessful() or result.skipped:
    print(stream.getvalue())
    raise SystemExit(1)
