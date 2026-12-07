"""Pure source/readback controls; synthetic receipts execute no native program."""
import ast
import base64
import copy
import importlib.util
from hashlib import sha1, sha256
import marshal
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

from tools import construct_hia_native_distribution_frontend as frontend
from tools import export_hia_native_cold_bootstrap as exporter
from tools import hia_cold_owner_source_root as successor
from tools import hia_native_cold_preseed as preseed


ROOT = Path(__file__).resolve().parents[1]
CAPSULE = base64.b64decode('f0VMRgIBAQAAAAAAAAAAAAIAPgABAAAAsABAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAEAAOAACAAAAAAAAAAEAAAAFAAAAAAAAAAAAAAAAAEAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAUeV0ZAYAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAABIgzwkAQ+FFQIAAEiB7KAAAAC4SAAAADH/vgoEAAAPBUiFwA+I9wEAAIPgD4P4Dw+F6wEAALgFAAAAMf9IieYPBUiFwA+I1gEAAItEJBglAPAAAD0AgAAAD4XCAQAATItsJDBJgf2AAAAAD4KwAQAASYH9AAAEAA+HowEAALgJAAAAMf9Mie66AQAAAEG6AgAAAEUxwEUxyQ8FSD0B8P//D4N6AQAASYnEuAkAAAAx/74AEEAAugMAAABBuiIAAABJx8D/////RTHJDwVIPQHw//8Pg0gBAABJicdMjbAAAEAATInnTInuTInyuYAAAABNifhBuQAAQADoAAAAAIP4AXQTg/gCD4SaAAAAg/gEdNHpCgEAADHbSYtuOEmLRN4ISInpg+EDSMHtAoXJdDiD+QF1Dkw56A+D4wAAAEwB4Oslg/kCdRFIPYAAAAAPg80AAABMAfDrD0g9AABAAA+DvAAAAEwB+EiJBNz/w4P7BnKqSIXtD4WlAAAASYsGSIs8JEiLdCQISItUJBBMi1QkGEyLRCQgTItMJCgPBUmJRwjpPP///0mLHkmLbghJi1YQSIXtdGpIgf2CAAAAd2FIjQTrSD0AAEAAd1VIjQTqSD0AAEAAd0lIgfsAAEAAc0BIgfoAAEAAczdJiwQfSIP4/3QNSD0AAEAAcyVMAfjrAjHASYkEF0iDwwhIg8IISP/NddZJx0cIAAAAAOnC/v//uDwAAAC/QQAAAA8FDws=')


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class Capture:
    def __init__(self, files):
        self.files, self.reads = files, []

    def read(self, path, expected=None):
        raw = self.files[str(path)]
        if expected is not None and pin(raw) != {key: expected[key] for key in ('bytes', 'sha256')}:
            raise ValueError('fixture captured input pin differs')
        self.reads.append(str(path))
        return raw


class Source:
    root = Path('/fixture/source')
    head = 'a' * 40

    def __init__(self, capture):
        self.capture = capture

    def read(self, member, expected=None):
        return self.capture.read(self.root / member, expected)


