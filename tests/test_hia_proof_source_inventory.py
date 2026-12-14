"""Admission provenance retains loaded-source and actual native-input custody.

Mutation controls execute real modules in fresh private packages. They never
redirect a live module's __file__, replace an identity result, or relabel a
hosted source contract as native evidence.
"""
from __future__ import annotations

import ast
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

from hepta.hia_core_admission_sources import CORE_ADMISSION_SOURCE_FILES
from hepta.hia_verified_input_identity import INPUT_SOURCE_FILES
from hepta import hia_safe_core as safe
from hepta import hia_scalar_proof_contract as scope
from tests.hia_verified_fixture_sources import copy_selected_machine_proof_sources
from tests.hia_verified_isolated_package import copy_verified_native_resources

ROOT = Path(__file__).resolve().parents[1]
AVAILABLE = (platform.system() == "Linux"
             and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") is not None
             and importlib.util.find_spec("z3") is not None)

# These independent entry points do not parse or admit Core. Existing custody
# methods remain bound, while constructing a Worker/package/CLI binding has its
# own source contract. Current-carrier unwrapping and all existing-binding
# checks remain traversed; independent Store export/profile constructors do not.
IMPORT_BOUNDARIES = {
    ("hia_program.py", ("execute_program",)),
    ("hia_opcodes.py", ("validate_execution_observation",)),
    ("hia_worker_bundle.py", ("NativeWorkerBundleBinding", "__init__")),
    ("hia_worker_scheduling_bundle.py", ("NativeWorkerSchedulingBinding", "__init__")),
    ("hia_worker_scheduling_bundle.py", ("NativeWorkerSchedulingBinding", "capture_base")),
    ("hia_worker_scheduling_bundle.py", ("NativeWorkerSchedulingBinding", "capture_scheduler")),
    ("hia_artifact_page_worker_bundle.py", ("NativeArtifactPageWorkerBinding", "__init__")),
    ("hia_core_companion_worker_bundle.py", ("NativeCoreCompanionWorkerBinding", "__init__")),
    ("hia_current_carrier_worker_bundle.py", ("NativeCurrentCarrierWorkerBinding", "__init__")),
    ("hia_worker_store_profile.py", ("NativeWorkerStoreBinding", "__init__")),
    ("hia_worker_store_profile.py", ("_load_store_exports",)),
    ("hia_worker_store_profile.py", ("profile_images",)),
    ("hia_native_helpers.py", ("native_helpers_scope",)),
    *(('hia_default_native.py', (name,)) for name in (
        '_record_pin', '_capture_package', '_package_cli', 'default_cli',
        'default_assembly_text', 'default_assembly_document', '_package_assembly',
        '_verify_assembly_wire', 'default_cli_discovery', 'default_safe_core_pair')),
}
COMMENT_TARGETS = (
    "hia_json_decode.py",
    "hia_core_admission_native.py",
    "hia_core_admission_sources.py",
    "hia_program_composite.py",
    "hia_composite_types_native.py",
    "hia_native_admission_io.py",
    "hia_process_ownership.py",
    "hia_sealed_execution.py",
    "hia_program_selfhost.py",
    "hia_nominal_selection.py",
    "hia_release_image_custody.py",
    "hia_selected_input.py",
    "hia_typed_current_worker_bundle.py",
    "hia_typed_native_coordinator.py",
    "hia_typed_native_product.py",
    "hia_typed_program_worker_bundle.py",
    "hia_typed_workspace_worker_bundle.py",
)
PRELUDE = r'''
from hashlib import sha256
import importlib, json, os, sys
from pathlib import Path
from unittest.mock import patch
root = Path(sys.argv[1])
sys.path.insert(0, str(root))

def comment(path):
    path.write_bytes(path.read_bytes() + b'\n# private source identity control\n')
'''


class _PrivatePackage:
    def child(self, source, *, prepare=None):
        with tempfile.TemporaryDirectory(prefix="hia-proof-source-inventory-") as temporary:
            root = Path(temporary)
            shutil.copytree(ROOT / "hepta", root / "hepta",
                            ignore=shutil.ignore_patterns("__pycache__"))
            copy_selected_machine_proof_sources(ROOT, root / "hepta")
            copy_verified_native_resources(ROOT, root)
            if prepare is not None:
                prepare(root)
            completed = subprocess.run(
                [sys.executable, "-I", "-B", "-c", PRELUDE + textwrap.dedent(source), str(root)],
                capture_output=True, text=True, timeout=90)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


