"""Execute only author text transforms for the actual before/after generators.

No generated HIA or native executable is run. The complete policy function is
selected from each pinned source file, with its real pinned text-transform
helpers and original constants. Historical flag combinations remain byte exact.
"""
import ast
import builtins
from hashlib import sha1, sha256
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
import types
import unittest

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
ORIGINAL_ROOT = WORK / 'f25-original-ci-root'
SOURCES = ORIGINAL_ROOT / 'official-source'
INVENTORY = {r['path']: r for r in json.loads((WORK / 'f25-cold-policy-history-v1/complete-artifact/files/source-after.json').read_bytes())}
ORIGINAL_POLICY_SHA = 'c6db79b56e2b7b391e0934bf4ab30daeb355ca9b1e72122277c6e83ff57d3ee5'
CANDIDATE_POLICY_SHA = '8c15c7099315806b9faf9b1c04078f5ffe24e9cd68a9f68785b173be56d8956f'
FIXED = HERE / 'candidate/tools/hia_cold_fixed_write_groups.py'
CAPTURED = {}
OBSERVED = []


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def captured(path, relative):
    raw = path.read_bytes()
    expected = INVENTORY[relative]
    assert pin(raw) == {k: expected[k] for k in ('bytes', 'sha256', 'git_blob')}
    CAPTURED[str(path)] = raw
    return raw.decode()


def literal(raw, name, constants=None):
    selected = [n.value for n in ast.parse(raw).body if isinstance(n, ast.Assign)
                and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name]
    assert len(selected) == 1
    def evaluate(node):
        if isinstance(node, ast.Name) and constants and node.id in constants:
            return constants[node.id]
        if isinstance(node, ast.Call) and not node.keywords:
            if isinstance(node.func, ast.Name) and node.func.id == 'str' and len(node.args) == 1:
                return str(evaluate(node.args[0]))
            if isinstance(node.func, ast.Attribute) and node.func.attr == 'replace' and len(node.args) == 2:
                value = evaluate(node.func.value)
                a, b = (evaluate(n) for n in node.args)
                assert type(value) is type(a) is type(b) is str
                return value.replace(a, b)
        return ast.literal_eval(node)
    return evaluate(selected[0])


def module(name, path, expected=None):
    if expected:
        captured(path, expected)
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def evaluate(generator, *, word=True, digest_memo=True, mutate_source=False):
    driver_raw = (HERE / generator / 'tools/generate_hia_cold_qualification_driver.py').read_bytes()
    assert sha256(driver_raw).hexdigest() == {'before': 'a0da5ff93b263e5d1de33954748aa621719f2a8df6b90e016bc177dbb0484c49',
                                             'candidate': 'aeb64b5bebc7537136c3a8282f98a6dcc84dd1372f3b24be2733b9bbeafc83d7'}[generator]
    CAPTURED[str(HERE / generator / 'tools/generate_hia_cold_qualification_driver.py')] = driver_raw
    old_magic, new_magic = (int.from_bytes(s, 'little') for s in (b'HIAQAZ01', b'HIAQAZ02'))
    codec_raw = captured(SOURCES / 'generate_hia_cold_qualification_codec.py', 'tools/generate_hia_cold_qualification_codec.py')
    legacy = literal(codec_raw, 'CODEC', {'MAGIC': old_magic})
    legacy = legacy.replace('def pack_chunk(', 'def pack_chunk_rle(').replace('def unpack_chunk(', 'def unpack_chunk_rle(')
    legacy = legacy.replace('get(w, 800000) != ' + str(old_magic),
                            '(get(w, 800000) != ' + str(old_magic) + ' and get(w, 800000) != ' + str(new_magic) + ')')
    lz_raw = captured(SOURCES / 'generate_hia_cold_qualification_codec_lz.py', 'tools/generate_hia_cold_qualification_codec_lz.py')
    codec = legacy + '\n' + literal(lz_raw, 'LZ', {'MAGIC': new_magic, 'LEGACY_MAGIC': old_magic})
    release_raw = captured(SOURCES / 'generate_hia_release_owner.py', 'tools/generate_hia_release_owner.py')
    backref_raw = captured(WORK / 'f24-root/original-failures/original-source/tools/hia_cold_journal_backrefs.py',
                           'tools/hia_cold_journal_backrefs.py')
    source = literal(driver_raw, 'SOURCE')
    release = literal(release_raw, 'POLICY')
    if mutate_source:
        # Alter a late, otherwise admitted helper after the existing complete
        # SOURCE digest-memo check. Do not weaken that earlier source guard.
        resume, = [n for n in ast.parse(release).body
                   if isinstance(n, ast.FunctionDef) and n.name == 'resume']
        previous = ast.get_source_segment(release, resume)
        assert previous.count('return 4') == 1 and release.count(previous) == 1
        release = release.replace(previous, previous.replace('return 4', 'return 5', 1), 1)
    namespace = {'ast': ast, 're': re, 'SOURCE': source,
                 'HELPERS': literal(driver_raw, 'HELPERS'), 'CODEC': codec,
                 'RELEASE_HELPERS': release,
                 'BACKREF_HELPERS': literal(backref_raw, 'HELPERS')}
    for filename, symbol in (('hia_cold_byte_loops.py', 'accelerate'),
                             ('hia_cold_codec_loops.py', 'specialize'),
                             ('hia_cold_driver_frame.py', 'guarded_driver_frame')):
        namespace[symbol] = getattr(module('source_only_' + symbol, SOURCES / filename, 'tools/' + filename), symbol)
    assert not any(k in sys.modules for k in ('tools', 'tools.hia_cold_chunk_digest_memo', 'tools.hia_cold_fixed_write_groups'))
    sys.modules['tools'] = types.ModuleType('tools')
    sys.modules['tools.hia_cold_chunk_digest_memo'] = module('tools.hia_cold_chunk_digest_memo',
                                                          SOURCES / 'hia_cold_chunk_digest_memo.py',
                                                          'tools/hia_cold_chunk_digest_memo.py')
    raw_helper = FIXED.read_bytes()
    assert sha256(raw_helper).hexdigest() == '207d59f6d233ab82ed55bbed6d7deefaeb1fdfa616f1c1278056a3fac65d2934'
    CAPTURED[str(FIXED)] = raw_helper
    fixed = module('tools.hia_cold_fixed_write_groups', FIXED)
    sys.modules['tools.hia_cold_fixed_write_groups'] = fixed
    imports = []
    def traced_import(name, *args, **kwargs):
        imports.append(name)
        return builtins.__import__(name, *args, **kwargs)
    namespace['__builtins__'] = {**vars(builtins), '__import__': traced_import}
    function, = [n for n in ast.parse(driver_raw).body if isinstance(n, ast.FunctionDef) and n.name == 'policy_source']
    try:
        exec(compile(ast.Module(body=[function], type_ignores=[]), '<actual-pinned-policy-source>', 'exec'), namespace)
        result = namespace['policy_source'](word=word, digest_memo=digest_memo)
        return result, imports, fixed
    finally:
        for name in ('tools.hia_cold_fixed_write_groups', 'tools.hia_cold_chunk_digest_memo', 'tools'):
            del sys.modules[name]


