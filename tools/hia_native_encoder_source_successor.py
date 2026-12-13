"""Bind the two HIA encoders without changing any retained source endpoint.

The current physical capture always holds current bytes. Complete byte
relations supply explicitly named predecessor data to the old catalog and
package comparisons. Their old pins and assertions remain unchanged. This
module grants no native, cold, installation or publication qualification.
"""
from __future__ import annotations

import ast
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from types import CodeType, FunctionType

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_native_encoder_source_successor.py'
ENTRY = 'tools/hia_native_encoder_profile.py'
TEST = 'tests/test_hia_native_encoder_profile.py'
PROFILE = 'tests/fixtures/hia_native_encoder_source_successor_v1.json'
PROFILE_PIN = {'bytes': 337576, 'sha256': '80a4890e781e0b52041e49e6e04b02e79e9d129818f335e79a8d341eef51b33a'}
SCHEMA = 'hepta.hia.native-encoder-source-successor.v1'
SCOPE = 'TWO_HIA_ENCODERS_WITH_COMPLETE_RETAINED_SOURCE_COMPARISONS'
BASE_HEAD = '067c17302ea5a4ef9e2520b21e6c939665908b09'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
COLD = 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
PREFIX = 'examples/hia_bootstrap/cold_sha256_alias_prefix.hepta'
REGISTRATIONS = ('MANIFEST.in', 'tools/hia_selfhost_contract.py')
CHANGED_ENCODERS = (
    'examples/hia_bootstrap/release_stage_scalar_workspace.hiastd',
    'examples/hia_bootstrap/scalar_workspace_pipeline_packer.hepta',
    'tests/test_hia_scalar_workspace_pipeline.py',
    'tools/generate_hia_cold_sha_alias.py',
    'tools/generate_hia_scalar_workspace_pipeline.py',
)
NEW_SOURCES = (
    'tools/generate_hia_cold_sha_alias_prefix.py',
    PREFIX,
    'tests/test_hia_cold_sha_alias_prefix.py',
    SELF, ENTRY, TEST, PROFILE,
)
RELATIONS = (*CHANGED_ENCODERS, AUTHORITY, COLD, *REGISTRATIONS)
PARENTS = {
    'tools/hia_scalar_workspace_native_prepare.py':
        (24754, 'afc04798cfa1c94619f77b4c7b55e5f459e843bbf1cb494bfbac351aee98abc0'),
    'tools/hia_native_package_development_successor.py':
        (33039, 'a4c52737f222413335c44472f0f1b7ec8b0bf87cb9fff18fe83b223a5d02b974'),
    'tools/export_hia_scalar_workspace_bootstrap.py':
        (9788, '7639b4ac2032c83ef64d8c628673d968df052235653aec44b5558785ffb05467'),
    'tools/bind_hia_scalar_workspace_delivery.py':
        (32077, '3827e3a5aa1153521b4ef5c94e3108055f984bd959536dd2870cbf1c54012058'),
    'tools/hia_audit_package_successor.py':
        (5844, 'cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10'),
}
BEFORE = {
    CHANGED_ENCODERS[0]: (19175, '31d24d8a4322179c6b338b73d39d2684e4714871c3a62d9182212f72cb594abd'),
    CHANGED_ENCODERS[1]: (30552, 'b9c2b39b460226a767d020bc04193652ad782baa7beae7bf251e5129905b52d0'),
    CHANGED_ENCODERS[2]: (50417, '7ffecca418cc5765461b7bc24fad7f857116ae1a97897ee31b696143d133df3b'),
    CHANGED_ENCODERS[3]: (24143, '0085cbb5a1145d31189dee899a249c7f4a806e2980dc6444a51a445348c189f5'),
    CHANGED_ENCODERS[4]: (7057, '6c529e3b84a3a3266d2a806862ae2b978cf5441d14d028df5dba0727e36be1d6'),
}
AFTER = {
    CHANGED_ENCODERS[0]: (19445, '36d9d0aaa09f6adf4caf03b627318ad25c291c60c0ac67a12f648ad546367bcf'),
    CHANGED_ENCODERS[1]: (70184, '62601eb87f9bd00a53c79dc4922b200d2a2a235e228cd062809af69253a46bee'),
    CHANGED_ENCODERS[2]: (63566, '7f398101c11b1cd5192017f889a57dae1e6c24dec6159b2909ac19da96760c1c'),
    CHANGED_ENCODERS[3]: (23490, 'c9c38cfe609f13e5b1c42fad9859132ad00e4eca7e653e52aa0833c49a699385'),
    CHANGED_ENCODERS[4]: (36021, '16058ac01a421ffe71e0c6abc9fd45af9a908dff7ab6f64594bd187b226a582a'),
}
ADDITION_PINS = {
    NEW_SOURCES[0]: (9569, '5dc9316e7bb0e8018cfef54990476fe5f6254814e038b00ff4fdfc6f47f3276f'),
    PREFIX: (25930, 'a75905614e9359fd61de115b69699a8da63a2a0cd9fe5cca916d53f971ae50d5'),
    NEW_SOURCES[2]: (11167, 'ed094a2837a97a3f1b5c734242ac4ac0b82c39c874c26f796a539af670b33e06'),
}
QUALIFICATION = {
    'physical_capture_rewritten': False,
    'original_source_or_pins_rewritten': False,
    'historical_qualification_transferred': False,
    'native_execution_qualified': False,
    'cold_qualified': False,
    'whole_native_delivery_qualified': False,
}
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('native encoder source successor: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def pair(value):
    return dict(zip(('bytes', 'sha256'), value))


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def unique(items):
    result = {}
    for name, value in items:
        require(name not in result, 'duplicate source relation field')
        result[name] = value
    return result


def template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete relation binding required')
    return result


def loaded_functions(module, raw):
    """Check complete original functions, including decorated context owners."""
    from hepta import hia_loaded_source as loaded
    code = compile(raw, module.__file__, 'exec', dont_inherit=True,
                   optimize=sys.flags.optimize)
    codes = {item.co_name: item for item in code.co_consts if type(item) is CodeType}

    def check(function, expected, decorators):
        if isinstance(function, (staticmethod, classmethod)):
            function = function.__func__
        if decorators:
            require(len(decorators) == 1 and isinstance(decorators[0], ast.Name)
                    and decorators[0].id == 'contextmanager', 'undeclared source decorator')
            wrapped = getattr(function, '__wrapped__', None)
            reference = contextmanager(lambda: None)
            require(type(function) is FunctionType and function.__closure__ is not None
                    and len(function.__closure__) == 1
                    and function.__closure__[0].cell_contents is wrapped
                    and loaded._code_shape(function.__code__) == loaded._code_shape(reference.__code__),
                    'complete original context owner differs')
            function = wrapped
        require(type(function) is FunctionType and function.__globals__ is vars(module)
                and loaded._code_shape(function.__code__) == loaded._code_shape(expected),
                'loaded complete original function differs')

    for node in ast.parse(raw).body:
        if isinstance(node, ast.FunctionDef):
            check(vars(module).get(node.name), codes[node.name], node.decorator_list)
        elif isinstance(node, ast.ClassDef):
            cls = vars(module).get(node.name)
            require(type(cls) is type, 'complete original class differs')
            methods = {item.co_name: item for item in codes[node.name].co_consts
                       if type(item) is CodeType}
            for method in node.body:
                if isinstance(method, ast.FunctionDef):
                    check(vars(cls).get(method.name), methods[method.name], method.decorator_list)


def parent(module, read):
    path = Path(module.__file__).resolve(strict=True)
    name = path.relative_to(ROOT).as_posix()
    require(name in PARENTS and path == ROOT / name, 'undeclared complete parent reader')
    raw = read(name)
    require(pin(raw) == pair(PARENTS[name]), 'complete parent reader differs: ' + name)
    loaded_functions(module, raw)
    return raw


def relation(read):
    from tools import hia_audit_package_successor as engine
    from tools import hia_scalar_workspace_native_prepare as previous
    require(read(SELF) == EXECUTED_SOURCE and (ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing source selector differs')
    loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
    declaration = next(node.value for node in ast.parse(EXECUTED_SOURCE).body
                       if isinstance(node, ast.Assign)
                       and any(isinstance(name, ast.Name) and name.id == 'PROFILE_PIN'
                               for name in node.targets))
    require(PROFILE_PIN == ast.literal_eval(declaration) and PROFILE_PIN is not None,
            'current complete relation is unbound or its declaration changed')
    raw = read(PROFILE)
    require(pin(raw) == PROFILE_PIN, 'complete source relation differs')
    value = json.loads(raw, object_pairs_hook=unique)
    require(canonical(value) == raw and set(value) == {
        'schema', 'scope', 'source_base', 'components', 'source_relations',
        'additions', 'parents', 'reader_template', 'qualification'},
        'complete source relation fields differ')
    require(value['schema'] == SCHEMA and value['scope'] == SCOPE
            and value['source_base']['head'] == BASE_HEAD
            and set(value['source_base']) == {'head', 'tree'}
            and value['components'] == {
                'cold_sha_prefix': 'b091a1d9cd41ea99393bc5a0fae726604631c8fb',
                'scalar_carrier': '769e42b64a024329152ef05fcbd132bcfb71294a'}
            and value['parents'] == {name: pair(expected) for name, expected in PARENTS.items()}
            and value['reader_template'] == pin(template(EXECUTED_SOURCE))
            and value['qualification'] == QUALIFICATION
            and set(value['source_relations']) == set(RELATIONS)
            and set(value['additions']) == set(NEW_SOURCES) - {SELF, PROFILE},
            'source successor changed its explicit current domain')
    parent(engine, read)
    parent(previous, read)
    parent(previous.catalogs, read)
    for name, expected in PARENTS.items():
        require(pin(read(name)) == pair(expected), 'complete retained parent differs: ' + name)
    for name, expected in value['additions'].items():
        require(pin(read(name)) == expected, 'complete added source differs: ' + name)
    for name, expected in ADDITION_PINS.items():
        require(value['additions'][name] == pair(expected), 'added encoder endpoint differs')
    for name, row in value['source_relations'].items():
        require(set(row) == {'path', 'before', 'after', 'edits'} and row['path'] == name,
                'complete byte relation path or fields differ')
        actual = read(name)
        before = engine.project(actual, row, reverse=True)
        require(engine.project(before, row, reverse=False) == actual,
                'complete source forward replay differs: ' + name)
        if name in BEFORE:
            require(row['before'] == pair(BEFORE[name]) and row['after'] == pair(AFTER[name]),
                    'complete encoder source endpoints differ: ' + name)
    for name in (AUTHORITY, COLD):
        catalog_predecessor(read(name), cold=name == COLD, selected=value)
    check_registration(value, read)
    return value


def predecessor(raw, name, selected):
    from tools import hia_audit_package_successor as engine
    require(name in selected['source_relations'], 'undeclared source predecessor')
    row = selected['source_relations'][name]
    before = engine.project(raw, row, reverse=True)
    require(engine.project(before, row, reverse=False) == raw, 'complete predecessor replay differs')
    return before


def catalog_predecessor(raw, *, cold, selected):
    from tools import hia_scalar_workspace_native_prepare as previous
    name, key = (COLD, 'files') if cold else (AUTHORITY, 'paths')
    before = predecessor(raw, name, selected)
    require(pin(before) == pair(previous.CATALOG_PINS[name]), 'complete retained 1884 catalog differs')
    old, current = (json.loads(data, object_pairs_hook=unique) for data in (before, raw))
    expected = dict(old, **{key: sorted([*old[key], PREFIX])})
    require(len(old[key]) == 1884 - int(cold) and PREFIX not in old[key]
            and current == expected and canonical(current) == raw
            and len(current[key]) == len(set(current[key])) == 1885 - int(cold)
            and (CONTRACT in current[key]) == (not cold),
            'complete current encoder catalog differs')
    previous.catalogs.catalog_predecessor(before, cold=cold)
    return before


def check_registration(selected, read):
    from tools import hia_scalar_workspace_native_prepare as previous
    old_manifest, old_contract = (predecessor(read(name), name, selected) for name in REGISTRATIONS)
    manifest, contract = (read(name) for name in REGISTRATIONS)
    additions = {('include ' + name + '\n').encode() for name in NEW_SOURCES}
    lines = manifest.splitlines(keepends=True)
    require(all(lines.count(line) == 1 for line in additions)
            and b''.join(line for line in lines if line not in additions) == old_manifest,
            'complete source manifest changed more than its named additions')
    old_names, names = previous._source_files(old_contract), previous._source_files(contract)
    require(all(names.count(name) == 1 and name not in old_names for name in NEW_SOURCES)
            and tuple(name for name in names if name not in NEW_SOURCES) == old_names,
            'complete construction declaration changed its retained source sequence')
    tree, original = ast.parse(contract), ast.parse(old_contract)
    declarations = [node.value for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                            for target in node.targets)]
    require(len(declarations) == 1 and isinstance(declarations[0], ast.Tuple),
            'one complete construction source declaration required')
    node = declarations[0]
    node.elts = [item for item in node.elts
                 if not (isinstance(item, ast.Constant) and item.value in NEW_SOURCES)]
    require(ast.dump(tree, include_attributes=False) == ast.dump(original, include_attributes=False),
            'complete construction source AST inverse differs')


class PreviousInputs:
    """A named data projection; its owner continues to capture actual bytes."""
    def __init__(self, capture, selected):
        self.capture, self.selected = capture, selected

    def take(self, name):
        actual = self.capture.take(name)
        return (predecessor(actual, name, self.selected)
                if name in self.selected['source_relations'] else actual)


@contextmanager
def retained_comparison(capture):
    """Run the unchanged complete Comparison against physical predecessor data."""
    from tools import hia_native_package_development_successor as previous
    selected = relation(capture.take)
    raw = parent(previous, capture.take)
    profile = json.loads(capture.take(previous.PROFILE), object_pairs_hook=unique)
    require(pin(capture.take(previous.PROFILE)) == previous.PROFILE_PIN,
            'complete retained package profile differs')
    names = {previous.SELF, previous.PROFILE, *previous.PARENTS, *previous.IMMUTABLE,
             *profile['support'], *previous.COMPARISONS, *previous.CONTROLS}
    inputs = PreviousInputs(capture, selected)
    prepared = {name: inputs.take(name) for name in sorted(names)}
    # The original PARENTS remain exact, including all four changed carrier files.
    for name, expected in (previous.PARENTS | previous.IMMUTABLE | profile['support']).items():
        require(pin(prepared[name]) == expected, 'complete retained package parent differs: ' + name)
    classes = [node for node in ast.parse(raw).body if isinstance(node, ast.ClassDef)
               and node.name == 'Comparison']
    require(len(classes) == 1, 'one complete original Comparison required')
    original = ast.Module(body=classes, type_ignores=[])
    program = deepcopy(original)
    before = ast.parse('self.current, self.support = reader._Capture(root), reader._Capture(ROOT)').body
    after = ast.parse('self.current, self.support = _retained_captures()').body
    from tools import hia_current_native_prepare as statements
    statements._replace_statements(program, before, after, 1)
    restored = deepcopy(program)
    statements._replace_statements(restored, after, before, 1)
    require(ast.dump(restored, include_attributes=False) == ast.dump(original, include_attributes=False),
            'complete original Comparison AST inverse differs')
    with TemporaryDirectory(prefix='hia-encoder-retained-comparison-') as directory:
        stage = Path(directory).resolve()
        for name, contents in prepared.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(contents)
            path.chmod(0o644)
        def captures():
            return previous.reader._Capture(stage), previous.reader._Capture(stage)
        scope = dict(vars(previous), _retained_captures=captures)
        exec(compile(ast.fix_missing_locations(program), '<encoder-retained-package-data>', 'exec'), scope)
        compared = scope['Comparison'](ROOT)
        require(compared.current.root == stage and compared.support.root == stage,
                'retained package comparison lacks a physical data root')
        try:
            yield compared
        finally:
            compared.verify()
            capture.verify()


def current_observation():
    """Observe the new physical inventory and the unchanged real contract gate."""
    from tools import hia_scalar_workspace_native_prepare as previous
    from tools import hia_native_package_custody as custody
    from tools import build_hia_json_preflight as preflight
    capture = previous.custody._Capture(ROOT)
    selected = relation(capture.take)
    with retained_comparison(capture) as retained:
        retained_review = deepcopy(retained.review)
    authority = json.loads(capture.take(AUTHORITY), object_pairs_hook=unique)['paths']
    cold = json.loads(capture.take(COLD), object_pairs_hook=unique)['files']
    require(len(authority) == 1885 and len(cold) == 1884
            and set(authority) == set(cold) | {CONTRACT}, 'current complete source domains differ')
    manifest = capture.take(REGISTRATIONS[0])
    names = previous._source_files(capture.take(REGISTRATIONS[1]))
    previous.catalogs.checked_scalar_membership(authority, cold, manifest, names)
    require(len(custody.DEVELOPMENT_PACKAGE_SOURCES) == 28
            and not set(NEW_SOURCES) & (set(custody.DEVELOPMENT_PACKAGE_SOURCES)
                                      | set(custody.OPTIONAL_TARGET_SOURCES)
                                      | set(custody.HOST_TRANSPORT_INCLUDES)),
            'encoder source belongs to another package domain')
    require(preflight.ROOT == ROOT, 'real contract reader selected another source checkout')
    capture.take(CONTRACT)
    try:
        live = preflight.current_sources()
    except ValueError as error:
        require(str(error) == 'release source contract differs from the current source closure',
                'current native contract failed for another reason: ' + str(error))
        status, refusal = 'HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT', str(error)
    else:
        require(set(live) == set(authority), 'real current contract admitted another source domain')
        status, refusal = 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED', None
    capture.verify()
    return {'schema': SCHEMA + '.current-observation', 'source_count': 1885,
            'cold_source_count': 1884, 'development_count': 28,
            'contract_status': status, 'contract_refusal': refusal,
            'retained_comparison_domain': 'PHYSICAL_PREDECESSOR_PACKAGE_DATA_ONLY',
            'retained_comparison': retained_review, 'relation': {'path': PROFILE, **PROFILE_PIN},
            'physical_source_count': len(capture.files), 'qualification': dict(QUALIFICATION)}