class CoreAdmissionSourceInventoryTests(_PrivatePackage, unittest.TestCase):
    def test_complete_declared_input_bindings_and_native_adapter_drift_in_fresh_process(self):
        self.child(r'''
from hepta.hia_verified_input_identity import INPUT_SOURCE_FILES
from hepta.hia_loaded_source import loaded_source_identity, VerifiedSourceRejected
owner = 'hepta.hia_verified_input_identity'
identity = loaded_source_identity(owner, INPUT_SOURCE_FILES)
assert set(identity) == set(INPUT_SOURCE_FILES) | {'hia_loaded_source.py'}
for filename, digest in identity.items():
    assert digest == sha256((root / 'hepta' / filename).read_bytes()).hexdigest()
path = root / 'hepta/hia_arm64_encoding_native.py'
original = path.read_bytes()
comment(path)
try:
    loaded_source_identity(owner, INPUT_SOURCE_FILES)
except VerifiedSourceRejected as error:
    assert 'loaded module source changed' in str(error)
else:
    raise AssertionError('changed native adapter retained its proof input identity')
path.write_bytes(original)
assert loaded_source_identity(owner, INPUT_SOURCE_FILES) == identity
''')

    def test_relative_import_closure_and_inventory_itself_are_bound(self):
        pending, visited, boundaries = ["hia_program.py"], set(), set()

        def visit(node, filename, context=()):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                context += (node.name,)
                boundary = (filename, context)
                if boundary in IMPORT_BOUNDARIES:
                    boundaries.add(boundary)
                    return
            if isinstance(node, ast.ImportFrom) and node.level:
                self.assertEqual(node.level, 1, (filename, node.lineno))
                modules = [node.module] if node.module else [alias.name for alias in node.names]
                pending.extend(module + ".py" for module in modules)
            for child in ast.iter_child_nodes(node):
                visit(child, filename, context)

        while pending:
            filename = pending.pop()
            if filename in visited:
                continue
            visited.add(filename)
            visit(ast.parse((ROOT / "hepta" / filename).read_text()), filename)
        expected = visited | {"hia_core_admission_sources.py"}
        self.assertEqual(tuple(sorted(expected)), CORE_ADMISSION_SOURCE_FILES)
        self.assertEqual(boundaries, IMPORT_BOUNDARIES)
        for producer in ("hia_program_native.py", "hia_machine_x64.py",
                         "hia_machine_elf.py", "hia_native_byte_abi.py"):
            self.assertNotIn(producer, CORE_ADMISSION_SOURCE_FILES)
            self.assertNotIn(producer, safe.CHECKER_SOURCE_FILES)
        self.assertTrue(expected <= set(INPUT_SOURCE_FILES))
        self.assertTrue(expected <= set(safe.CHECKER_SOURCE_FILES))
        self.assertTrue(expected <= set(scope._DEPENDENCIES))

    def test_admission_io_and_loaded_source_bind_in_both_import_orders(self):
        for first in ("hia_loaded_source", "hia_native_admission_io"):
            with self.subTest(first=first):
                self.child(r'''
importlib.import_module('hepta.' + FIRST)
from hepta.hia_core_admission_sources import CORE_ADMISSION_SOURCE_FILES
from hepta.hia_loaded_source import loaded_source_identity
identity = loaded_source_identity('hepta.hia_core_admission_sources', CORE_ADMISSION_SOURCE_FILES)
assert set(identity) == set(CORE_ADMISSION_SOURCE_FILES)
for filename, digest in identity.items():
    assert digest == sha256((root / 'hepta' / filename).read_bytes()).hexdigest()
'''.replace("FIRST", repr(first)))

    def test_comment_changes_reject_loaded_provenance_and_update_scalar_raw_hashes(self):
        self.child(r'''
from hepta import hia_safe_core as safe
from hepta import hia_scalar_proof_contract as scalar_scope
from hepta.hia_loaded_source import VerifiedSourceRejected
from hepta.hia_verified_input_identity import input_execution_scope
for target in TARGETS:
    before = safe._checker_source_identity()
    scalar_before = scalar_scope._source_identity('validate_translation')
    path = root / 'hepta' / target
    original = path.read_bytes()
    try:
        with input_execution_scope() as observed:
            comment(path)
            digest = sha256(path.read_bytes()).hexdigest()
            assert scalar_scope._source_identity('validate_translation')[target] == digest
            assert scalar_before[target] != digest
            for identify in (safe._checker_source_identity, observed.finish):
                try:
                    identify()
                except VerifiedSourceRejected:
                    pass
                else:
                    raise AssertionError('loaded source drift accepted: ' + target)
    finally:
        path.write_bytes(original)
    assert safe._checker_source_identity() == before
'''.replace("TARGETS", repr(COMMENT_TARGETS)))

    def test_stale_composite_bytecode_cannot_claim_the_current_source_identity(self):
        self.child(r'''
import py_compile
path = root / 'hepta/hia_program_composite.py'
original = path.read_bytes()
assert original.count(b'_PREFIX = "h2internal_"') == 1
changed = original.replace(b'_PREFIX = "h2internal_"', b'_PREFIX = "h3internal_"')
assert len(changed) == len(original)
metadata = path.stat()
path.write_bytes(changed)
os.utime(path, ns=(metadata.st_atime_ns, metadata.st_mtime_ns))
py_compile.compile(str(path), doraise=True, invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
path.write_bytes(original)
os.utime(path, ns=(metadata.st_atime_ns, metadata.st_mtime_ns))
from hepta import hia_program_composite as composite
assert composite._PREFIX == 'h3internal_', 'the stale-cache control did not execute its changed code'
from hepta.hia_loaded_source import loaded_source_identity, VerifiedSourceRejected
try:
    loaded_source_identity(composite.__name__, ('hia_program_composite.py',))
except VerifiedSourceRejected:
    pass
else:
    raise AssertionError('stale composite code claimed current source bytes')
''')


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned z3-solver are required")
class ProofSourceInventoryTests(_PrivatePackage, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from hepta.hia_program import verify_program
        from hepta.hia_program_native import emit_program_machine, compile_program_machine
        from tests.test_hia_program import arithmetic

        cls.document = arithmetic("int.add.wrap", "u32")
        core = verify_program(cls.document)
        image = emit_program_machine(core)
        with tempfile.TemporaryDirectory(prefix="hia-proof-source-artifact-") as temporary:
            final = Path(temporary) / "reference.so"
            compile_program_machine(image, program=core, output=final, linker="ld")
            cls.final_bytes = final.read_bytes()
        cls.object_bytes = image.object_bytes

    def proof_child(self, source):
        def prepare(root):
            (root / "core.json").write_text(json.dumps(self.document))
            (root / "supplied.o").write_bytes(self.object_bytes)
            (root / "supplied.so").write_bytes(self.final_bytes)
        self.child(r'''
from hepta import hia_safe_core as safe
from hepta import hia_scalar_proof_contract as scalar_scope
from hepta import hia_translation_validation as scalar
from hepta.hia_core_admission_sources import CORE_ADMISSION_SOURCE_FILES
from hepta.hia_loaded_source import VerifiedSourceRejected
core = json.loads((root / 'core.json').read_text())
def machine_proof():
    return safe.validate_safe_core_artifact(core, (root / 'supplied.o').read_bytes(),
                                            (root / 'supplied.so').read_bytes())
''' + source, prepare=prepare)

    def test_fresh_sources_keep_real_machine_and_scalar_proofs(self):
        self.proof_child(r'''
machine = machine_proof()
assert machine['ok'] and machine['complete'], machine
scalar_result = scalar.validate_translation(core, core)
assert scalar_result['status'] == 'proved', scalar_result
assert machine['checker']['source_identity'] == safe._checker_source_identity()
assert scalar_result['checker']['source_identity'] == scalar_scope._source_identity('validate_translation')
assert not machine['checker']['producer_reemission_used']
for target in CORE_ADMISSION_SOURCE_FILES:
    digest = sha256((root / 'hepta' / target).read_bytes()).hexdigest()
    assert machine['checker']['source_identity'][target] == digest
    assert machine['checker']['input_execution']['python_sources'][target] == digest
    assert scalar_result['checker']['source_identity'][target] == digest
for producer in ('hia_program_native', 'hia_machine_x64', 'hia_machine_elf', 'hia_native_byte_abi'):
    assert 'hepta.' + producer not in sys.modules, producer
''')

    def test_safe_core_refuses_comment_drift_before_input_scope_publication(self):
        self.proof_child(r'''
original_report = safe._artifact_report
for target in TARGETS:
    path = root / 'hepta' / target
    original_bytes = path.read_bytes()
    produced = []
    def report(*args, **kwargs):
        result = original_report(*args, **kwargs)
        assert result['ok'] and result['complete'], result
        produced.append(result)
        comment(path)
        return result
    try:
        with patch.object(safe, '_artifact_report', report):
            try:
                machine_proof()
            except VerifiedSourceRejected:
                pass
            else:
                raise AssertionError('proof published changed loaded source: ' + target)
        assert len(produced) == 1, 'the real completed proof was not reached'
    finally:
        path.write_bytes(original_bytes)
'''.replace("TARGETS", repr(COMMENT_TARGETS)))

    def test_scalar_proof_refuses_comment_drift_before_final_scope_binding(self):
        self.proof_child(r'''
original_finish = scalar.finish_scalar_proof
for target in TARGETS:
    path = root / 'hepta' / target
    original_bytes = path.read_bytes()
    before = scalar_scope._source_identity('validate_translation')
    completed = []
    def finish(result, observed, **kwargs):
        assert result['status'] == 'proved', result
        completed.append(result['status'])
        comment(path)
        return original_finish(result, observed, **kwargs)
    try:
        with patch.object(scalar, 'finish_scalar_proof', finish):
            result = scalar.validate_translation(core, core)
        assert completed == ['proved']
        assert result['status'] == 'unknown', result
        assert result['reason'] == 'scope_checker_identity_changed_or_unavailable', result
        assert result['checker']['source_identity'] == before
        assert result['counterexample'] is None
        assert not any(value is True for value in result.get('claims', {}).values())
    finally:
        path.write_bytes(original_bytes)
'''.replace("TARGETS", repr(COMMENT_TARGETS)))


if __name__ == "__main__":
    unittest.main()
