"""Run the complete retained CLI controls on explicitly selected current inputs.

The original readers, tests, fixture bytes, deadlines and assertions stay on
disk. Every AST selection has a whole-module inverse, while PlatformHistory
 binds real current bytes and separately named complete predecessor inputs.
"""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import ModuleType
from contextlib import contextmanager
import sys

from tools import hia_cli_discovery_source_history as previous
from tools import hia_cli_assembly_source_history as assembly
from tools import hia_cli_discovery_platform_history as platform
from tools import generate_hia_cli_discovery_platform_history as relation_author

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_cli_discovery_platform_scope.py'
AUTHOR = 'tools/generate_hia_cli_discovery_platform_history.py'
EXECUTED_PATH = Path(__file__).resolve(strict=True)
EXECUTED_SOURCE = EXECUTED_PATH.read_bytes()
AUTHOR_SOURCE = Path(relation_author.__file__).read_bytes()
CURRENT_GENERATION = {
    'source_sha256': 'e1fbca7c394cbd310eb2c24d00083c4f05c1d6a39db82f99e8168828926a882d',
    'source_bytes': 351414,
    'counts': {'blocks': 255, 'functions': 41, 'max_ssa': 597, 'operations': 7950},
    'table_sha256': 'e6e744546ed3cec57df8cae8957678048adad6b322e208debf149af67e9eee75',
}
SCOPE = 'CURRENT_PLATFORM_METADATA_WITH_COMPLETE_RETAINED_CLI_CONTROLS'
CALLER_CURRENT = {'bytes': 18504, 'sha256': 'd592c7453e429858be8dcae5c3b6e04dc4572fc1942aadefa520d39e0306bf41'}


def require(value, message):
    if not value:
        raise ValueError(message)


def extend_capabilities(value):
    value = copy.deepcopy(value)
    build = value['build']
    require(build['auto_object'] == 'ordinary direct native object; no final-image validation claim'
            and build['available_backends'] == ['auto', 'native', 'selfhost']
            and 'aarch64_direct' not in build and 'hosted_arm64_scalar' not in build,
            'retained platform capability domain changed')
    build['auto_object'] = 'selfhost native object from bounded raw Core input; no direct-emitter fallback'
    build['available_backends'] += ['aarch64-direct', 'macos-arm64-scalar-object-hosted',
                                   'android-arm64-scalar-object-hosted']
    build['aarch64_direct'] = {'target': 'aarch64-unknown-linux-gnu', 'kind': 'object',
                             'self_hosted': False, 'native_execution_qualified': False}
    build['hosted_arm64_scalar'] = {
        'targets': ['arm64-apple-macos13', 'aarch64-linux-android'],
        'input': 'primitive v8; one block/function; u8/u32/u64 wrapping scalars',
        'max_parameters': 6, 'max_operations': 64, 'kind': 'object',
        'self_hosted': False, 'native_execution_qualified': False, 'mcp_producer_available': False}
    return value


def _open_platform(held):
    # Preserve the original descriptor callback refusal before constructing the
    # additional input domain. Old fixture validations already ran unchanged.
    for name in platform.PATHS:
        held.capture(name)
    require(held.capture(SELF) == EXECUTED_SOURCE
            and previous.read(EXECUTED_PATH)[0] == EXECUTED_SOURCE
            and held.capture(AUTHOR) == AUTHOR_SOURCE
            and Path(relation_author.__file__).read_bytes() == AUTHOR_SOURCE,
            'platform selected scope or relation author differs from executed bytes')
    selected = platform.PlatformHistory(held.root, take=held.take)
    for name in selected._fixed_rows:
        held.capture(name)
    require(previous.pin(held.capture(assembly.NATIVE_CAPTURE)) == CALLER_CURRENT,
            'platform current caller custody input differs')
    return selected


def _assembly_project(held, name, actual):
    selected = held._platform_history
    selected.verify()
    require(actual == selected.predecessor(name, domain='retained'),
            'platform assembly argument differs from its declared historical data')
    names = (name, assembly.SOURCE, assembly.ENGINE, assembly.DISCOVERY, assembly.FIXTURE)
    with tempfile.TemporaryDirectory(prefix='hia-cli-retained-assembly-input-') as directory:
        root = Path(directory)
        records = {}
        for path in names:
            raw = actual if path == name else held.capture(path)
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            target.chmod(0o644)
            records[path] = previous.read(target)
        result = assembly.project(root, name, actual)
        require(all(previous.read(root / path) == row for path, row in records.items()),
                'platform retained assembly physical view changed')
    selected.verify()
    return result


