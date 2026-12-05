"""Refusal and restoration controls for explicit private metadata test data."""
from contextlib import contextmanager
import importlib
import importlib.machinery
import importlib.util
import marshal
from pathlib import Path
import stat
import struct
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch

from tests import hia_retained_caller_source_fixture as reader
from tests import hia_retained_metadata_data as subject
from tests import hia_retained_solver_contract_data as source
from tools import hia_additive_caller_gate_history as gates

ROOT = Path(__file__).resolve().parents[1]
METHOD_ID = sorted(subject.METHOD_IDS)[0]


def load_at(name, root):
    spec = importlib.util.spec_from_file_location(name, root / (name.replace('.', '/') + '.py'))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    parent, child = name.rsplit('.', 1)
    setattr(sys.modules[parent], child, module)
    spec.loader.exec_module(module)
    return module


class RetainedMetadataDataTests(unittest.TestCase):
    @contextmanager
    def fixture(self):
        with tempfile.TemporaryDirectory(prefix='hia-retained-metadata-data-') as directory:
            actual, private = Path(directory) / 'actual', Path(directory) / 'private'
            actual.mkdir()
            private.mkdir()
            authority = reader._authority((ROOT / reader.FIXTURE).read_bytes())
            names = {reader.SOURCE, reader.FIXTURE, reader.ENGINE}
            for domain in authority['domains'].values():
                names.update(domain['current'])
            dependencies = {gates.SELF, gates.FIXTURE, *gates.SOURCES}
            for name in names | set(source.INPUTS) | dependencies | {subject.SOURCE, subject.CONTROL_SOURCE}:
                raw, mode = source._physical(ROOT / name)
                target = actual / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
                target.chmod(mode)
            captured = {name: source._physical(actual / name) for name in names}
            with source.prepare(actual, captured,
                    expected_prior={'bytes': source.PRIOR[0], 'sha256': source.PRIOR[1]},
                    expected_proof={'bytes': source.PROOF_PRIOR[0], 'sha256': source.PROOF_PRIOR[1]},
                    expected_tools={'bytes': source.TOOLS_PRIOR[0], 'sha256': source.TOOLS_PRIOR[1]}) as data:
                for name, (raw, mode) in data.sources.items():
                    target = private / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(raw)
                    target.chmod(mode)
            absent = object()
            saved, parents, aliases = {}, {}, {}
            for name in (*subject.MODULES, subject.CONTROLS):
                parent_name, child = name.rsplit('.', 1)
                parent = sys.modules[parent_name]
                saved[name] = sys.modules.get(name, absent)
                parents[parent_name] = parent
                aliases[name] = (parent, child, child in vars(parent), vars(parent).get(child))
            try:
                for name in (*subject.MODULES, subject.CONTROLS):
                    load_at(name, actual)
                controls = sys.modules[subject.CONTROLS]
                yield actual, private, captured, controls
            finally:
                for name, parent in parents.items():
                    sys.modules[name] = parent
                for name, value in saved.items():
                    if value is absent:
                        sys.modules.pop(name, None)
                    else:
                        sys.modules[name] = value
                    parent, child, existed, old = aliases[name]
                    if existed:
                        setattr(parent, child, old)
                    else:
                        vars(parent).pop(child, None)

    def snapshot(self, controls):
        names = (*subject.MODULES, subject.CONTROLS)
        return (controls.ROOT, controls.__file__, sys.dont_write_bytecode,
                tuple((name, sys.modules.get(name)) for name in names),
                tuple((name, sys.modules.get(name)) for name in ('tools', 'tests')),
                tuple((name, name.rsplit('.', 1)[1] in vars(sys.modules[name.rsplit('.', 1)[0]]),
                       vars(sys.modules[name.rsplit('.', 1)[0]]).get(name.rsplit('.', 1)[1])) for name in names))

    def scope(self, actual, private, captured, controls, method_id=METHOD_ID):
        return subject.metadata_data(actual, private, captured, controls, method_id)

    def test_real_private_origins_and_all62_restore_without_relabelling(self):
        with self.fixture() as (actual, private, captured, controls):
            before = self.snapshot(controls)
            originals = {name: sys.modules[name] for name in subject.MODULES}
            origins = {name: module.__file__ for name, module in originals.items()}
            gate = sys.modules[subject.MODULES[0]]
            _, ids = gate.load_declared_suite(subject.MODULES[1:])
            self.assertEqual(len(ids), 62)
            with self.scope(actual, private, captured, controls) as report:
                self.assertEqual(controls.ROOT, private)
                self.assertEqual(report['scope'], 'PRIVATE_HISTORICAL_METADATA_CONTROL_DATA_ONLY')
                for name in subject.MODULES:
                    self.assertIsNot(sys.modules[name], originals[name])
                    self.assertEqual(Path(sys.modules[name].__file__), private / (name.replace('.', '/') + '.py'))
                    self.assertEqual(originals[name].__file__, origins[name])
                _, private_ids = sys.modules[subject.MODULES[0]].load_declared_suite(subject.MODULES[1:])
                self.assertEqual(private_ids, ids)
                for key in ('already_loaded_module_origins_relabelled', 'repository_source_rewritten',
                            'current_product_execution_qualified', 'historical_methods_executed_as_current'):
                    self.assertIs(report[key], False)
            self.assertEqual(self.snapshot(controls), before)
            # -B prevents writing bytecode, but a normal source loader can still
            # read an existing timestamp cache. Its exact inventory must refuse.
            name = subject.MODULES[0]
            path = private / (name.replace('.', '/') + '.py')
            raw, info = path.read_bytes(), path.stat()
            cache = Path(importlib.util.cache_from_source(str(path)))
            cache.parent.mkdir()
            mutant = compile(raw + b'\nHIA_PRIVATE_CACHED_CODE_CONTROL=True\n', str(path), 'exec')
            cache.write_bytes(importlib.util.MAGIC_NUMBER +
                              struct.pack('<III', 0, int(info.st_mtime), len(raw)) + marshal.dumps(mutant))
            try:
                with self.assertRaisesRegex(ValueError, 'private inventory'):
                    with self.scope(actual, private, captured, controls):
                        self.fail('unrecorded cached code entered private metadata scope')
                self.assertEqual(path.read_bytes(), raw)
                self.assertEqual(self.snapshot(controls), before)
            finally:
                cache.unlink()
                cache.parent.rmdir()

    def test_wrong_scope_and_actual_module_origin_refuse_before_private_import(self):
        with self.fixture() as (actual, private, captured, controls):
            before = self.snapshot(controls)
            for method_id in ('unknown', METHOD_ID + '.suffix'):
                with self.subTest(method_id=method_id), self.assertRaises(ValueError):
                    with self.scope(actual, private, captured, controls, method_id):
                        self.fail('unknown metadata method entered private scope')
                self.assertEqual(self.snapshot(controls), before)
            module = sys.modules[subject.MODULES[1]]
            with patch.object(module, '__file__', str(private / 'foreign.py')):
                with self.assertRaisesRegex(ValueError, 'foreign actual origin'):
                    with self.scope(actual, private, captured, controls):
                        self.fail('redirected current origin entered private scope')
            self.assertEqual(self.snapshot(controls), before)

    def test_each_partial_private_import_restores_every_target_alias(self):
        real = importlib.machinery.SourceFileLoader.exec_module
        for failure_at in range(1, len(subject.MODULES) + 1):
            with self.subTest(failure_at=failure_at), self.fixture() as (actual, private, captured, controls):
                before = self.snapshot(controls)
                seen = []
                def execute(loader, module):
                    if Path(module.__file__).is_relative_to(private):
                        seen.append(module.__name__)
                        if len(seen) == failure_at:
                            raise RuntimeError('partial private import')
                    return real(loader, module)
                with patch.object(importlib.machinery.SourceFileLoader, 'exec_module', execute):
                    with self.assertRaisesRegex(RuntimeError, 'partial private import'):
                        with self.scope(actual, private, captured, controls):
                            self.fail('partial private import reached body')
                self.assertEqual(len(seen), failure_at)
                self.assertEqual(self.snapshot(controls), before)

    def test_partial_original_admission_restores_initially_absent_modules(self):
        with self.fixture() as (actual, private, captured, controls):
            selected = subject.MODULES[1:3]
            for name in selected:
                sys.modules.pop(name)
                parent, child = name.rsplit('.', 1)
                delattr(sys.modules[parent], child)
            before = self.snapshot(controls)
            original_import = importlib.import_module
            seen = []
            def admit(name, *arguments, **options):
                if name in selected:
                    seen.append(name)
                    if len(seen) == 2:
                        raise RuntimeError('partial original admission')
                    return load_at(name, actual)
                return original_import(name, *arguments, **options)
            with patch.object(importlib, 'import_module', side_effect=admit):
                with self.assertRaisesRegex(RuntimeError, 'partial original admission'):
                    with self.scope(actual, private, captured, controls):
                        self.fail('partial admission reached private body')
            self.assertEqual(seen, list(selected))
            self.assertEqual(self.snapshot(controls), before)

    def test_body_exception_restores_real_parents_modules_and_root(self):
        with self.fixture() as (actual, private, captured, controls):
            before = self.snapshot(controls)
            with self.assertRaisesRegex(RuntimeError, 'private metadata body'):
                with self.scope(actual, private, captured, controls):
                    raise RuntimeError('private metadata body')
            self.assertEqual(self.snapshot(controls), before)

    def test_terminal_module_parent_root_and_bytecode_mutations_refuse_and_restore(self):
        for target in ('module', 'alias', 'tests-parent', 'tools-parent', 'controls',
                       'controls-alias', 'controls-origin', 'root', 'origin', 'bytecode'):
            with self.subTest(target=target), self.fixture() as (actual, private, captured, controls):
                before = self.snapshot(controls)
                with self.assertRaises(ValueError):
                    with self.scope(actual, private, captured, controls):
                        if target == 'module':
                            sys.modules[subject.MODULES[1]] = ModuleType('substitute')
                        elif target == 'alias':
                            setattr(sys.modules['tests'], subject.MODULES[1].split('.')[-1], object())
                        elif target.endswith('-parent'):
                            name = target.split('-')[0]
                            sys.modules[name] = ModuleType(name)
                        elif target == 'controls':
                            sys.modules[subject.CONTROLS] = ModuleType('substitute controls')
                        elif target == 'controls-alias':
                            setattr(sys.modules['tests'], subject.CONTROLS.split('.')[-1], object())
                        elif target == 'controls-origin':
                            controls.__file__ = str(private / 'forged-control.py')
                        elif target == 'root':
                            controls.ROOT = actual
                        elif target == 'origin':
                            sys.modules[subject.MODULES[1]].__file__ = str(actual / 'forged.py')
                        else:
                            sys.dont_write_bytecode = not sys.dont_write_bytecode
                self.assertEqual(self.snapshot(controls), before)

    def test_terminal_actual_and_private_bytes_modes_and_capture_refuse_and_restore(self):
        selected = subject.MODULES[1].replace('.', '/') + '.py'
        for place in ('actual', 'private', 'controls-source', 'helper-source', 'capture'):
            for mutation in ('bytes', 'mode'):
                with self.subTest(place=place, mutation=mutation), self.fixture() as (actual, private, captured, controls):
                    before = self.snapshot(controls)
                    with self.assertRaises(ValueError):
                        with self.scope(actual, private, captured, controls):
                            if place == 'capture':
                                raw, mode = captured[selected]
                                captured[selected] = (raw + b'\n', mode) if mutation == 'bytes' else (raw, mode ^ stat.S_IXUSR)
                            else:
                                path = (private / selected if place == 'private' else
                                        actual / subject.CONTROL_SOURCE if place == 'controls-source' else
                                        actual / subject.SOURCE if place == 'helper-source' else actual / selected)
                                if mutation == 'bytes':
                                    path.write_bytes(path.read_bytes() + b'\n')
                                else:
                                    path.chmod(stat.S_IMODE(path.stat().st_mode) ^ stat.S_IXUSR)
                    self.assertEqual(self.snapshot(controls), before)
        for kind in ('file', 'directory', 'directory-alias'):
            with self.subTest(extra=kind), self.fixture() as (actual, private, captured, controls):
                before = self.snapshot(controls)
                with self.assertRaisesRegex(ValueError, 'private inventory'):
                    with self.scope(actual, private, captured, controls):
                        extra = private / 'unexpected'
                        if kind == 'file':
                            extra.write_bytes(b'unreviewed private payload')
                        elif kind == 'directory':
                            extra.mkdir()
                        else:
                            extra.symlink_to(actual, target_is_directory=True)
                self.assertEqual(self.snapshot(controls), before)


if __name__ == '__main__':
    unittest.main()