def readback_fixture():
    """The programs, Core and wire below are labeled data, never executable."""
    directory = Path('/fixture/preseed')
    files, calls, roots, historical = {}, [], {}, []
    policy = b'fixture native owner policy'
    old_policy = b'fixture historical owner policy'
    product = successor.reference_image(CAPSULE, 426, policy)
    original = {name: b'fixture historical root: ' + name.encode() for name in exporter.ROOT_NAMES}
    original['hia-cold-process-owner'] = successor.reference_image(CAPSULE, 426, old_policy)
    root_pins = {name: pin(raw) for name, raw in original.items()}
    for name, raw in original.items():
        path = directory / 'bootstrap' / name
        files[str(path)] = raw
        historical.append({'name': name, 'path': str(path), **pin(raw)})
        roots[name] = raw
    roots['hia-cold-process-owner'] = product
    source_pins = {}
    for role in ('cold_replay_owner', 'cold_replay_owner_packer'):
        member = 'examples/hia_bootstrap/' + role + '.hepta'
        raw = b'fixture HIA source: ' + role.encode() + b'\n'
        if role == 'cold_replay_owner_packer':
            raw = (ROOT / member).read_bytes()
        files[str(Source.root / member)] = raw
        source_pins[member] = pin(raw)
    authoring = {}
    for member in (successor.HELPER_PATH, successor.AUTHOR_PATH, successor.ADAPTER_PATH):
        raw = ((ROOT / member).read_bytes() if member != successor.AUTHOR_PATH
               else b'fixture complete author bytes; no execution\n')
        files[str(Source.root / member)] = raw
        authoring[member] = {'path': str(Source.root / member), **pin(raw)}

    def call(label, program, raw, stdout, arguments=()):
        row = {'label': label, 'executable': str(program), 'executable_pin': pin(files[str(program)]),
               'arguments': list(arguments), 'returncode': 0, 'input': pin(raw),
               'stdout': pin(stdout), 'stderr': pin(b'')}
        calls.append((row, raw, stdout))

    for role, flat in (('cold_replay_owner', policy), ('cold_replay_owner_packer', b'fixture packer policy')):
        source = files[str(Source.root / ('examples/hia_bootstrap/' + role + '.hepta'))]
        core, projected = b'fixture Core: ' + role.encode(), b'fixture wire: ' + role.encode()
        call(role + '-core', directory / 'bootstrap/hia-seed-assembly', source, core, ('--agent-compact',))
        call(role + '-project', directory / 'bootstrap/hia-seed-projector', b'[' + core + b',"f0",1]', projected)
        call(role + '-flat-v1', directory / 'bootstrap/hia-seed-backend', projected, flat)
        files[str(directory / 'products' / (role + '-v1.flat'))] = flat
    packer_flat = files[str(directory / 'products/cold_replay_owner_packer-v1.flat')]
    packer = b'fixture native packer product; never executed'
    call('cold_replay_owner_packer-v1-filter', directory / 'bootstrap/hia-seed-filter-pack',
         b'HIAFLT01' + struct.pack('<Q', len(packer_flat)) + packer_flat, packer)
    packer_path = directory / 'products/cold_replay_owner_packer-v1.tool'
    files[str(packer_path)] = packer
    call('current-process-owner', packer_path, b'HIACOP01' + struct.pack('<Q', len(policy)) + policy, product)
    capsule_path = directory / 'products/current-process-owner-capsule.bin'
    files[str(capsule_path)] = CAPSULE
    derivation = {
        'schema': 'hepta.hia.current-owner-root-derivation.v1', 'authoring_inputs': authoring,
        'preseed_predecessor': {'bytes': successor.ORIGINAL_PRESEED_PIN[0],
                                'sha256': successor.ORIGINAL_PRESEED_PIN[1]},
        'sources': source_pins, 'policy': pin(policy), 'native_profile': 'v1', 'product': pin(product),
        'native_packer': {'path': str(packer_path), **pin(packer)},
        'reference_capsule': {'path': str(capsule_path), **pin(CAPSULE), 'policy_hole': 426},
        'invocation_labels': [row['label'] for row, _, _ in calls],
        'policy_source_generation_equal': True, 'unchanged_packer_source': True,
        'independent_complete_byte_comparison': True,
        'historical_complete_byte_comparison': True, 'native_stdout_selected': True,
        'whole_cold_qualification_claimed': False,
        'helper_source_head': Source.head,
        'helper_git_blob': sha1(b'blob ' + str(len(files[str(Source.root / successor.HELPER_PATH)])).encode()
                               + b'\0' + files[str(Source.root / successor.HELPER_PATH)]).hexdigest(),
    }
    seeds = {'current_root_derivations': {'hia-cold-process-owner': derivation},
             'historical_bootstrap_inputs': historical, 'sources': source_pins}
    return {'directory': directory, 'files': files, 'calls': calls, 'roots': roots,
            'seeds': seeds, 'root_pins': root_pins}


def check_fixture(fixture):
    capture = Capture(fixture['files'])
    with mock.patch.object(exporter, 'ORIGINAL_ROOT_PINS', fixture['root_pins']):
        exporter.check_owner_derivation(Source(capture), fixture['directory'], fixture['seeds'],
                                        fixture['roots'], fixture['calls'], capture)
    return capture


