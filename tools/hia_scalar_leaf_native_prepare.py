"""Prepare the explicit native scalar leaf source and release composition.

Current physical bytes remain the captured authority. Complete byte relations
provide only named predecessor data to unchanged retained comparisons. The
retained encoder is also executed against a separate physical predecessor.
This selector transfers no native, cold, installation or delivery evidence.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
from types import FunctionType, ModuleType
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
def _author_entry():
    """Keep repository imports behind the original private empty-cache guard."""
    from types import CodeType
    if any(name == 'hepta' or name.startswith(('hepta.', 'tools.'))
           for name in sys.modules):
        raise ValueError('scalar leaf author requires a fresh isolated source entry')
    own = Path(__file__).read_bytes()
    executing = _author_entry
    parent_name = 'tools/author_hia_scalar_workspace_distribution_frontend.py'
    parent_raw = (ROOT / parent_name).read_bytes()
    if (len(parent_raw), sha256(parent_raw).hexdigest()) != (
            12864, '1a519da32080f830ea516da6e0a0bafd201bca165c39245e623f2e219f1b167c'):
        raise ValueError('complete original scalar workspace author differs')
    namespace = {'__name__': 'tools._scalar_leaf_frontend_author',
                 '__file__': str(ROOT / parent_name), '__package__': 'tools'}
    exec(compile(ast.parse(parent_raw), str(ROOT / parent_name), 'exec'), namespace)
    original_history = namespace['_selected_history']
    original_catalog = namespace['catalog_predecessor']
    original_owner = namespace['owner_predecessor']
    original_relation = namespace['_current_owner_relation']
    original_program = namespace['selected_program']
    actual = {}

    def selected_history(read_source):
        from tools import hia_scalar_leaf_native_prepare as leaf
        from tools import author_hia_scalar_workspace_distribution_frontend as parent
        leaf.require(leaf.ROOT == ROOT and read_source(leaf.SELF) == own
                     and Path(__file__).read_bytes() == own,
                     'actual early author differs from the complete current source')
        codes = {code.co_name: code for code in compile(
            own, __file__, 'exec', dont_inherit=True).co_consts if type(code) is CodeType}
        leaf.require(executing.__globals__ is globals()
                     and executing is globals()['_author_entry']
                     and leaf.workspace.loaded._code_shape(executing.__code__)
                         == leaf.workspace.loaded._code_shape(codes['_author_entry']),
                     'executing early author function differs from its captured source')
        selected = leaf.relation(read_source)
        leaf._parent(parent, read_source)
        actual.update(leaf=leaf, selected=selected)
        result = original_history(read_source)
        result.scalar_leaf_source_selection = {
            'scope': 'ACTUAL_LEAF_SOURCES_WITH_RETAINED_WORKSPACE_COMPARISON',
            'source_composition': leaf._relation_pin(),
            'catalog': selected['source_relations'][leaf.CATALOG],
            'owner': selected['source_relations'][leaf.OWNER],
            'retained_workspace_comparison': result.scalar_workspace_source_selection,
            'complete_inverse_and_forward_replay_verified': True,
            'physical_capture_rows_rewritten': False,
            'historical_qualification_transferred': False,
            'native_executed': False,
            'whole_native_distribution_qualified': False,
        }
        return result

    def catalog_predecessor(raw):
        leaf, selected = actual['leaf'], actual['selected']
        return original_catalog(leaf.predecessor(raw, leaf.CATALOG, selected))

    def owner_predecessor(raw):
        leaf, selected = actual['leaf'], actual['selected']
        return original_owner(leaf.predecessor(raw, leaf.OWNER, selected))

    def owner_relation(row):
        retained = original_relation(row)
        leaf, selected = actual['leaf'], actual['selected']
        relation = selected['source_relations'][leaf.OWNER]
        leaf.require(retained['after'] == relation['before'],
                     'complete retained author owner endpoint differs')
        return dict(retained, after=relation['after'])

    def selected_program(raw):
        original = original_program(raw)
        before = ast.parse(
            'return generated, dict(layout, scalar_workspace_frontend_source_selection='
            'history.scalar_workspace_source_selection)').body[0]
        after = ast.parse(
            'return generated, dict(layout, scalar_workspace_frontend_source_selection='
            'history.scalar_workspace_source_selection, scalar_leaf_frontend_source_selection='
            'history.scalar_leaf_source_selection)').body[0]
        chosen = namespace['_replace'](deepcopy(original), before, after)
        restored = namespace['_replace'](deepcopy(chosen), after, before)
        if ast.dump(restored, include_attributes=False) != ast.dump(original, include_attributes=False):
            raise ValueError('complete original frontend report AST inverse differs')
        return ast.fix_missing_locations(chosen)

    namespace.update(
        SELF='tools/hia_scalar_leaf_native_prepare.py', EXECUTED_SOURCE=own,
        _selected_history=selected_history, catalog_predecessor=catalog_predecessor,
        owner_predecessor=owner_predecessor, _current_owner_relation=owner_relation,
        selected_program=selected_program)
    changes = namespace['CHANGES']
    if changes[0] != (namespace['PARENT'], parent_name):
        raise ValueError('complete original frontend entry substitution differs')
    namespace['CHANGES'] = ((namespace['PARENT'], namespace['SELF']), *changes[1:])
    arguments = sys.argv
    sys.argv = [arguments[0], *arguments[2:]]
    try:
        return namespace['main']()
    finally:
        sys.argv = arguments


if __name__ == '__main__' and sys.argv[1:2] == ['--author']:
    raise SystemExit(_author_entry())


from tools import hia_native_encoder_profile as encoder
from tools import hia_native_encoder_source_successor as source
from tools import hia_scalar_workspace_native_prepare as workspace
from tools import hia_audit_package_successor as engine
from tools import hia_native_package_cli_history as custody

SELF = 'tools/hia_scalar_leaf_native_prepare.py'
TEST = 'tests/test_hia_scalar_leaf_native_prepare.py'
FIXTURE = 'tests/fixtures/hia_scalar_leaf_source_successor_v1.json'
MODULE = 'tools.hia_scalar_leaf_native_prepare'
PROFILE = 'native-scalar-leaf-1890-stage38-v1'
SCHEMA = 'hepta.hia.scalar-leaf-native-source-composition.v1'
SELECTION_SCHEMA = 'hepta.hia.scalar-leaf-native-preparation-selection.v1'
BASE_HEAD = 'c70309069c56a222cd08d1cea93c6a50d159deb7'
BASE_TREE = '8bd22ba053564a0d85b8f9915cd90c53462cf924'
AUTHORITY, COLD, CONTRACT = source.AUTHORITY, source.COLD, source.CONTRACT
TABLE = workspace.TABLE
CATALOG = 'tools/generate_hia_release_extension_catalog.py'
OWNER = 'tools/generate_hia_release_owner.py'
NATIVE_INPUTS = (
    'examples/hia_bootstrap/release_stage_scalar_leaf.hiastd',
    'examples/hia_bootstrap/scalar_leaf_input.hepta',
    'examples/hia_bootstrap/scalar_leaf_native.hepta',
    'examples/hia_bootstrap/scalar_leaf_shared.hepta',
    'examples/hia_bootstrap/scalar_leaf_pipeline_packer.hepta',
)
LEAF_MEMBERS = (*NATIVE_INPUTS,
    'hepta/hia_scalar_leaf_protocol.py',
    'tools/build_hia_scalar_leaf_native.py',
    'tools/generate_hia_scalar_leaf_input.py',
    'tools/generate_hia_scalar_leaf_native.py',
    'tools/generate_hia_scalar_leaf_pipeline.py',
    'tools/generate_hia_scalar_leaf_release.py',
    'tools/generate_hia_scalar_leaf_shared.py',
    'tools/hia_scalar_leaf_native_policy.py',
    'tests/test_hia_scalar_leaf_frame_native.py',
    'tests/test_hia_scalar_leaf_input_native.py',
    'tests/test_hia_scalar_leaf_linker_native.py',
    'tests/test_hia_scalar_leaf_pipeline.py',
    'tests/test_hia_scalar_leaf_release_catalog.py',
    SELF, TEST, FIXTURE,
)
ENCODER_CALLERS = (
    'tools/hia_current_encoder_caller.py',
    'tests/test_hia_current_encoder_caller.py',
    'tests/fixtures/hia_current_encoder_caller_v1.json',
)
STORE_CALLERS = (
    'tools/hia_current_store_control_domain.py',
    'tests/fixtures/hia_current_store_control_domain_v1.json',
    'tests/test_hia_current_store_control_domain.py',
)
DEADLINE_CALLERS = (
    'tools/hia_current_deadline_caller.py',
    'tests/fixtures/hia_current_deadline_caller_v1.json',
    'tests/test_hia_current_deadline_caller.py',
)
REGISTRATION_BLOCKS = (
    ('scalar_leaf', LEAF_MEMBERS,
     '\n# Native scalar leaf product and complete authoring and release controls.\n',
     '    # Native scalar leaf product, authoring inputs and release-domain controls.\n'),
    ('encoder_callers', ENCODER_CALLERS,
     '\n# Explicit current encoder caller selection.\n',
     '    # Explicit current encoder caller selection.\n'),
    ('store_callers', STORE_CALLERS,
     '\n# Explicit current store control selection.\n',
     '    # Explicit current store control selection.\n'),
    ('deadline_callers', DEADLINE_CALLERS,
     '\n# Explicit current bounded deadline selection.\n',
     '    # Explicit current bounded deadline selection.\n'),
)
REGISTERED_MEMBERS = tuple(name for _, names, _, _ in REGISTRATION_BLOCKS for name in names)
RELATIONS = (
    'MANIFEST.in', 'tools/hia_selfhost_contract.py', AUTHORITY, COLD, TABLE, CATALOG, OWNER,
    'tools/build_hia_scalar_leaf_native.py', 'tests/test_hia_scalar_leaf_frame_native.py',
    'examples/hia_bootstrap/release_owner.hepta',
    'examples/hia_bootstrap/release_dag.hepta',
    'tests/hia_store_source_history.py', 'hepta/hia_agent_service.py',
    'tools/generate_hia_agent_discovery.py', 'examples/hia_bootstrap/agent_discovery.hepta',
)
PARENTS = {'tools/author_hia_scalar_workspace_distribution_frontend.py': (12864,
                                                                '1a519da32080f830ea516da6e0a0bafd201bca165c39245e623f2e219f1b167c'),
 'tools/bind_hia_scalar_workspace_delivery.py': (32077,
                                                 '3827e3a5aa1153521b4ef5c94e3108055f984bd959536dd2870cbf1c54012058'),
 'tools/export_hia_scalar_workspace_bootstrap.py': (9788,
                                                    '7639b4ac2032c83ef64d8c628673d968df052235653aec44b5558785ffb05467'),
 'tools/hia_audit_package_successor.py': (5844,
                                          'cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10'),
 'tools/hia_native_encoder_profile.py': (14844,
                                         'ed82fc01695feb6cb28dc51195c3afa03239eac288a452377eb17cb9fcb0475d'),
 'tools/hia_native_encoder_source_successor.py': (19951,
                                                  'd60e58a9cc5ee67a142de9a15efce629dc5b196e0011efe3ccd8888c63a6d514'),
 'tools/hia_native_package_cli_history.py': (14368,
                                             '37a6a651124b2ab928160f010ff8b2e97fa9b55bdca4e0517eb185c7773b1e4b'),
 'tools/hia_scalar_workspace_native_prepare.py': (24754,
                                                  'afc04798cfa1c94619f77b4c7b55e5f459e843bbf1cb494bfbac351aee98abc0')}
PROFILE_PIN = {'bytes': 1211528, 'sha256': '34adf30b673e03af3b166717cd50ffcaed63bf41f1edff403ad9c439747f3053'}
QUALIFICATION = dict(source.QUALIFICATION)
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('native scalar leaf preparation: ' + message)


def _capture():
    require(Path(__file__).resolve(strict=True) == ROOT / SELF
            and (ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing preparation differs')
    source.loaded_functions(encoder._ExecutionNamespace(globals()), EXECUTED_SOURCE)
    return custody._Capture(ROOT)


def _parent(module, read):
    path = Path(module.__file__).resolve(strict=True)
    name = path.relative_to(ROOT).as_posix()
    require(name in PARENTS and path == ROOT / name, 'undeclared original parent reader')
    raw = read(name)
    require(source.pin(raw) == source.pair(PARENTS[name]),
            'complete original parent reader differs: ' + name)
    source.loaded_functions(module, raw)
    return raw


def predecessor(raw, name, selected):
    require(name in selected['source_relations'], 'undeclared predecessor source')
    row = selected['source_relations'][name]
    before = engine.project(raw, row, reverse=True)
    require(engine.project(before, row, reverse=False) == raw,
            'complete predecessor forward replay differs: ' + name)
    return before


class PreviousInputs:
    """Supply predecessor comparison bytes without rewriting actual custody."""

    def __init__(self, capture, selected):
        self.capture, self.selected = capture, selected

    def take(self, name):
        raw = self.capture.take(name)
        return (predecessor(raw, name, self.selected)
                if name in self.selected['source_relations'] else raw)


def registration_bytes(old_manifest, old_contract):
    manifest = old_manifest
    inserted = ''
    for _, members, manifest_header, contract_header in REGISTRATION_BLOCKS:
        manifest += (manifest_header + ''.join('include ' + name + '\n'
                                               for name in members)).encode()
        inserted += contract_header + ''.join('    ' + repr(name) + ',\n' for name in members)
    declarations = [node.value for node in ast.parse(old_contract).body
                    if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                            for target in node.targets)]
    require(len(declarations) == 1 and isinstance(declarations[0], ast.Tuple),
            'one complete source registration tuple required')
    node = declarations[0]
    lines = old_contract.splitlines(keepends=True)
    require(node.end_col_offset == 1 and lines[node.end_lineno - 1] == b')\n',
            'complete original registration closing line differs')
    at = sum(map(len, lines[:node.end_lineno - 1]))
    return manifest, old_contract[:at] + inserted.encode() + old_contract[at:]


def _registration(selected, read):
    names = ('MANIFEST.in', 'tools/hia_selfhost_contract.py')
    actual = tuple(read(name) for name in names)
    old = tuple(predecessor(raw, name, selected) for name, raw in zip(names, actual))
    require(actual == registration_bytes(*old),
            'registration changed outside the four explicit complete blocks')
    old_names, current_names = map(workspace._source_files, (old[1], actual[1]))
    lines = actual[0].decode().splitlines()
    require(all(name not in old_names and current_names.count(name) == 1
                and lines.count('include ' + name) == 1 for name in REGISTERED_MEMBERS)
            and tuple(name for name in current_names if name not in REGISTERED_MEMBERS) == old_names,
            'source registration repeated or replaced an original member')
    tree = ast.parse(actual[1])
    nodes = [node.value for node in tree.body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                     for target in node.targets)]
    nodes[0].elts = [node for node in nodes[0].elts
                     if not (isinstance(node, ast.Constant) and node.value in REGISTERED_MEMBERS)]
    require(ast.dump(tree, include_attributes=False)
            == ast.dump(ast.parse(old[1]), include_attributes=False),
            'complete source registration AST inverse differs')


def relation(read):
    require(read(SELF) == EXECUTED_SOURCE and (ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing source selection differs')
    source.loaded_functions(encoder._ExecutionNamespace(globals()), EXECUTED_SOURCE)
    declarations = [node.value for node in ast.parse(EXECUTED_SOURCE).body
                    if isinstance(node, ast.Assign)
                    and any(isinstance(name, ast.Name) and name.id == 'PROFILE_PIN'
                            for name in node.targets)]
    require(len(declarations) == 1 and PROFILE_PIN is not None
            and PROFILE_PIN == ast.literal_eval(declarations[0]),
            'source relation is unbound or its declaration changed')
    raw = read(FIXTURE)
    require(source.pin(raw) == PROFILE_PIN, 'complete source composition differs')
    selected = json.loads(raw, object_pairs_hook=source.unique)
    require(source.canonical(selected) == raw and set(selected) == {
        'schema', 'profile', 'source_base', 'source_relations', 'inputs', 'parents',
        'reader_template', 'retained_reads', 'retained_selection', 'retained_dependencies',
        'registration_blocks', 'qualification'}, 'complete source composition fields differ')
    require(selected['schema'] == SCHEMA and selected['profile'] == PROFILE
            and selected['source_base'] == {'head': BASE_HEAD, 'tree': BASE_TREE}
            and selected['parents'] == {name: source.pair(pin) for name, pin in PARENTS.items()}
            and selected['reader_template'] == source.pin(source.template(EXECUTED_SOURCE))
            and selected['qualification'] == QUALIFICATION
            and set(selected['source_relations']) == set(RELATIONS)
            and set(selected['inputs']) == set(REGISTERED_MEMBERS) - {SELF, FIXTURE} - set(RELATIONS)
            and selected['registration_blocks']
                == {name: list(members) for name, members, _, _ in REGISTRATION_BLOCKS},
            'source composition changed its declared domain')
    for name, expected in PARENTS.items():
        require(source.pin(read(name)) == source.pair(expected),
                'complete declared parent differs: ' + name)
    for module in (encoder, source, workspace, engine, custody):
        _parent(module, read)
    for name, expected in selected['inputs'].items():
        require(source.pin(read(name)) == expected, 'complete added source differs: ' + name)
    for name, row in selected['source_relations'].items():
        require(set(row) == {'path', 'before', 'after', 'edits'} and row['path'] == name,
                'complete source relation identity differs')
        predecessor(read(name), name, selected)
    previous = lambda name: (predecessor(read(name), name, selected)
                             if name in selected['source_relations'] else read(name))
    original = source.relation(previous)
    for name, key, count in ((AUTHORITY, 'paths', 1885), (COLD, 'files', 1884)):
        before, actual = previous(name), read(name)
        require(source.pin(before) == original['source_relations'][name]['after'],
                'complete retained encoder catalog endpoint differs')
        old, current = (json.loads(raw, object_pairs_hook=source.unique)
                        for raw in (before, actual))
        require(len(old[key]) == count and not set(NATIVE_INPUTS).intersection(old[key])
                and current == dict(old, **{key: sorted([*old[key], *NATIVE_INPUTS])})
                and current[key] == sorted(set(current[key]))
                and len(current[key]) == count + 5
                and (CONTRACT in current[key]) == (name == AUTHORITY)
                and source.canonical(current) == actual,
                'complete native scalar leaf source catalog differs')
    require(source.pin(previous(TABLE)) == source.pair(workspace.CATALOG_PINS[TABLE]),
            'complete retained release table differs')
    _registration(selected, read)
    require(type(selected['retained_reads']) is dict and selected['retained_reads'],
            'complete retained physical read inventory required')
    for field in ('retained_selection', 'retained_dependencies'):
        require(type(selected[field]) is list and selected[field] == sorted(set(selected[field]))
                and selected[field], 'complete retained source inventory differs')
    require(set(selected['retained_selection']) <= set(selected['retained_reads']),
            'retained selection is outside the captured read inventory')
    return selected


def retained_selection(capture, selected):
    temporary = custody._Capture(ROOT)
    previous = PreviousInputs(temporary, selected)
    names = sorted(set(selected['retained_reads']) | set(selected['retained_dependencies']))
    with TemporaryDirectory(prefix='hia-leaf-retained-encoder-') as directory:
        target = Path(directory)
        for name in names:
            raw = previous.take(name)
            if name in selected['retained_reads']:
                require(source.pin(raw) == selected['retained_reads'][name],
                        'complete retained physical input differs: ' + name)
            if name in selected['retained_selection']:
                require(capture.take(name) == temporary.take(name),
                        'physical retained input changed between captures')
            path = target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        temporary.verify()
        code = ('import runpy,sys;sys.path.insert(0,sys.argv.pop(1));'
                'sys.argv=["tools.hia_native_encoder_profile","--check-profile"];'
                'runpy.run_module("tools.hia_native_encoder_profile",run_name="__main__")')
        result = subprocess.run([sys.executable, '-I', '-B', '-c', code, str(target)],
            cwd=target, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90, check=False)
        temporary.verify()
        require(result.returncode == 0, 'actual retained encoder comparison failed: '
                + result.stderr.decode(errors='replace')[-4000:])
        record = json.loads(result.stdout, object_pairs_hook=source.unique)
        require(record['profile'] == encoder.PROFILE
                and record['source_count'] == 1885 and record['cold_source_count'] == 1884
                and record['release']['stages'] == 37 and record['release']['publications'] == 153
                and set(record['selection_sources']) == set(selected['retained_selection'])
                and record['original_main_ast_inverse'] is True
                and all(record[name] is False for name in (
                    'historical_qualification_transferred', 'native_execution_claimed',
                    'whole_cold_qualified', 'whole_native_delivery_qualified')),
                'actual retained encoder comparison changed its domain')
        for name, row in record['selection_sources'].items():
            require({key: row[key] for key in ('bytes', 'sha256')}
                    == selected['retained_reads'][name],
                    'retained encoder captured a different physical source: ' + name)
    return {'source_count': 1885, 'cold_source_count': 1884, 'stages': 37,
            'publications': 153, 'comparison': 'ACTUAL_PHYSICAL_PREDECESSOR_DATA_ONLY',
            'selection_sources': len(record['selection_sources']),
            'original_main_ast_inverse': True, 'qualification': dict(QUALIFICATION)}


def _catalog_pins():
    capture = _capture()
    selected = relation(capture.take)
    result = {name: tuple(selected['source_relations'][name]['after'][key]
                          for key in ('bytes', 'sha256')) for name in (AUTHORITY, COLD, TABLE)}
    capture.verify()
    return result


def _author_pins():
    capture = _capture()
    selected = relation(capture.take)
    row = selected['source_relations'][CATALOG]
    require(row['before'] == source.pair(workspace.PINS['catalog']),
            'complete retained catalog author endpoint differs')
    result = dict(workspace.PINS, catalog=(row['after']['bytes'], row['after']['sha256']))
    capture.verify()
    return result


def _relation_pin():
    return {'path': FIXTURE, **PROFILE_PIN}


def _catalogs(capture):
    from tools import generate_hia_release_extension_catalog as catalog
    from tools import hia_native_release_dependencies as dependencies
    selected = relation(capture.take)
    historical = retained_selection(capture, selected)
    authority = json.loads(capture.take(AUTHORITY), object_pairs_hook=source.unique)['paths']
    cold = json.loads(capture.take(COLD), object_pairs_hook=source.unique)['files']
    require(len(authority) == 1890 and len(cold) == 1889
            and authority == sorted([*cold, CONTRACT]), 'actual complete native domains differ')
    raw = capture.take(TABLE)
    replay, report = catalog.generated_table(ROOT, source_table=raw)
    require(replay == raw and report['catalog_profile'] == 'current-native-scalar-leaf-thirty-eight'
            and report['stages'] == 38 and report['publications'] == 154
            and tuple(report['registered_dags']) == catalog.NATIVE_SCALAR_LEAF_DAGS
            and report['extension_stages']['scalar_leaf'] == 38,
            'complete current release catalog replay differs')
    release = dependencies.release_dependencies(ROOT)
    require(set(NATIVE_INPUTS) <= set(release['required_sources']) <= set(authority)
            and release['publications'][-1] == 'hia-scalar-leaf-build',
            'actual current release source closure differs')
    dependencies.check_source_files(ROOT, release['required_sources'])
    dependencies.check_authorities(ROOT, release['required_sources'])
    return dict(report, native_source_count=1890, native_cold_source_count=1889,
                release_source_count=len(release['required_sources']),
                retained_encoder_domain=historical, leaf_source_relation=_relation_pin(),
                qualification=dict(QUALIFICATION))


def _authority(raw):
    capture = _capture()
    selected = relation(capture.take)
    require(capture.take(AUTHORITY) == raw, 'complete actual native authority required')
    before = predecessor(raw, AUTHORITY, selected)
    require(source.pin(before) == selected['source_relations'][AUTHORITY]['before'],
            'complete retained authority differs')
    capture.verify()
    return raw


def _cold_catalog(path, value):
    capture = _capture()
    relation(capture.take)
    require(Path(path) == ROOT / COLD and capture.take(COLD) == source.canonical(value),
            'complete actual cold catalog differs')
    capture.verify()


def preparation_program(raw):
    first = encoder.preparation_program(raw)
    tree = deepcopy(first)
    edits = [encoder._assignment(tree, name, repr(value)) for name, value in (
        ('SELF', SELF), ('TEST', TEST), ('MODULE', MODULE), ('PROFILE', PROFILE),
        ('RECORD', 'scalar_leaf_source_composition'), ('SCHEMA', SELECTION_SCHEMA),
        ('CATALOG_PROFILE', 'current-native-scalar-leaf-thirty-eight'))]
    edits.append(encoder._assignment(tree, 'CATALOG_PINS', '_leaf_catalog_pins()'))
    edits.append(encoder._assignment(tree, 'PINS', '_leaf_author_pins()'))
    before = 'from tools.hia_native_encoder_profile import generate'
    after = 'from tools.hia_scalar_leaf_native_prepare import generate'
    literals = [node for node in ast.walk(tree) if isinstance(node, ast.Constant)
                and type(node.value) is str and before in node.value]
    require(len(literals) == 1 and literals[0].value.count(before) == 1,
            'one complete preparation construction import required')
    edits.append((literals[0], ast.Constant(literals[0].value.replace(before, after))))
    for name, replacement in (
        ('_checked_catalogs', 'def _checked_catalogs(capture):\n    return _leaf_catalogs(capture)'),
        ('compose_authority', 'def compose_authority(raw):\n    return _leaf_authority(raw)'),
        ('write_cold_catalog', 'def write_cold_catalog(path, value):\n    return _leaf_cold_catalog(path, value)'),
    ):
        edits.append(encoder._definition(tree, name, replacement))
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Selection']
    require(len(classes) == 1, 'one complete original physical selection required')
    methods = [node for node in classes[0].body if isinstance(node, ast.FunctionDef) and node.name == 'record']
    require(len(methods) == 1, 'one complete original physical record required')
    returns = [node.value for node in methods[0].body if isinstance(node, ast.Return)]
    require(len(returns) == 1 and isinstance(returns[0], ast.Dict), 'complete original record differs')
    old, new = returns[0], deepcopy(returns[0])
    keys = [key.value for key in new.keys]
    for key, before, after in (('source_count', 1885, 1890), ('cold_source_count', 1884, 1889)):
        require(keys.count(key) == 1, 'one complete source count required')
        at = keys.index(key)
        require(isinstance(new.values[at], ast.Constant) and new.values[at].value == before,
                'complete original source count differs')
        new.values[at] = ast.Constant(after)
    at = keys.index('encoder_source_relation')
    new.keys[at] = ast.Constant('leaf_source_relation')
    new.values[at] = ast.parse('_leaf_relation_pin()', mode='eval').body
    edits.append((old, new))
    for before, after in edits:
        tree = encoder._replace(tree, before, after)
    restored = deepcopy(tree)
    for before, after in reversed(edits):
        restored = encoder._replace(restored, after, before)
    require(ast.dump(restored, include_attributes=False) == ast.dump(first, include_attributes=False),
            'complete retained encoder preparation AST inverse differs')
    return ast.fix_missing_locations(tree)


def preparation():
    capture = _capture()
    relation(capture.take)
    raw = _parent(workspace, capture.take)
    module = encoder._execute(preparation_program(raw), name='tools._scalar_leaf_preparation',
        path=ROOT / SELF, additions={
            '_leaf_catalog_pins': _catalog_pins, '_leaf_author_pins': _author_pins,
            '_leaf_catalogs': _catalogs, '_leaf_authority': _authority,
            '_leaf_cold_catalog': _cold_catalog, '_leaf_relation_pin': _relation_pin})
    require(module.PROFILE == PROFILE and module.MODULE == MODULE
            and module.SELF == SELF and module.TEST == TEST,
            'selected preparation public identity differs')
    capture.verify()
    return module


def generate(root=ROOT, entry=True):
    return preparation().generate(root, entry=entry)


def export():
    from tools import export_hia_scalar_workspace_bootstrap as previous
    capture = _capture()
    relation(capture.take)
    raw = _parent(previous, capture.take)
    module = ModuleType('tools._scalar_leaf_export')
    module.__dict__.update(vars(previous))
    module.__dict__.update(preparation=preparation(), SELF=SELF, TEST=TEST,
                           PROFILE=PROFILE, EXECUTED_SOURCE=EXECUTED_SOURCE)
    for node in ast.parse(raw).body:
        if isinstance(node, ast.FunctionDef):
            old = vars(previous)[node.name]
            require(not node.decorator_list and type(old) is FunctionType
                    and old.__globals__ is vars(previous),
                    'complete original export function ownership differs')
            chosen = FunctionType(old.__code__, vars(module), old.__name__,
                                  old.__defaults__, old.__closure__)
            chosen.__kwdefaults__ = old.__kwdefaults__
            vars(module)[node.name] = chosen
    source.loaded_functions(module, raw)
    module.checked_originals(capture.take)
    capture.verify()
    return module


def binding_program(raw):
    first = encoder.binding_program(raw)
    tree = deepcopy(first)
    edits = [encoder._assignment(tree, name, repr(value)) for name, value in (
        ('SELF', SELF), ('TEST', TEST), ('PROFILE', PROFILE),
        ('SCHEMA', 'hepta.hia.scalar-leaf-thirteen-product-binding.v1'),
        ('RECEIPT', 'scalar-leaf-publication-binding.json'))]
    for name, count in (('report_scopes', 3), ('check_bootstrap', 1), ('bind', 1)):
        found = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
        require(len(found) == 1, 'one complete original publication function required')
        before, after = found[0], deepcopy(found[0])
        numbers = [node for node in ast.walk(after) if isinstance(node, ast.Constant)
                   and type(node.value) is int and node.value == 1885]
        require(len(numbers) == count, 'complete original publication source count differs')
        for node in numbers:
            node.value = 1890
        edits.append((before, after))
    edits.append(encoder._definition(tree, 'modules',
        'def modules():\n    return _leaf_publication_modules()'))
    for before, after in edits:
        tree = encoder._replace(tree, before, after)
    restored = deepcopy(tree)
    for before, after in reversed(edits):
        restored = encoder._replace(restored, after, before)
    require(ast.dump(restored, include_attributes=False) == ast.dump(first, include_attributes=False),
            'complete retained encoder binding AST inverse differs')
    return ast.fix_missing_locations(tree)


def _publication_modules():
    from tools import bind_hia_scalar_workspace_delivery as previous
    modules = previous.modules()
    modules.export = export()
    return modules


def binding():
    from tools import bind_hia_scalar_workspace_delivery as previous
    capture = _capture()
    relation(capture.take)
    raw = _parent(previous, capture.take)
    module = encoder._execute(binding_program(raw), name='tools._scalar_leaf_binding',
        path=ROOT / SELF, additions={'_leaf_publication_modules': _publication_modules})
    module.checked_readers(module.modules(), capture.take)
    capture.verify()
    return module


def current_observation():
    from tools.build_hia_json_preflight import current_sources
    selection = preparation().capture_selection()
    record = selection.record()
    try:
        actual = current_sources()
    except ValueError as exc:
        require('release source contract differs from the current source closure' in str(exc),
                'unexpected source contract refusal: ' + str(exc))
        record['current_contract'] = 'HOLD_REQUIRES_ACTUAL_NATIVE_PREPARATION'
    else:
        authority = json.loads((ROOT / AUTHORITY).read_bytes())['paths']
        require(set(actual) == set(authority), 'current source contract has a different domain')
        record['current_contract'] = 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED'
    selection.verify()
    return record


def main():
    if sys.argv[1:2] in (['--export'], ['--bind']):
        arguments = sys.argv
        selected = arguments[1]
        sys.argv = [arguments[0], *arguments[2:]]
        try:
            return export().main() if selected == '--export' else binding().main()
        finally:
            sys.argv = arguments
    if sys.argv[1:] in (['--check'], ['--check-profile']):
        selection = preparation().capture_selection()
        print(json.dumps(selection.record(), indent=2, sort_keys=True))
        selection.verify()
        return
    if sys.argv[1:] == ['--current-contract']:
        record = current_observation()
        require(record['current_contract'] == 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED',
                'actual native preparation has not regenerated the current source contract')
        print(json.dumps(record, indent=2, sort_keys=True))
        return
    return preparation().main()


if __name__ == '__main__':
    main()
