"""Prepare the explicit 1884-source, 37-stage native workspace successor.

The complete original preparation, Worker and catalog functions remain pinned.
Only named author selection and idempotent catalog serialization are changed;
each selection proves its complete AST inverse before execution. The existing
v99 relation supplies the unchanged 89-source/99-input/8-output NDU author.
Preparation does not confer cold, installation or release acceptance.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import CodeType, FunctionType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from hepta import hia_loaded_source as loaded
from tools import generate_hia_native_worker_sources as worker
from tools import generate_hia_release_extension_catalog as catalog
from tools import generate_hia_common_source_phase_plans as phases
from tools import hia_common_operator_successor as common
from tools import hia_current_constructor_consumers as constructor
from tools import hia_current_native_prepare as statement
from tools import hia_native_cold_prepare as retained
from tools import hia_native_package_cli_history as custody
from tools import hia_native_package_development_successor as catalogs
from tools import hia_native_release_dependencies as dependencies
from tools import hia_front_word_c2_service_profile as service

SELF = 'tools/hia_scalar_workspace_native_prepare.py'
TEST = 'tests/test_hia_scalar_workspace_native_prepare.py'
MODULE = 'tools.hia_scalar_workspace_native_prepare'
PROFILE = 'native-scalar-workspace-1884-stage37-v1'
RECORD = 'scalar_workspace_source_successor'
SCHEMA = 'hepta.hia.scalar-workspace-native-preparation-selection.v1'
EXECUTED_SOURCE = Path(__file__).read_bytes()
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
COLD = 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
TABLE = 'examples/hia_bootstrap/release_stage_sources.tsv'
CATALOG_PROFILE = 'current-native-scalar-workspace-thirty-seven'
PINS = {
    'prepare': (13516, '51de10c4b71bbab74172d114a74126d1cb3e1c7404c3f75a88395d31d962a531'),
    'worker': (2942, '84f447570a52b8784fd676c251e8c869c547f5f4f378f0acd19048d028ada81e'),
    'catalog': (13388, 'b740bbc7431409cf4a4e572cb7a936efe7bbc947a1de4ab51801bb4133a07ca3'),
    'constructor': (20271, 'e5194cc1204f03cf0e1b592ceca5a9ebfd67333c2069d54044d5e9d3fe22236f'),
    'statement': (5767, 'dbf04278c89488583a62b21ad1f845a8294474c0fbbf4ba7cc311712a434852a'),
    'custody': (14368, '37a6a651124b2ab928160f010ff8b2e97fa9b55bdca4e0517eb185c7773b1e4b'),
    'dependencies': (14361, '35a3f2bd0efe29f9dbce70dc7a98bbe2fb77001647c96bab7c7fc27f5ae43451'),
    'common': (7847, 'f724e20023fb7105399c1c1679e144f2158de3d57aa10c7c137f68da99efa7fd'),
    'operator': (2596, '4af43e56be5d86a8188653e840bc52bd01ffcfba7b0748e2e928b35f3380385d'),
    'borrowed': (17233, '51a87b38247b76b2ce940a1fa481b68645107193e8ca7ed199fe5077dc7b3eba'),
    'phases': (3351, 'a1f69eec5bb7afe9c5f816f3b9f50bbe8fe96d3f08bf0f61833dbe59ee5b7632'),
    'construction': (11270, 'ea06cb90918e7301f126a71a5cbadf5633994060b59258d58a5a374780fd71ee'),
    'service': (5679, '5fe851e4d62c8821f4310f7c21edaa7a31ef4e9291108130c0f89acbb4780093'),
}
MODULES = {'prepare': retained, 'worker': worker, 'catalog': catalog,
           'constructor': constructor, 'statement': statement, 'custody': custody,
           'dependencies': dependencies, 'common': common,
           'operator': common.operator, 'borrowed': common.operator.retained,
           'phases': phases, 'construction': service.prior, 'service': service}
CATALOG_PINS = {
    AUTHORITY: (113215, '5f833aaae7811d6323b635087f01e0099106e0397a415b7f4f677064b37dc772'),
    COLD: (113193, '7f128395204cb160c850e893853e1449a81e51675055841d6af98ef890fab0fe'),
    TABLE: (123452, '31b9b3c00bb9128800e9387d79f176f1d013c19daa4c69d35533d2274b37bfa3'),
}
NDU_POLICY_PIN = (274659, '2131e6717fd212059e1d633a975c72ebecde7dc4f0e0b63a453c863323156fd8')
CONSTRUCTION_PLANS = {
    '00-semantic-roots.hiacases': (66823, '1a1cc686601b1a0b0e45b23132db597a2aa1df6d23aa112ee96729543d5b67d7'),
    '01-orchestration.hiacases': (67084, '69e5657e6c323b4c0f1dc954e408b74fff6f706e8a409096fa969c5e07b0addd'),
    '02-native-tools.hiacases': (73133, '9a3eb3425132bf0cd87dfd522ca82d5649dc2da087aee8db2953050e3c9f66f5'),
    '03-complete-vms.hiacases': (53313, '25409273ddf77f81e59020187f0e22b5c681af95ce1123a3f8d4858fc85420a9'),
    '04-inventories-0.hiacases': (17563, '381fcd9e2e342a5ccde0c6fa9ef6076e85337dc43e03648e0f0f826704155fc2'),
    '05-inventories-1.hiacases': (17563, '02f59fd8facd82f6118c4bccc7941c6c8115ff3a60b53623b1f73f612d1ef504'),
    '06-descriptor-and-entries.hiacases': (8329, '7cc13f52e754bdaa6c233a06b5cfd22df2846ceb46840386f51f22baf422fca4'),
}


def require(condition, message):
    if not condition:
        raise ValueError('native scalar workspace preparation: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return len(raw), sha256(raw).hexdigest()


def _original(role, capture=None):
    require(role in MODULES, 'explicit complete original author required')
    module = MODULES[role]
    path = Path(module.__file__).resolve(strict=True)
    name = path.relative_to(ROOT).as_posix()
    raw = path.read_bytes() if capture is None else capture.take(name)
    require(path == ROOT / name and pin(raw) == PINS[role],
            'complete original author differs: ' + role)
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing workspace preparation differs')
    compiled = compile(raw, str(path), 'exec', dont_inherit=True,
                       optimize=sys.flags.optimize)
    codes = {value.co_name: value for value in compiled.co_consts if type(value) is CodeType}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.FunctionDef):
            function = vars(module).get(node.name)
            if node.decorator_list:
                require(len(node.decorator_list) == 1
                        and isinstance(node.decorator_list[0], ast.Name)
                        and node.decorator_list[0].id == 'contextmanager'
                        and type(function) is FunctionType,
                        'undeclared original function decorator: ' + role + ':' + node.name)
                wrapped = getattr(function, '__wrapped__', None)
                template = contextmanager(lambda: None)
                require(loaded._code_shape(function.__code__) == loaded._code_shape(template.__code__)
                        and function.__closure__ is not None and len(function.__closure__) == 1
                        and function.__closure__[0].cell_contents is wrapped,
                        'complete original contextmanager wrapper differs')
                function = wrapped
            require(type(function) is FunctionType and function.__globals__ is vars(module)
                    and loaded._code_shape(function.__code__) == loaded._code_shape(codes[node.name]),
                    'loaded complete original function differs: ' + role + ':' + node.name)
        elif isinstance(node, ast.ClassDef):
            actual = vars(module).get(node.name)
            require(type(actual) is type, 'complete original class differs: ' + node.name)
            methods = {value.co_name: value for value in codes[node.name].co_consts
                       if type(value) is CodeType}
            for method in node.body:
                if isinstance(method, ast.FunctionDef):
                    function = vars(actual).get(method.name)
                    if isinstance(function, (staticmethod, classmethod)):
                        function = function.__func__
                    require(type(function) is FunctionType and function.__globals__ is vars(module)
                            and loaded._code_shape(function.__code__)
                                == loaded._code_shape(methods[method.name]),
                            'complete original method differs: ' + node.name + ':' + method.name)
    return module, raw


def _program(role, edits, raw=None):
    _, original_raw = _original(role)
    if raw is not None:
        require(type(raw) is bytes and raw == original_raw,
                'selected original source is not the complete pinned file')
    functions = [node for node in ast.parse(original_raw).body
                 if isinstance(node, ast.FunctionDef) and node.name == 'main']
    require(len(functions) == 1, 'complete original main inventory differs')
    original = ast.Module(body=functions, type_ignores=[])
    selected = deepcopy(original)
    parsed = [(ast.parse(before).body, ast.parse(after).body, count)
              for before, after, count in edits]
    _original('statement')
    for before, after, count in parsed:
        statement._replace_statements(selected, before, after, count)
    restored = deepcopy(selected)
    for before, after, count in reversed(parsed):
        statement._replace_statements(restored, after, before, count)
    require(ast.dump(restored, include_attributes=False)
            == ast.dump(original, include_attributes=False),
            'complete original main AST inverse differs: ' + role)
    return selected


WORKER_EDITS = ((
    'command = [sys.executable, "-m", module]',
    'command = [sys.executable, "-m", module]\n'
    'if module == "tools.generate_hia_release_extension_catalog":\n'
    '    command = [sys.executable, "-m", "' + MODULE + '", "--catalog"]\n'
    'elif module == "tools.generate_hia_ndu_package_members":\n'
    '    command = [sys.executable, "-m", "' + MODULE + '", "--ndu"]', 1),)
CATALOG_EDITS = ((
    'path.write_bytes(raw)',
    'if path.read_bytes() != raw:\n    path.write_bytes(raw)', 1),)
PREPARATION_EDITS = (
    ('args = parser.parse_args()',
     'parser.add_argument("--native-source-profile", choices=("' + PROFILE + '",), required=True)\n'
     'args = parser.parse_args()', 1),
    ('sys.path.insert(0, str(source))',
     'sys.path.insert(0, str(source))\n'
     'selection = _capture_selection(source)\n'
     'report["' + RECORD + '"] = selection.record()', 1),
    ('from tools.generate_hia_cold_toolchain_build import generate, encode_metadata, phase_sources, AUTHORITY, RECIPE, POST_RECIPE, BUNDLE_RECIPE',
     'from tools.generate_hia_cold_toolchain_build import encode_metadata, phase_sources, AUTHORITY, RECIPE, POST_RECIPE, BUNDLE_RECIPE\n'
     'from tools.hia_scalar_workspace_native_prepare import generate', 1),
    ('module("source-qualification-phases", "tools.generate_hia_cold_source_phase_plans", ["--source", str(source)])',
     'module("source-qualification-phases", "tools.generate_hia_common_source_phase_plans", ["--source", str(source)])', 1),
    ('module("source-qualification-phases-check", "tools.generate_hia_cold_source_phase_plans", ["--source", str(source), "--check"])',
     'module("source-qualification-phases-check", "tools.generate_hia_common_source_phase_plans", ["--source", str(source), "--check"])', 1),
    ('module("worker-native-authority", "tools.generate_hia_native_worker_sources", '
     '["--native-source-authority", str(authority_path)])',
     'module("worker-native-authority", "' + MODULE + '", '
     '["--worker", "--native-source-authority", str(authority_path)])', 1),
    ('module("worker-native-authority-check", "tools.generate_hia_native_worker_sources", '
     '["--native-source-authority", str(authority_path), "--check"])',
     'module("worker-native-authority-check", "' + MODULE + '", '
     '["--worker", "--native-source-authority", str(authority_path), "--check"])', 1),
    ('write_json(source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json", source_files)',
     '_write_cold_catalog(source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json", source_files)', 1),
    ('assert authority_path.read_bytes() == authority_raw and metadata_path.read_bytes() == metadata_raw',
     'assert authority_path.read_bytes() == authority_raw and metadata_path.read_bytes() == metadata_raw\n'
     '_unchanged_selection(selection)', 1),
)


def selected_main(raw=None):
    return _program('prepare', PREPARATION_EDITS, raw)


def author_function(role):
    require(role in ('worker', 'catalog'), 'explicit Worker or catalog author required')
    module, raw = _original(role)
    selected = _program(role, WORKER_EDITS if role == 'worker' else CATALOG_EDITS)
    namespace = dict(vars(module))
    exec(compile(ast.fix_missing_locations(selected),
                 '<scalar-workspace-complete-' + role + '-author>', 'exec'), namespace)
    require(Path(module.__file__).read_bytes() == raw,
            'complete original author changed during selection')
    return namespace['main']


def _source_files(raw):
    declarations = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    declarations.setdefault(target.id, []).append(node.value)
    def resolve(name, active=()):
        values = declarations.get(name, ())
        require(name not in active and len(values) == 1 and isinstance(values[0], ast.Tuple),
                'source registration requires one acyclic literal tuple: ' + name)
        result = []
        for node in values[0].elts:
            if isinstance(node, ast.Constant) and type(node.value) is str:
                result.append(node.value)
            else:
                require(isinstance(node, ast.Starred) and isinstance(node.value, ast.Name),
                        'source registration permits only exact named literal tuples')
                result.extend(resolve(node.value.id, (*active, name)))
        return tuple(result)
    return resolve('SOURCE_FILES')


def _checked_catalogs(capture):
    import json
    raw = {name: capture.take(name) for name in CATALOG_PINS}
    require(all(pin(raw[name]) == expected for name, expected in CATALOG_PINS.items()),
            'complete 1884-source/37-stage endpoint differs')
    for name in (AUTHORITY, COLD):
        catalogs.catalog_predecessor(raw[name], cold=name == COLD)
    catalogs.checked_catalog_additions(capture.take)
    paths = json.loads(raw[AUTHORITY], object_pairs_hook=catalogs.pairs)['paths']
    cold = json.loads(raw[COLD], object_pairs_hook=catalogs.pairs)['files']
    require(len(paths) == 1884 and len(cold) == 1883
            and cold == [name for name in paths if name != CONTRACT],
            'complete authority and cold domains differ')
    source_files = _source_files(capture.take('tools/hia_selfhost_contract.py'))
    manifest = capture.take('MANIFEST.in')
    catalogs.checked_scalar_membership(paths, cold, manifest, source_files)
    lines = manifest.decode('utf-8').splitlines()
    require(all(source_files.count(name) == 1 and lines.count('include ' + name) == 1
                for name in (SELF, TEST)), 'preparation support is not registered exactly once')
    replay, report = catalog.generated_table(ROOT, source_table=raw[TABLE])
    require(replay == raw[TABLE] and report['catalog_profile'] == CATALOG_PROFILE
            and report['stages'] == 37 and report['publications'] == 153
            and tuple(report['registered_dags']) == catalog.NATIVE_SCALAR_WORKSPACE_DAGS
            and report['extension_stages']['scalar_workspace'] == 37,
            'complete current release catalog replay differs')
    relation = constructor.source_profile(capture.take)
    table_lines = raw[TABLE].splitlines(keepends=True)
    require(table_lines[0] == b'stage\t37\t153\n', 'complete current stage header differs')
    prior = b'stage\t36\t152\n' + b''.join(line for line in table_lines[1:]
                                            if line.split(b'\t')[1] != b'37')
    require(catalogs.pin(prior) == relation['relations'][TABLE]['after'],
            'complete 36-stage constructor predecessor differs')
    release = dependencies.release_dependencies(ROOT)
    require(set(release['required_sources']) <= set(paths)
            and set(catalogs.SCALAR_NATIVE_INPUT_PINS) <= set(release['required_sources']),
            'actual release dependency closure omits registered workspace sources')
    dependencies.check_source_files(ROOT, release['required_sources'])
    return dict(report, native_source_count=len(paths), native_cold_source_count=len(cold),
                release_source_count=len(release['required_sources']),
                retained_constructor_table=catalogs.pin(prior))


def compose_authority(raw):
    """Select only the current complete catalog; never rewrite an old profile."""
    require(pin(raw) == CATALOG_PINS[AUTHORITY], 'complete current authority required')
    catalogs.catalog_predecessor(raw, cold=False)
    return raw


def _checked_common_authors(capture):
    rows = {name: (capture.take(name), None) for name in common.SOURCES}
    # Every complete original author check and metadata inverse remains the
    # same. Only the explicitly named native authority comparison is selected.
    selected_typed = SimpleNamespace(**dict(vars(common.typed),
                                           inverse_authority=compose_authority))
    check = service.retained_function(common, '_checked_authors', PINS['common'],
                                      {'typed': selected_typed})
    check(rows)
    phase_raw = capture.take('tools/generate_hia_cold_source_phase_plans.py')
    phases.generation_program(phase_raw)
    return common.metadata_predecessor(rows[common.METADATA][0])


def graph(root=ROOT, *, entry=True):
    selection = capture_selection(root)
    try:
        build = common._graph_scope()['graph'](root, entry=entry)
        require(len(build.stages) == 7 and all(len(stage.bindings) <= 64 for stage in build.stages),
                'original COMMON construction topology or import limits differ')
        if entry:
            expected = {f'{stage.index:02d}-{stage.name}.hiacases': pin(stage.p.pack())
                        for stage in build.stages}
            require(expected == CONSTRUCTION_PLANS,
                    'complete COMMON/borrowed-u64 construction plans differ')
        return build
    finally:
        selection.verify()


def construction_function():
    _original('construction')
    _original('service')
    return service.retained_function(service.prior, 'generate', service.PRIOR_PROFILE_PIN,
        {'compose_authority': compose_authority, 'PROFILE': PROFILE, 'graph': graph})


def generate(root=ROOT, entry=True):
    selection = capture_selection(root)
    try:
        result = construction_function()(root, entry=entry)
        require(len(result['stages']) == 7 and result['maximum_stage_imports'] <= 64,
                'complete original construction result differs')
        return result
    finally:
        selection.verify()


class Selection:
    """Physical custody for current selection, separate from derived files."""

    def __init__(self, root=ROOT):
        require(Path(root).absolute() == ROOT == Path(root).resolve(strict=True),
                'preparation requires its actual executing checkout')
        _original('custody')
        self.capture = custody._Capture(ROOT)
        require(self.capture.take(SELF) == EXECUTED_SOURCE,
                'selected entry source differs from executing bytes')
        self.capture.take(TEST)
        for role in MODULES:
            _original(role, self.capture)
        for module in (catalogs, loaded, custody.history):
            name = Path(module.__file__).resolve(strict=True).relative_to(ROOT).as_posix()
            self.capture.take(name)
        self.catalog = _checked_catalogs(self.capture)
        self.retained_metadata = _checked_common_authors(self.capture)
        metadata = constructor.metadata(self.capture.take)
        require(self.capture.take(constructor.METADATA) == metadata
                and json.loads(metadata)['rank_contract'] == constructor.RANK_PIN,
                'complete current constructor declaration differs')
        policy = constructor.package_policy(self.capture.take, current=True)
        require(pin(policy) == NDU_POLICY_PIN
                and self.capture.take(constructor.ndu.PACKAGE_POLICY) == policy,
                'current NDU policy is not the complete retained-author replay')
        self.namespaces = [(module, custody._namespace(module))
                           for module in (*MODULES.values(), catalogs, loaded, custody.history)]
        self.verify()

    def verify(self):
        for module, original in self.namespaces:
            require(sys.modules.get(module.__name__) is module,
                    'preparation source module was replaced')
            custody._verify_namespace(module, original)
        self.capture.verify()

    def record(self):
        self.verify()
        sources = {path.relative_to(ROOT).as_posix():
                   {'bytes': len(value[0]), 'sha256': sha256(value[0]).hexdigest(),
                    'identity': list(value[1])}
                   for path, value in sorted(self.capture.files.items())}
        return {'schema': SCHEMA, 'profile': PROFILE, 'source_count': 1884,
                'cold_source_count': 1883, 'release': self.catalog,
                'ndu_profile': constructor.PROFILE, 'ndu_sources': 89,
                'ndu_inputs': 99, 'ndu_outputs': 8,
                'construction_factory': 'tools.hia_common_operator_successor._graph_scope()[graph]',
                'construction_plans': {name: dict(zip(('bytes', 'sha256'), value))
                                       for name, value in CONSTRUCTION_PLANS.items()},
                'complete_retained_metadata': dict(zip(('bytes', 'sha256'), pin(self.retained_metadata))),
                'phase_author': 'tools.generate_hia_common_source_phase_plans',
                'selection_sources': sources, 'original_main_ast_inverse': True,
                'historical_qualification_transferred': False,
                'native_execution_claimed': False, 'whole_cold_qualified': False,
                'whole_native_delivery_qualified': False}


def capture_selection(root=ROOT):
    return Selection(root)


def unchanged_selection(selection):
    require(type(selection) is Selection, 'actual physical selection owner required')
    selection.verify()


def write_cold_catalog(path, value):
    require(Path(path) == ROOT / COLD, 'current cold catalog path differs')
    raw = catalogs.canonical(value)
    require(pin(raw) == CATALOG_PINS[COLD], 'complete current cold catalog differs')
    catalogs.catalog_predecessor(raw, cold=True)
    if path.read_bytes() != raw:
        path.write_bytes(raw)


def ndu_main():
    parser = argparse.ArgumentParser(description='Regenerate the exact current v99 NDU package policy.')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    _original('constructor')
    _original('custody')
    capture = custody._Capture(ROOT)
    capture.take(SELF)
    constructor.source_profile(capture.take)
    metadata = constructor.metadata(capture.take)
    require(capture.take(constructor.METADATA) == metadata,
            'current constructor metadata differs from its complete relation')
    raw = constructor.package_policy(capture.take, current=True)
    require(pin(raw) == NDU_POLICY_PIN, 'complete current NDU package policy differs')
    path = ROOT / constructor.ndu.PACKAGE_POLICY
    if args.check:
        require(path.read_bytes() == raw, 'generated current NDU package policy differs')
    elif path.read_bytes() != raw:
        path.write_bytes(raw)
    capture.verify()
    print(constructor.ndu.PACKAGE_POLICY, len(raw), sha256(raw).hexdigest())


def preparation_function():
    _, raw = _original('prepare')
    namespace = dict(vars(retained), _capture_selection=capture_selection,
                     _unchanged_selection=unchanged_selection,
                     _write_cold_catalog=write_cold_catalog)
    exec(compile(ast.fix_missing_locations(selected_main(raw)),
                 '<scalar-workspace-complete-native-preparation>', 'exec'), namespace)
    return namespace['main']


def main():
    if sys.argv[1:2] in (['--worker'], ['--catalog'], ['--ndu']):
        arguments = sys.argv
        selected = arguments[1]
        sys.argv = [arguments[0], *arguments[2:]]
        try:
            return ndu_main() if selected == '--ndu' else author_function(selected[2:])()
        finally:
            sys.argv = arguments
    return preparation_function()()


if __name__ == '__main__':
    main()