class OwnerSourceHistoryTests(unittest.TestCase):
    def committed_helper(self, root):
        path = root / successor.HELPER_PATH
        path.parent.mkdir()
        path.write_bytes((ROOT / successor.HELPER_PATH).read_bytes())
        path.chmod(0o644)
        env = os.environ.copy()
        env.update(GIT_AUTHOR_NAME='HIA source unit fixture', GIT_AUTHOR_EMAIL='hia-fixture@example.invalid',
                   GIT_COMMITTER_NAME='HIA source unit fixture', GIT_COMMITTER_EMAIL='hia-fixture@example.invalid',
                   GIT_AUTHOR_DATE='2000-01-01T00:00:00+0000', GIT_COMMITTER_DATE='2000-01-01T00:00:00+0000')
        def git(*arguments, raw=None):
            return subprocess.check_output(['/usr/bin/git', '-c', 'core.autocrlf=false',
                '-c', 'core.hooksPath=/dev/null', '-C', str(root), *arguments],
                input=raw, stderr=subprocess.PIPE, env=env, timeout=10)
        git('init', '--quiet')
        git('add', '--', successor.HELPER_PATH)
        tree = git('write-tree').decode().strip()
        commit = git('commit-tree', tree, raw=b'Private source admission unit fixture\n').decode().strip()
        git('update-ref', 'HEAD', commit)
        return path, commit

    def test_complete_preseed_and_export_original_bytes_are_recoverable(self):
        for member, inverse, expected in (
            (successor.PRESEED_PATH, successor.preseed_predecessor, successor.ORIGINAL_PRESEED_PIN),
            (successor.EXPORT_PATH, successor.export_predecessor, successor.ORIGINAL_EXPORT_PIN)):
            raw = (ROOT / member).read_bytes()
            previous = inverse(raw)
            self.assertEqual(successor.identity(previous), expected)
            for changed in (b'X' + raw[1:], raw + b'\n', raw.replace(b'timeout=30', b'timeout=31', 1)):
                if changed != raw:
                    with self.subTest(member=member), self.assertRaises(ValueError):
                        inverse(changed)

    def test_preseed_changes_only_current_root_selection_and_derivation(self):
        raw = (ROOT / successor.PRESEED_PATH).read_bytes()
        before = ast.parse(successor.preseed_predecessor(raw))
        after = ast.parse(raw)
        old_class = next(n for n in before.body if isinstance(n, ast.ClassDef))
        new_class = next(n for n in after.body if isinstance(n, ast.ClassDef))
        methods = lambda node: {n.name: ast.dump(n, include_attributes=False) for n in node.body
                                if isinstance(n, ast.FunctionDef)}
        old, new = methods(old_class), methods(new_class)
        self.assertEqual(set(old), set(new))
        self.assertEqual([name for name in old if old[name] != new[name]], ['construct'])
        self.assertEqual(frontend.ORIGINAL_ROOT_PINS, exporter.ORIGINAL_ROOT_PINS)
        self.assertEqual((exporter.ORIGINAL_ROOT_PINS['hia-cold-process-owner']['bytes'],
                          exporter.ORIGINAL_ROOT_PINS['hia-cold-process-owner']['sha256']),
                         successor.HISTORICAL_OWNER_PIN)

    def test_frontend_captures_both_complete_helpers_before_loading(self):
        capture = frontend.Capture()
        module = frontend.load_actual_preseed(ROOT, capture)
        self.assertEqual(module.ROOT_NAMES, frontend.ROOT_NAMES)
        for member in (successor.PRESEED_PATH, successor.HELPER_PATH):
            self.assertIn(str(ROOT / member), capture.rows)
        capture.verify()

    def test_changed_preseed_or_helper_is_rejected_before_any_compilation(self):
        for changed_member in (successor.PRESEED_PATH, successor.HELPER_PATH):
            with self.subTest(member=changed_member), tempfile.TemporaryDirectory() as folder:
                root = Path(folder).resolve()
                (root / 'tools').mkdir()
                for member in (successor.PRESEED_PATH, successor.HELPER_PATH):
                    raw = (ROOT / member).read_bytes()
                    if member == changed_member:
                        raw += b'\n# unreviewed current helper\n'
                    (root / member).write_bytes(raw)
                with mock.patch.object(frontend, 'compile', create=True,
                                       side_effect=AssertionError('unreviewed helper executed')) as compile_source:
                    with self.assertRaisesRegex(ValueError, 'input pin differs'):
                        frontend.load_actual_preseed(root, frontend.Capture())
                    compile_source.assert_not_called()

    def test_actual_deriver_ignores_module_cache_and_timestamp_valid_bytecode(self):
        class ReachedActualSource(Exception):
            pass

        class BuilderSentinel:
            @property
            def source(self):
                raise ReachedActualSource('actual raw helper read the builder; no native call')

        forged_source = ('FORGED = True\n'
                         'def derive_current_owner(builder):\n'
                         '    raise RuntimeError("cached helper replacement executed")\n')
        for variant in ('sys_modules', 'timestamp_valid_pyc'):
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as folder:
                root = Path(folder).resolve()
                path, commit = self.committed_helper(root)
                decoy = types.ModuleType('tools.hia_cold_owner_source_root')
                exec(compile(forged_source, str(path), 'exec'), decoy.__dict__)
                replacement = {'tools.hia_cold_owner_source_root': decoy} if variant == 'sys_modules' else {}
                if variant == 'timestamp_valid_pyc':
                    info = path.stat()
                    pyc = Path(importlib.util.cache_from_source(str(path)))
                    pyc.parent.mkdir()
                    code = compile(forged_source, str(path), 'exec')
                    pyc.write_bytes(importlib.util.MAGIC_NUMBER + struct.pack('<3I', 0,
                        int(info.st_mtime) & 0xffffffff, info.st_size) + marshal.dumps(code))
                    spec = importlib.util.spec_from_file_location('_valid_bytecode_control', path)
                    control = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(control)
                    self.assertTrue(control.FORGED, 'the retained bytecode attack fixture must be valid')
                with mock.patch.dict(sys.modules, replacement):
                    function, binding = preseed.load_current_owner_helper(root)
                    self.assertEqual(binding['source_head'], commit)
                    self.assertEqual(binding['sha256'], pin(path.read_bytes())['sha256'])
                    self.assertIsNot(function, decoy.derive_current_owner)
                    with self.assertRaises(ReachedActualSource):
                        function(BuilderSentinel())

    def test_working_helper_not_equal_to_committed_bytes_is_rejected_before_execution(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            path, _ = self.committed_helper(root)
            path.write_bytes(path.read_bytes() + b'\n# changed after source freeze\n')
            with mock.patch.object(preseed, 'compile', create=True,
                                   side_effect=AssertionError('unadmitted helper executed')) as compile_source:
                with self.assertRaisesRegex(ValueError, 'changed during admission'):
                    preseed.load_current_owner_helper(root)
                compile_source.assert_not_called()


class OwnerNativeReadbackTests(unittest.TestCase):
    def test_complete_synthetic_readback_reads_every_native_input_and_output(self):
        fixture = readback_fixture()
        capture = check_fixture(fixture)
        self.assertEqual(set(capture.reads), set(fixture['files']))

    def test_missing_duplicate_reordered_and_modified_native_calls_are_rejected(self):
        for variant in ('missing', 'duplicate', 'reordered', 'source', 'program', 'argv',
                        'projected', 'returncode', 'stderr', 'stdout_pin', 'packer_packet'):
            fixture = readback_fixture()
            calls = fixture['calls']
            if variant == 'missing': calls.pop(2)
            elif variant == 'duplicate': calls.insert(3, copy.deepcopy(calls[2]))
            elif variant == 'reordered': calls[0], calls[1] = calls[1], calls[0]
            elif variant == 'source':
                row, raw, stdout = calls[0]; row['input'] = pin(raw + b'X'); calls[0] = (row, raw + b'X', stdout)
            elif variant == 'program': calls[0][0]['executable'] = '/fixture/foreign-tool'
            elif variant == 'argv': calls[0][0]['arguments'] = []
            elif variant == 'projected':
                row, raw, stdout = calls[1]; row['input'] = pin(raw + b'X'); calls[1] = (row, raw + b'X', stdout)
            elif variant == 'returncode': calls[2][0]['returncode'] = 1
            elif variant == 'stderr': calls[2][0]['stderr'] = pin(b'failed')
            elif variant == 'stdout_pin': calls[2][0]['stdout'] = pin(b'different')
            elif variant == 'packer_packet':
                row, raw, stdout = calls[-1]; row['input'] = pin(raw + b'X'); calls[-1] = (row, raw + b'X', stdout)
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                check_fixture(fixture)

    def test_modified_source_capsule_policy_roots_and_claims_are_rejected(self):
        for variant in ('helper_missing', 'helper_pin', 'helper_blob', 'helper_head', 'source_pin',
                        'old_root_pin', 'old_root_path', 'old_root_duplicate',
                        'policy_pin', 'policy_bytes', 'packer_bytes', 'product', 'capsule_bytes',
                        'capsule_hole', 'capsule_pin', 'reference_flag', 'source_flag', 'native_flag',
                        'qualification_claim', 'extra_field'):
            fixture = readback_fixture()
            d = fixture['seeds']['current_root_derivations']['hia-cold-process-owner']
            files, directory = fixture['files'], fixture['directory']
            if variant == 'helper_missing': del d['authoring_inputs'][successor.HELPER_PATH]
            elif variant == 'helper_pin': d['authoring_inputs'][successor.HELPER_PATH]['sha256'] = '0' * 64
            elif variant == 'helper_blob': d['helper_git_blob'] = '0' * 40
            elif variant == 'helper_head': d['helper_source_head'] = '0' * 40
            elif variant == 'source_pin': d['sources']['examples/hia_bootstrap/cold_replay_owner.hepta'] = pin(b'other')
            elif variant == 'old_root_pin': fixture['seeds']['historical_bootstrap_inputs'][0]['sha256'] = '0' * 64
            elif variant == 'old_root_path': fixture['seeds']['historical_bootstrap_inputs'][0]['path'] = '/fixture/foreign-root'
            elif variant == 'old_root_duplicate': fixture['seeds']['historical_bootstrap_inputs'].append(
                copy.deepcopy(fixture['seeds']['historical_bootstrap_inputs'][0]))
            elif variant == 'policy_pin': d['policy'] = pin(b'other policy')
            elif variant == 'policy_bytes': files[str(directory / 'products/cold_replay_owner-v1.flat')] += b'X'
            elif variant == 'packer_bytes': files[str(directory / 'products/cold_replay_owner_packer-v1.tool')] += b'X'
            elif variant == 'product': fixture['roots']['hia-cold-process-owner'] += b'X'
            elif variant == 'capsule_bytes': files[str(directory / 'products/current-process-owner-capsule.bin')] += b'X'
            elif variant == 'capsule_hole': d['reference_capsule']['policy_hole'] += 1
            elif variant == 'capsule_pin': d['reference_capsule']['sha256'] = '0' * 64
            elif variant == 'reference_flag': d['independent_complete_byte_comparison'] = False
            elif variant == 'source_flag': d['policy_source_generation_equal'] = False
            elif variant == 'native_flag': d['native_stdout_selected'] = False
            elif variant == 'qualification_claim': d['whole_cold_qualification_claimed'] = True
            elif variant == 'extra_field': d['skip_source_checks'] = True
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                check_fixture(fixture)

    def test_reference_is_exactly_bounded_and_does_not_accept_another_capsule(self):
        self.assertEqual(successor.identity(CAPSULE), successor.CAPSULE_PIN)
        result = successor.reference_image(CAPSULE, 426, b'fixture policy')
        self.assertEqual(struct.unpack_from('<2Q', result, 96), (len(result), len(result)))
        self.assertEqual(struct.unpack_from('<I', result, 426)[0], 304)
        for prefix, hole, policy in ((CAPSULE + b'X', 426, b'policy'),
                                    (CAPSULE, 427, b'policy'),
                                    (CAPSULE, 426, b''),
                                    (CAPSULE, 426, b'X' * 1048576)):
            with self.assertRaises(ValueError):
                successor.reference_image(prefix, hole, policy)


if __name__ == '__main__':
    unittest.main()