def _current_relation(held, name, prior):
    selected = held._platform_history
    require(prior == selected.predecessor(name, domain='original'),
            'platform selected complete original differs from composed historical relations')
    row = relation_author.relation(prior, selected.current[name])
    require(row['relation'] is not None, 'platform complete source successor unexpectedly became identical')
    result = platform.unpack(row['relation_zlib_base64'], row['relation'])
    require(platform.engine.history_inverse(held.capture(name), result, previous.pin(prior)) == prior,
            'platform complete actual-to-original source replay differs')
    return result


def _native_bridge(held):
    selected = held._platform_history
    selected.verify()
    raw = held.capture(assembly.NATIVE_SOURCE)
    require(raw == selected.current[assembly.NATIVE_SOURCE],
            'platform native bridge differs from physical current bytes')
    prior = selected.predecessor(assembly.NATIVE_SOURCE, domain='original')
    require(previous.pin(prior) == assembly.NATIVE_PREDECESSOR,
            'platform native bridge original endpoint differs')
    from tests import hia_current_caller_input_profile as custody
    capture = custody.Capture(held.root, take=held.take)
    for name in (assembly.NATIVE_SOURCE, assembly.SOURCE, assembly.ENGINE, assembly.NATIVE_CAPTURE):
        require(capture.read(name) == held.capture(name),
                'platform native custody differs from the physical current input')
    require(custody._EXECUTED_SOURCE == held.captured[assembly.NATIVE_CAPTURE]
            and custody._EXECUTED_PATH.read_bytes() == custody._EXECUTED_SOURCE,
            'platform current native custody reader differs from executed bytes')
    capture.verify()
    return prior, capture


def _platform_verify(held):
    # Keep the original SourceHistory lifetime: complete bytes/modes for CLI
    # sources, plus the original four inode-bound native custody inputs. The
    # additional platform reader supplied immutable data at initial admission;
    # its stricter standalone lifetime is not substituted for those old rules.
    selected = held._platform_history
    require((selected.fixture, selected.current, selected.base, selected.retained, selected.original)
            == selected._snapshot, 'platform retained relation or projected bytes changed')
    for name, (raw, mode, _) in selected._fixed_rows.items():
        require(held.capture(name) == raw and previous.read(held.root / name) == (raw, mode),
                'platform complete admitted source bytes or modes changed')
    require(held.capture(SELF) == EXECUTED_SOURCE
            and previous.read(EXECUTED_PATH)[0] == EXECUTED_SOURCE
            and held.capture(AUTHOR) == AUTHOR_SOURCE
            and Path(relation_author.__file__).read_bytes() == AUTHOR_SOURCE,
            'platform selected source or complete relation author changed')


def _prepared_vm_controls(held, controls):
    from tools.hia_cli_discovery_vm_preparation import select_controls
    return select_controls(held, controls)


def select_nodes(raw, edits):
    """Select exact statements/expressions and reverse the complete original AST."""
    original = ast.parse(raw)
    selected = copy.deepcopy(original)
    applied = []
    for before, after, expected in edits:
        old, new = ast.parse(before, mode='eval').body, ast.parse(after, mode='eval').body
        count = [0]
        class Select(ast.NodeTransformer):
            def generic_visit(self, node):
                if previous._ast(node) == previous._ast(old):
                    count[0] += 1
                    return copy.deepcopy(new)
                return super().generic_visit(node)
        selected = Select().visit(selected)
        require(count[0] == expected, 'platform source expression inventory differs: ' + before)
        applied.append((old, new, expected))
    restored = copy.deepcopy(selected)
    for old, new, expected in reversed(applied):
        count = [0]
        class Restore(ast.NodeTransformer):
            def generic_visit(self, node):
                if previous._ast(node) == previous._ast(new):
                    count[0] += 1
                    return copy.deepcopy(old)
                return super().generic_visit(node)
        restored = Restore().visit(restored)
        require(count[0] == expected, 'platform source expression inverse inventory differs')
    require(previous._ast(restored) == previous._ast(original),
            'platform complete source expression inverse differs')
    return ast.fix_missing_locations(selected), {
        'original_ast_sha256': sha256(previous._ast(original).encode()).hexdigest(),
        'selected_ast_sha256': sha256(previous._ast(selected).encode()).hexdigest(),
        'complete_inverse_identical': True, 'expression_selections': len(edits)}


