"""Explicit current-proof selection around complete retained release preparation.

The 943-node physical proof graph has one independently checked 935-node
predecessor. Historical bridge evidence still executes all of its original
checks over that complete predecessor. Actual capture callbacks and descriptors
continue to describe the current checkout. The original author rebinds the new
graph before its existing no-op/write decision; no historical graph is written
to current production files. Neither old semantic qualifications nor cold or
delivery qualifications are transferred.
"""
from __future__ import annotations
import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import CodeType, FunctionType, ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tests.hia_current_caller_input_profile import Capture
from tools import hia_background_bridge_successor as BRIDGE
from tools import hia_background_bridge_prepare as BINDING
from tools import hia_background_bridge_native_prepare as NATIVE
from tools import hia_typed_current_native_prepare as TYPED
from tools import hia_common_operator_native_prepare as COMMON
from tools import hia_background_bridge_source_derivation as DERIVATION
from tools import hia_background_bridge_generation_derivation as CONTROLS
from tools import hia_generation_source_derivation as GENERATION
from tools import hia_generation_native_prepare as GENERATION_NATIVE
from tools import hia_proof_constructor_successor as PROOF
from tests import hia_common_operator_predecessor_controls as BORROWED
from hepta import hia_loaded_source as LOADED
from tools import hia_native_package_cli_history as HISTORY

SELF = 'tools/hia_native_final_release_prepare.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
MODULE = 'tools.hia_native_final_release_prepare'
PINNED = {'tools/hia_background_bridge_successor.py': [15182, '5d354b1c643fefa2523be12e92a0e587d443ff8f33389b7dc369995796c27700'], 'tools/hia_background_bridge_prepare.py': [5521, '1dac7468c3bc4fb86543f40c762ab5d7821a366bf6b11c80699b00c8baf64f07'], 'tools/hia_background_bridge_native_prepare.py': [8997, '24fa8440dc7c1634978d10c2a5f8e28ec0e59dc6c3cdb47f8115f526a46ecae5'], 'tools/hia_typed_current_native_prepare.py': [5421, 'ee7bf9272820c2763ed9ffc02dfa4a596fcd9236c2e3a16fd28ff308be25f5c1'], 'tools/hia_common_operator_native_prepare.py': [6732, '889fbd89556926fb75aef80d0000f47fe99b06421a29f7596fc2e9a8d5fb2a01'], 'tools/hia_background_bridge_source_derivation.py': [4181, 'a180f4b50bb9cc10e5abbb048decf5cfe2b73fa652c287c42a6f812e94062b85'], 'tools/hia_background_bridge_generation_derivation.py': [18137, 'cfb8c509590236517916e3fade65f9616268406b719b970d032aa99e33426e95'], 'tools/hia_generation_source_derivation.py': [19848, '619f4a990f42732b32b66e34bad937ad2c17696840bb7fa2798bc3b512fb6c33'], 'tools/hia_generation_native_prepare.py': [7371, '21ecceb26b4a43511b9341054a24fa310dcfbc59c7e47fd59b95677762f9bdf4'], 'tools/hia_proof_constructor_successor.py': [9412, '5bb55afc2ef59c83a3c3ecd9d3215e628fa04cd5d456375a3ac54e5f05ca016a'], 'tests/hia_common_operator_predecessor_controls.py': [3119, 'a7c39577da204179392e3b36539cca6d5917287d6926cb1b2bbcf9fac0c832a6']}
PROOF_SOURCES = (SELF, PROOF.SELF, PROOF.METADATA, PROOF.OLD_METADATA, PROOF.RECIPE)
require = BRIDGE.require

def pin(raw):
    require(type(raw) is bytes, 'complete immutable release-selection bytes required')
    return len(raw), sha256(raw).hexdigest()