class CurrentLaneTests(unittest.TestCase):
    def test_all_four_exact_boolean_lanes(self):
        for word in (False, True):
            for memo in (False, True):
                with self.subTest(word=word, digest_memo=memo):
                    old, old_imports, _ = evaluate('before', word=word, digest_memo=memo)
                    new, new_imports, fixed = evaluate('candidate', word=word, digest_memo=memo)
                    selected = word and memo
                    self.assertNotIn('tools.hia_cold_fixed_write_groups', old_imports)
                    self.assertEqual(new_imports.count('tools.hia_cold_fixed_write_groups'), int(selected))
                    if selected:
                        self.assertEqual(sha256(old.encode()).hexdigest(), ORIGINAL_POLICY_SHA)
                        self.assertEqual(sha256(new.encode()).hexdigest(), CANDIDATE_POLICY_SHA)
                        self.assertEqual(fixed.original_source(new), old)
                    else:
                        self.assertEqual(new, old)
                    OBSERVED.append({'word': word, 'digest_memo': memo, 'selected_current_lane': selected,
                                     'before': pin(old.encode()), 'after': pin(new.encode()),
                                     'entire_output_byte_equal': new == old,
                                     'new_helper_import_count': new_imports.count('tools.hia_cold_fixed_write_groups')})

    def test_old_non_boolean_word_inputs_keep_complete_original_output(self):
        for word in (None, 0, 1, 'word'):
            for memo in (False, True):
                with self.subTest(word=word, digest_memo=memo):
                    old, _, _ = evaluate('before', word=word, digest_memo=memo)
                    new, imported, _ = evaluate('candidate', word=word, digest_memo=memo)
                    self.assertEqual(old, new)
                    self.assertNotIn('tools.hia_cold_fixed_write_groups', imported)

    def test_invalid_digest_memo_rejection_is_unchanged(self):
        for value in (None, 0, 1, 'memo'):
            for generator in ('before', 'candidate'):
                with self.subTest(generator=generator, digest_memo=value):
                    with self.assertRaisesRegex(ValueError, '^digest_memo must be an explicit boolean$'):
                        evaluate(generator, digest_memo=value)

    def test_changed_complete_policy_fails_closed_only_at_selected_hook(self):
        old, _, _ = evaluate('before', mutate_source=True)
        self.assertNotEqual(sha256(old.encode()).hexdigest(), ORIGINAL_POLICY_SHA)
        with self.assertRaisesRegex(ValueError, '^complete original cold policy differs$'):
            evaluate('candidate', mutate_source=True)
        old_false, _, _ = evaluate('before', digest_memo=False, mutate_source=True)
        new_false, imports, _ = evaluate('candidate', digest_memo=False, mutate_source=True)
        self.assertEqual(old_false, new_false)
        self.assertNotIn('tools.hia_cold_fixed_write_groups', imports)


def main():
    began = time.monotonic_ns()
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CurrentLaneTests))
    for path, raw in CAPTURED.items():
        assert Path(path).read_bytes() == raw, path
    report = {'schema': 'hepta.cold-fixed-write-current-lane-source-controls.v1',
              'python': sys.version, 'executable': sys.executable,
              'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
              'passed': result.wasSuccessful(), 'elapsed_ns': time.monotonic_ns() - began,
              'actual_complete_boolean_lanes': OBSERVED,
              'all_captured_source_bytes_unchanged_after': True,
              'captured_inputs': {p: pin(raw) for p, raw in sorted(CAPTURED.items())},
              'native_or_hia_program_executed': False,
              'native_author_qualification_claimed': False,
              'whole_cold_qualified': False, 'performance_gain_claimed': False}
    with (HERE / 'lane-controls-v2-report.json').open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({'tests': result.testsRun, 'passed': result.wasSuccessful(),
                      'complete_boolean_lanes': len(OBSERVED), 'elapsed_ns': report['elapsed_ns'],
                      'native_executed': False}), flush=True)
    raise SystemExit(0 if result.wasSuccessful() else 1)


if __name__ == '__main__':
    main()