HISTORY_EXPRESSIONS = (
    ("fixture['current_generation'] == CURRENT_GENERATION",
     "fixture['current_generation'] == _retained_generation", 1),
    ("fixture['scope'] == SCOPE", "fixture['scope'] == _retained_scope", 1),
    ("project(self.root, name, actual, take=lambda path: self.capture(path.relative_to(self.root).as_posix()))",
     "_assembly_project(self, name, actual)", 1),
    ("assembly.native_bridge_predecessor(self.root, self.capture(assembly.NATIVE_SOURCE), take=lambda path: self.capture(path.relative_to(self.root).as_posix()))",
     "_native_bridge(self)", 1),
)
HISTORY_STATEMENTS = (
    ('controls = self.controls()', 'controls = _prepared_vm_controls(self, self.controls())', 1),
    ("self._optional_successor_record = json.dumps(optional_successor, sort_keys=True, separators=(',', ':'))",
     "self._optional_successor_record = json.dumps(optional_successor, sort_keys=True, separators=(',', ':'))\n"
     "self._platform_history = _open_platform(self)", 1),
    ("actual = current", "actual = self._platform_history.predecessor(name, domain='retained')\ncurrent = actual", 1),
    ("self.relations[name] = relation", "self.relations[name] = _current_relation(self, name, prior)", 1),
    ("self._native_bridge_capture.verify()",
     "self._native_bridge_capture.verify()\n_platform_verify(self)", 1),
)


def history_module():
    raw = previous.read(ROOT / previous.SELF)[0]
    require(raw == previous._EXECUTED_SOURCE, 'platform historical reader execution differs')
    selected, expression_proof = select_nodes(raw, HISTORY_EXPRESSIONS)
    selected, statement_proof = previous.selected_ast(ast.unparse(selected), HISTORY_STATEMENTS)
    require(expression_proof['selected_ast_sha256'] == statement_proof['original_ast_sha256'],
            'platform complete history AST relations do not compose')
    namespace = {'__name__': 'tools._hia_cli_discovery_platform_selected_history',
                 '__package__': 'tools', '__file__': str(ROOT / previous.SELF),
                 '_retained_generation': copy.deepcopy(previous.CURRENT_GENERATION),
                 '_retained_scope': previous.SCOPE,
                 '_open_platform': _open_platform, '_assembly_project': _assembly_project,
                 '_current_relation': _current_relation, '_native_bridge': _native_bridge,
                 '_platform_verify': _platform_verify, '_prepared_vm_controls': _prepared_vm_controls}
    exec(compile(selected, namespace['__file__'], 'exec'), namespace)
    native_current_capabilities = namespace['current_capabilities']
    namespace['current_capabilities'] = lambda: extend_capabilities(native_current_capabilities())
    namespace['CURRENT_GENERATION'] = copy.deepcopy(CURRENT_GENERATION)
    namespace['SCOPE'] = SCOPE
    module = ModuleType(namespace['__name__'])
    module.__dict__.update(namespace)
    module.platform_scope_proof = {'expressions': expression_proof, 'statements': statement_proof,
                                   'qualification_transferred': False}
    return module


HISTORY = history_module()
SourceHistory = HISTORY.SourceHistory

SOURCE_TESTS = 'tests/test_hia_cli_discovery_source_successor.py'
SOURCE_TESTS_PIN = {'bytes': 44866, 'sha256': 'edc662c0cf0c172539629259f5fb12ce01118e01acfed3fddeac75081e923910'}
SOURCE_MODULE = 'tests.test_hia_cli_discovery_source_successor'
SOURCE_EXPRESSIONS = ((
    repr('fb882ab9abab50780fd72e6b93624ca76b6194375f2b8132eb7e8e6218689d6f'),
    repr('9854f2a70de8e534312eaf7d9f04e9eeeb5d14dd425657033254b5c386df65d2'), 1),)