def _checked_module(module, read=None):
    """Check complete immutable source and every defined runtime function."""
    require(type(module) is ModuleType and sys.modules.get(module.__name__) is module,
            'retained release module identity differs')
    path = Path(module.__file__).resolve(strict=True)
    name = path.relative_to(ROOT).as_posix()
    require(path == ROOT / name and name in PINNED,
            'retained release source is outside the explicit domain')
    raw = path.read_bytes() if read is None else read(name)
    require(pin(raw) == tuple(PINNED[name]), 'complete retained release source differs: ' + name)
    if hasattr(module, 'EXECUTED_SOURCE'):
        require(module.EXECUTED_SOURCE == raw, 'retained release executing bytes differ: ' + name)
    tree = ast.parse(raw)
    functions = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    names = {node.name for node in functions}
    require(len(names) == len(functions), 'retained release function names are not unique')
    compiled = compile(raw, str(path), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
    expected = {value.co_name: value for value in compiled.co_consts
                if type(value) is CodeType and value.co_name in names}
    require(set(expected) == names, 'retained release code inventory differs')
    for name in names:
        function = vars(module).get(name)
        require(type(function) is FunctionType and function.__globals__ is vars(module)
                and LOADED._code_shape(function.__code__) == LOADED._code_shape(expected[name]),
                'retained release function differs from complete source: ' + name)
    return raw, functions

def _view(module, overrides=None):
    """Compile complete unchanged function bodies under explicit private names."""
    raw, functions = _checked_module(module)
    overrides = {} if overrides is None else dict(overrides)
    namespace = dict(vars(module), **overrides)
    retained = [deepcopy(node) for node in functions if node.name not in overrides]
    tree = ast.Module(body=retained, type_ignores=[])
    exec(compile(ast.fix_missing_locations(tree), '<native-final-release-private-' + module.__name__ + '>',
                 'exec'), namespace)
    # Partial-module compilation can choose different LOAD_GLOBAL encodings.
    # Preserve the exact complete-module code objects as well as every AST
    # statement, while the newly created functions retain their private globals.
    complete = compile(raw, str(Path(module.__file__).resolve()), 'exec',
                       dont_inherit=True, optimize=sys.flags.optimize)
    names = {node.name for node in retained}
    code = {value.co_name: value for value in complete.co_consts
            if type(value) is CodeType and value.co_name in names}
    require(set(code) == names, 'complete private release code inventory differs')
    for name in names:
        namespace[name].__code__ = code[name]
        require(namespace[name].__globals__ is namespace
                and LOADED._code_shape(namespace[name].__code__) ==
                    LOADED._code_shape(getattr(module, name).__code__),
                'complete original release code object differs: ' + name)
    require(ast.dump(tree, include_attributes=False) == ast.dump(
        ast.Module(body=[node for node in functions if node.name not in overrides], type_ignores=[]),
        include_attributes=False), 'complete retained release function AST differs')
    return SimpleNamespace(**namespace)

class ProofReader:
    """Physical current capture plus a separately named historical read scope."""
    def __init__(self, root=ROOT, read=None):
        self.root = Path(root).resolve(strict=True)
        require(self.root == ROOT, 'current proof selection requires its actual executing checkout')
        self.physical = Capture(self.root)
        self.take = (lambda name: (self.root / name).read_bytes()) if read is None else read
        actual = {name: self.physical.read(name) for name in PROOF_SOURCES}
        require(actual[SELF] == EXECUTED_SOURCE,
                'current proof selection differs from its executing source')
        require(all(self.take(name) == raw for name, raw in actual.items()),
                'proof selection callback differs from actual physical bytes')
        _checked_module(PROOF, self.physical.read)
        self.current = actual[PROOF.RECIPE]
        require(PROOF.pin(self.current) == PROOF.CONSTANTS['graph_after'],
                'current physical proof graph is not the explicit 943-node successor')
        self.previous = PROOF.predecessor(self.current, self.physical.read)
        require(PROOF.pin(self.previous) == PROOF.CONSTANTS['graph_before']
                and PROOF.forward(self.previous, self.physical.read) == self.current,
                'complete proof predecessor and forward replay differ')
        self.namespace = HISTORY._namespace(PROOF)
        self.verify()

    def verify(self):
        HISTORY._verify_namespace(PROOF, self.namespace)
        self.physical.verify()

    def read(self, name):
        # The caller always captures the actual file, even when a historical
        # comparison receives its separately verified whole predecessor.
        actual = self.take(name)
        if name == PROOF.RECIPE:
            require(actual == self.current, 'physical current proof bytes changed')
            self.verify()
            return self.previous
        return actual

def historical_reader(read, *, root=ROOT):
    selected = ProofReader(root, read)
    def retained(name):
        result = selected.read(name)
        if name in PROOF_SOURCES:
            selected.verify()
        return result
    selected.verify()
    return retained

def bridge_view():
    _checked_module(BRIDGE)
    def load_profile(root=ROOT, *, read=None):
        selected = ProofReader(root, read)
        try:
            return BRIDGE.load_profile(root, read=selected.read)
        finally:
            selected.verify()

    def retained_reader(read, *, profile):
        selected = ProofReader(ROOT, read)
        original = BRIDGE.retained_reader(selected.read, profile=profile)
        def retained(name):
            result = original(name)
            if name in PROOF_SOURCES:
                selected.verify()
            return result
        selected.verify()
        return retained

    def retained_graph(raw, stage, *, profile):
        if stage == 'proof':
            selected = ProofReader(ROOT)
            try:
                require(raw == selected.current,
                        'release author did not provide the actual current proof graph')
                raw = selected.previous
            finally:
                selected.verify()
        return BRIDGE.retained_graph(raw, stage, profile=profile)

    def bind_graph(raw, stage, *, profile):
        result = BRIDGE.bind_graph(raw, stage, profile=profile)
        if stage == 'proof':
            selected = ProofReader(ROOT)
            try:
                require(result == selected.previous,
                        'retained release author did not reproduce the complete old proof graph')
                result = PROOF.forward(result, selected.physical.read)
                require(result == selected.current,
                        'release author did not reproduce the complete current proof graph')
            finally:
                selected.verify()
        return result
    return _view(BRIDGE, dict(load_profile=load_profile, retained_reader=retained_reader,
        retained_graph=retained_graph, bind_graph=bind_graph))

def binding_view(selected_bridge=None):
    selected_bridge = bridge_view() if selected_bridge is None else selected_bridge
    return _view(BINDING, {'bridge': selected_bridge})

def native_bridge_view():
    selected_bridge = bridge_view()
    return _view(NATIVE, {'bridge': selected_bridge,
                         'binding': binding_view(selected_bridge)})

def command_edits():
    return (
      ('module("u64-release-bindings", "tools.hia_background_bridge_prepare", ["--root", str(source), "--write"])',
       'module("u64-release-bindings", "' + MODULE + '", ["--root", str(source), "--write"])'),
      ('module("u64-release-bindings-check", "tools.hia_background_bridge_prepare", ["--root", str(source)])',
       'module("u64-release-bindings-check", "' + MODULE + '", ["--root", str(source)])'),
      ('module("u64-data-binding-controls", "tests.hia_common_operator_predecessor_controls", ["--suite", "borrowed"])',
       'module("u64-data-binding-controls", "' + MODULE + '", ["--suite", "borrowed"])'),
    )

def command_successor(original):
    selected = deepcopy(original)
    edits = [(ast.parse(before).body, ast.parse(after).body) for before, after in command_edits()]
    for before, after in edits:
        BINDING.previous.replace(selected, before, after)
    restored = deepcopy(selected)
    for before, after in reversed(edits):
        BINDING.previous.replace(restored, after, before)
    require(BINDING.previous.dump(restored) == BINDING.previous.dump(original),
            'complete original native producer command inverse differs')
    return selected

def common_native_view():
    native = native_bridge_view()
    typed = _view(TYPED, {'bridge': native})
    overrides = dict(previous=typed, bridge=native,
        capture_generation=native.capture_retained_generation,
        unchanged_generation=native.unchanged_retained_generation,
        capture_bridge=native.capture_selection, unchanged_bridge=native.unchanged)
    base = _view(COMMON, overrides)
    def select_main(raw):
        return command_successor(base.select_main(raw))
    return _view(COMMON, dict(overrides, select_main=select_main))

def bridge_derivation_view():
    native = native_bridge_view()
    generation_native = _view(GENERATION_NATIVE, {
        'capture_selection': native.capture_retained_generation,
        'unchanged': native.unchanged_retained_generation})
    generation = _view(GENERATION, {'preparation': generation_native})
    controls = _view(CONTROLS, {'bridge': native.bridge, 'generation': generation})
    return _view(DERIVATION, {'preparation': native, 'controls': controls,
                              'generation': generation})

def _namespace_snapshot():
    modules = (BRIDGE, BINDING, NATIVE, TYPED, COMMON, DERIVATION,
               CONTROLS, GENERATION, GENERATION_NATIVE, PROOF, BORROWED)
    rows = []
    for module in modules:
        _checked_module(module)
        rows.append((module, HISTORY._namespace(module)))
    return rows

def _verify_namespaces(rows):
    for module, before in rows:
        require(sys.modules.get(module.__name__) is module,
                'retained release module was replaced')
        HISTORY._verify_namespace(module, before)

def prepare(root=ROOT, *, write=False):
    root = Path(root).resolve(strict=True)
    selected = ProofReader(root)
    namespaces = _namespace_snapshot()
    try:
        result = binding_view().prepare(root, write=write)
        require(result['retained_preparation']['retained_graphs_replayed'] == 14
                and result['complete_original_function_inverse_verified'] is True
                and result['physical_capture_rewritten'] is False,
                'complete original release author result differs')
        require((root / PROOF.RECIPE).read_bytes() == selected.current,
                'current proof graph changed during release preparation')
        return dict(result, native_final_proof_selection={
            'actual_current': PROOF.pin(selected.current),
            'historical_predecessor': PROOF.pin(selected.previous),
            'complete_inverse_and_forward_verified': True,
            'original_bridge_evidence_checks_preserved': True,
            'physical_capture_rewritten': False,
            'historical_graph_written_to_current_source': False,
            'original_semantic_groups_status': 'historical-not-transferred',
            'native_execution_claimed': False,
            'whole_cold_qualified': False, 'whole_native_delivery_qualified': False})
    finally:
        selected.verify()
        _verify_namespaces(namespaces)

def run_borrowed(root=ROOT, *, suite='borrowed'):
    require(suite == 'borrowed', 'only the complete original eight-method borrowed suite is selected')
    root = Path(root).resolve(strict=True)
    selected = ProofReader(root)
    namespaces = _namespace_snapshot()
    try:
        with tempfile.TemporaryDirectory(prefix='hia-final-proof-predecessor-') as directory:
            fixture = Path(directory) / 'source'
            shutil.copytree(root, fixture, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))
            target = fixture / PROOF.RECIPE
            require(target.read_bytes() == selected.current,
                    'copied current proof graph differs from physical source')
            target.write_bytes(selected.previous)
            target.chmod(0o644)
            output = Path(directory) / 'original-borrowed-result.json'
            code = (
                'from pathlib import Path;import sys,json;'
                'sys.path.insert(0,sys.argv[1]);'
                'from tests import hia_common_operator_predecessor_controls as original;'
                'result=original.run(suite="borrowed");'
                'Path(sys.argv[2]).write_text(json.dumps(result,sort_keys=True)+"\\n")')
            # The complete original controls run from their separately named
            # fixture; their own physical ROOT and every original assertion
            # remain intact. The original outer producer owns the same deadline.
            subprocess.run([sys.executable, '-I', '-B', '-c', code,
                            str(fixture), str(output)], check=True, cwd=fixture)
            result = json.loads(output.read_bytes())
            require(result['tests'] == 8
                    and all(result[name] == 0 for name in ('failures', 'errors', 'skips')),
                    'complete original borrowed assertion inventory differs')
        return dict(result, native_final_proof_fixture={
            'path': PROOF.RECIPE, 'actual_current': PROOF.pin(selected.current),
            'historical_predecessor': PROOF.pin(selected.previous)},
            current_physical_capture_rewritten=False,
            original_semantic_groups_status='historical-not-transferred',
            native_execution_claimed=False, whole_cold_qualified=False,
            whole_native_delivery_qualified=False)
    finally:
        selected.verify()
        _verify_namespaces(namespaces)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--suite', choices=('borrowed',))
    args = parser.parse_args()
    require(not (args.write and args.suite), 'historical controls never write current sources')
    result = run_borrowed(args.root, suite=args.suite) if args.suite else prepare(args.root, write=args.write)
    print(json.dumps(result, sort_keys=True), flush=True)

if __name__ == '__main__':
    main()