SOURCE_STATEMENTS = (
    ('from tools import hia_cli_discovery_source_history as history', 'history = _selected_history', 1),
    ('current = (ROOT / history.WORD_AUTHOR).read_bytes()',
     "current = _HELD._platform_history.predecessor(history.WORD_AUTHOR, domain='retained')", 1),
    ('self.assertEqual(restored, prior)', '''self.assertEqual(restored['build'].pop('aarch64_direct'), {
    'target': 'aarch64-unknown-linux-gnu', 'kind': 'object',
    'self_hosted': False, 'native_execution_qualified': False})
self.assertEqual(restored['build'].pop('hosted_arm64_scalar'), {
    'targets': ['arm64-apple-macos13', 'aarch64-linux-android'],
    'input': 'primitive v8; one block/function; u8/u32/u64 wrapping scalars',
    'max_parameters': 6, 'max_operations': 64, 'kind': 'object',
    'self_hosted': False, 'native_execution_qualified': False, 'mcp_producer_available': False})
self.assertEqual(restored['build']['available_backends'], ['auto', 'native', 'selfhost',
    'aarch64-direct', 'macos-arm64-scalar-object-hosted', 'android-arm64-scalar-object-hosted'])
restored['build']['available_backends'] = ['auto', 'native', 'selfhost']
self.assertEqual(restored['build']['auto_object'],
    'selfhost native object from bounded raw Core input; no direct-emitter fallback')
restored['build']['auto_object'] = 'ordinary direct native object; no final-image validation claim'
self.assertEqual(restored, prior)''', 1),
)


def source_test_module():
    raw = previous.read(ROOT / SOURCE_TESTS)[0]
    require(previous.pin(raw) == SOURCE_TESTS_PIN, 'complete original CLI source test module differs')
    selected, expression_proof = select_nodes(raw, SOURCE_EXPRESSIONS)
    selected, statement_proof = previous.selected_ast(ast.unparse(selected), SOURCE_STATEMENTS)
    require(expression_proof['selected_ast_sha256'] == statement_proof['original_ast_sha256'],
            'platform complete source-test AST relations do not compose')
    module = ModuleType(SOURCE_MODULE)
    module.__file__ = str(ROOT / SOURCE_TESTS)
    module.__package__ = 'tests'
    module._selected_history = HISTORY
    exec(compile(selected, module.__file__, 'exec'), vars(module))
    require(module._HELD.capture(SOURCE_TESTS) == raw,
            'selected complete CLI source tests differ from their physical source')
    module.platform_test_input_proof = {'expressions': expression_proof, 'statements': statement_proof,
                                       'qualification_transferred': False}
    module._HELD.verify()
    return module


@contextmanager
def registered_source_tests():
    """Select the original complete module once, preserving its unittest IDs."""
    import tests
    leaf = SOURCE_MODULE.rsplit('.', 1)[1]
    require(SOURCE_MODULE not in sys.modules and not hasattr(tests, leaf),
            'platform source tests must select the complete original module once')
    module = source_test_module()
    sys.modules[SOURCE_MODULE] = module
    setattr(tests, leaf, module)
    try:
        yield module
    finally:
        require(sys.modules.get(SOURCE_MODULE) is module and getattr(tests, leaf, None) is module,
                'platform complete original source test selection changed')
        module._HELD.verify()
        if module._HELD._temporary is not None:
            module._HELD.close()
        del sys.modules[SOURCE_MODULE]
        delattr(tests, leaf)


def scope_report(held):
    held.verify()
    return {
        'schema': 'hepta.hia.cli-discovery-platform-test-input-scope.v1',
        'scope': SCOPE,
        'complete_current_relation': {'path': platform.FIXTURE, **platform.FIXTURE_PIN},
        'source_base_commit': platform.BASE_COMMIT,
        'product_input_commit': platform.PRODUCT_COMMIT,
        'reader_ast': copy.deepcopy(HISTORY.platform_scope_proof),
        'physical_custody': 'ORIGINAL_COMPLETE_BYTES_AND_MODES_WITH_FOUR_NATIVE_DESCRIPTOR_INPUTS',
        'current_hia_generation': copy.deepcopy(CURRENT_GENERATION),
        'historical_qualification_transferred': False,
        'explicit_vm_preparation': ({'complete_control_ast': held.vm_preparation_ast,
                                    **held.vm_preparation.report()}
                                   if hasattr(held, 'vm_preparation') else None),
    }

