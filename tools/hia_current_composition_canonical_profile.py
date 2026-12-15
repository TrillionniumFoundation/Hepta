"""Explicit current 1913-source and 48-product canonical readback.

Retained selectors and all their acceptance domains remain unchanged.
Historical metadata is a comparison only; actual inputs remain current.
No cold, installed or ordinary qualification is granted by this reader.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import CodeType, FunctionType, ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_current_composition_canonical_profile.py'
TEST = 'tests/test_hia_current_composition_canonical_profile.py'
PROFILE = 'native-current-composition-1913-v1'
SCHEMA = 'hepta.hia.current-composition-thirteen-product-binding.v1'
RECEIPT = 'current-composition-publication-binding.json'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
COLD_FILES = 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'
METADATA = 'docs/HIA_NATIVE_SELFHOST_METADATA.json'
CATALOG = 'docs/HIA_COLD_PLAN_CATALOG.json'
BUILD_PLAN = 'examples/hia_bootstrap/cold_build_plans/build-plan.json'
BINDER = 'tools/bind_hia_scalar_workspace_delivery.py'
EXPORT = 'tools/export_hia_native_cold_bootstrap.py'
NORMAL = 'tools/hia_native_cold_prepare.py'
PROCESS = 'tools/hia_native_prepare_process.py'
AUTHORITY_PIN = (114992, '08f2fa3ea89c9e0cc62570c21c9a216d2a170a4f6493a380a1d26a55d7c16e2c')
METADATA_PIN = (142625, 'e4b0d068ff283cf829543eb45bdd04a7bb5d09389986ba4ca6a40b1d7bc6ee97')
PREVIOUS_METADATA_PIN = (142625, '03dbb90872448479c3fcb53ef9eb29348253e9d6ff4bd22dfc59922c71c86c8c')
CATALOG_PIN = (13196, '81dd537815767eec53b76d2d29fc29a667a63f701d39de3330a1bc56bb977923')
SOURCE_PINS = {'tools/bind_hia_scalar_workspace_delivery.py': (32077,
                                                 '3827e3a5aa1153521b4ef5c94e3108055f984bd959536dd2870cbf1c54012058'),
 'tools/export_hia_native_cold_bootstrap.py': (48009,
                                               '5774c1bd2549576790fe04a1b979dc1a57f87d2a3d8e4d2c927c2088ac7feb5d'),
 'tools/hia_native_cold_prepare.py': (15137,
                                      'f70c4401661494cf2e65906b80ede2ea8bfe393f1d37e683f44b6a2ffe77bf89'),
 'tools/hia_native_prepare_process.py': (9593,
                                         '46671d63d75e0195fa829e54542f490c8823367e7d6d30f888c29b911cb69ff6'),
 'tools/hia_common_operator_successor.py': (7847,
                                            'f724e20023fb7105399c1c1679e144f2158de3d57aa10c7c137f68da99efa7fd')}
NORMAL_PROFILES = {'ndu_construction_profile': 'current-composition-ndu-v1',
 'source_phase_recipe_profile': 'current-source-length-frame-v1',
 'qualification_factory_profile': 'current-word-factory-v1'}
METADATA_RELATION = ((7,
  '3b00323bf6a9ce932fd94223f68725f89c28a5a426c2c42f9865a58667a98356',
  'be8b0b2a8700593fd8fb82afab1158c78a5327ab7614affefbee7cc0aeb52114'),
 (12,
  '2180a1c89a9fd72afd39916180e576405af998ebde22245fa04f080504a9db9f',
  '787285960f7e4ed3406702a175db927d731446a43d50aaef3dee00fb11725ff2'),
 (50,
  'c14538188f94a5b6d984eee219359ba6b002543a8a220ab4082ccfb0d279b974',
  '2881e47be2c01b9c613803fe3543719bc6711bc04a9df2a4b6681ad40ede57b8'),
 (51,
  'c14538188f94a5b6d984eee219359ba6b002543a8a220ab4082ccfb0d279b974',
  '2881e47be2c01b9c613803fe3543719bc6711bc04a9df2a4b6681ad40ede57b8'))
INSTALLED = ((0, 'semantic-roots', 'hia-seed-backend', 'hia-seed-backend', 320, 1, 67108864),
 (0,
  'semantic-roots',
  'artifact-043-general_backend',
  'roots/artifact-043-general_backend',
  320,
  1,
  67108864),
 (0, 'semantic-roots', 'hia-seed-filter-pack', 'hia-seed-filter-pack', 320, 1, 67108864),
 (0, 'semantic-roots', 'hia-seed-assembly', 'hia-seed-assembly', 320, 1, 67108864),
 (0, 'semantic-roots', 'hia-seed-projector', 'hia-seed-projector', 320, 1, 67108864),
 (0,
  'semantic-roots',
  'artifact-053-qualification_assembly',
  'roots/artifact-053-qualification_assembly',
  320,
  1,
  67108864),
 (0,
  'semantic-roots',
  'artifact-054-qualification_projector',
  'roots/artifact-054-qualification_projector',
  320,
  1,
  67108864),
 (0,
  'semantic-roots',
  'artifact-055-qualification_factory',
  'roots/artifact-055-qualification_factory',
  320,
  1,
  67108864),
 (1,
  'orchestration',
  'hia-cold-qualification-driver',
  'hia-cold-qualification-driver',
  320,
  1,
  67108864),
 (1, 'orchestration', 'hia-independent-subprocess', 'hia-independent-subprocess', 320, 1, 67108864),
 (1, 'orchestration', 'hia-cold-process-owner', 'hia-cold-process-owner', 320, 1, 67108864),
 (1, 'orchestration', 'artifact-001-archive', 'roots/artifact-001-archive', 320, 1, 67108864),
 (1, 'orchestration', 'hia-cold-master', 'hia-cold-master', 320, 1, 67108864),
 (1, 'orchestration', 'hia-cold-source-export', 'hia-cold-source-export', 320, 1, 67108864),
 (1, 'orchestration', 'hia-source-contract', 'hia-source-contract', 320, 1, 67108864),
 (1, 'orchestration', 'hia-source-contract-manifest', 'hia-source-contract-manifest', 320, 1, 67108864),
 (1, 'orchestration', 'hia-cold-report-admit', 'hia-cold-report-admit', 320, 1, 67108864),
 (2, 'native-tools', 'artifact-008-cases_gate', 'roots/artifact-008-cases_gate', 320, 1, 67108864),
 (2, 'native-tools', 'artifact-010-check', 'roots/artifact-010-check', 320, 1, 67108864),
 (2, 'native-tools', 'artifact-012-linked_check', 'roots/artifact-012-linked_check', 320, 1, 67108864),
 (2, 'native-tools', 'artifact-013-linker', 'roots/artifact-013-linker', 320, 1, 67108864),
 (2,
  'native-tools',
  'artifact-014-owned_inventory',
  'roots/artifact-014-owned_inventory',
  320,
  1,
  67108864),
 (2, 'native-tools', 'artifact-015-util', 'roots/artifact-015-util', 320, 1, 67108864),
 (2, 'native-tools', 'artifact-020-structure', 'roots/artifact-020-structure', 320, 1, 67108864),
 (2, 'native-tools', 'artifact-023-word_source', 'roots/artifact-023-word_source', 320, 1, 67108864),
 (2, 'native-tools', 'artifact-027-mutate', 'roots/artifact-027-mutate', 320, 1, 67108864),
 (2, 'native-tools', 'artifact-028-alpha_tool', 'roots/artifact-028-alpha_tool', 320, 1, 67108864),
 (2,
  'native-tools',
  'artifact-042-observer_linker',
  'roots/artifact-042-observer_linker',
  320,
  1,
  67108864),
 (2,
  'native-tools',
  'artifact-044-export_inventory',
  'roots/artifact-044-export_inventory',
  320,
  1,
  67108864),
 (2,
  'native-tools',
  'artifact-045-general_linker',
  'roots/artifact-045-general_linker',
  320,
  1,
  67108864),
 (2,
  'native-tools',
  'artifact-047-allocator_bundle',
  'roots/artifact-047-allocator_bundle',
  320,
  1,
  67108864),
 (2,
  'native-tools',
  'artifact-048-allocator_bind',
  'roots/artifact-048-allocator_bind',
  320,
  1,
  67108864),
 (2,
  'native-tools',
  'artifact-050-allocator_gate',
  'roots/artifact-050-allocator_gate',
  320,
  1,
  67108864),
 (2, 'native-tools', 'artifact-051-fault', 'roots/artifact-051-fault', 320, 1, 67108864),
 (2,
  'native-tools',
  'artifact-006-reference_packet',
  'roots/artifact-006-reference_packet',
  320,
  1,
  67108864),
 (2,
  'native-tools',
  'artifact-032-reference_packet_30m',
  'roots/artifact-032-reference_packet_30m',
  320,
  1,
  67108864),
 (2, 'native-tools', 'artifact-009-observer', 'roots/artifact-009-observer', 320, 1, 67108864),
 (2,
  'native-tools',
  'artifact-031-linked_packer_root',
  'roots/artifact-031-linked_packer_root',
  320,
  1,
  67108864),
 (2,
  'native-tools',
  'artifact-011-linked_observer',
  'roots/artifact-011-linked_observer',
  320,
  1,
  67108864),
 (2,
  'native-tools',
  'artifact-049-allocator_observer',
  'roots/artifact-049-allocator_observer',
  320,
  1,
  67108864),
 (2,
  'native-tools',
  'artifact-052-export_observer',
  'roots/artifact-052-export_observer',
  320,
  1,
  67108864),
 (2,
  'native-tools',
  'artifact-046-allocator_policy',
  'roots/artifact-046-allocator_policy',
  256,
  1,
  67108864),
 (3, 'complete-vms', 'artifact-007-vm', 'roots/artifact-007-vm', 320, 1, 67108864),
 (3, 'complete-vms', 'artifact-033-vm_30m', 'roots/artifact-033-vm_30m', 320, 1, 67108864),
 (6, 'descriptor-and-entries', 'cold-bundle.hiadat', 'cold-bundle.hiadat', 256, 1, 67108864),
 (6, 'descriptor-and-entries', 'hia-cold', 'hia-cold', 320, 1, 67108864),
 (6, 'descriptor-and-entries', 'hia-cold-build', 'hia-cold-build', 320, 1, 67108864),
 (6, 'descriptor-and-entries', 'hia-source-bootstrap', 'hia-source-bootstrap', 320, 1, 67108864))
EXECUTED_SOURCE = Path(__file__).read_bytes()

BUILD_PLAN_PIN = (71211, 'e5e8b0b045f8fba128ffc4956a84044514cc1c1dcef16ed0f549ab68d9743108')
PROFILE_RESOURCE = 'docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json'
TOOL_CATALOG = 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'
TOOL_CATALOG_PIN = (237692, '5fa3f5dd168df0eb4c3017df5326d916da0983ccc70c9ad2f4d862bb9913ca68')


def require(value, message):
    if not value:
        raise ValueError('current composition canonical: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable bytes required')
    return len(raw), sha256(raw).hexdigest()


def _json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate JSON field')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique)


def _native_profile(read):
    value = {'schema': 'hepta.hia.agent.installed-contract-profile.v1',
             'profile': 'native-c703-v1', 'catalog_sha256': TOOL_CATALOG_PIN[1]}
    expected = (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode()
    require(read(PROFILE_RESOURCE) == expected, 'fixed installed native-c703 profile required')
    require(pin(read(TOOL_CATALOG)) == TOOL_CATALOG_PIN, 'complete native-c703 catalog differs')


def metadata_predecessor(raw):
    """Four named digest comparisons only; never a current source supplier."""
    require(pin(raw) == METADATA_PIN, 'complete current metadata differs')
    value = _json(raw)
    rows = value['native_cold_qualification']['phase_plan_catalog']
    require(type(rows) is list and len(rows) == 60, 'complete sixty-phase catalog required')
    for index, previous, current in METADATA_RELATION:
        require(rows[index]['plan_sha256'] == current, 'named current phase differs')
        rows[index]['plan_sha256'] = previous
    before = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    require(pin(before) == PREVIOUS_METADATA_PIN, 'complete retained metadata inverse differs')
    for index, previous, current in METADATA_RELATION:
        require(rows[index]['plan_sha256'] == previous, 'named retained phase differs')
        rows[index]['plan_sha256'] = current
    require((json.dumps(value, indent=2, sort_keys=True) + '\n').encode() == raw,
            'complete current metadata forward differs')
    return before


def check_inventory(raw, report, tools):
    """Bind all installed names; the retained reader checks actual full bytes."""
    require(pin(raw) == BUILD_PLAN_PIN, 'complete current build plan differs')
    plan = _json(raw)
    require(type(plan['stages']) is list and len(plan['stages']) == 7,
            'original seven construction stages required')
    rows = []
    for index, stage in enumerate(plan['stages']):
        require(type(stage['id']) is int and stage['id'] == index,
                'ordered construction stage identity differs')
        for row in stage['publications']:
            require(type(row['flags']) is int and row['flags'] in (0, 1),
                    'exact construction publication flag required')
            if row['flags'] == 1:
                rows.append((index, stage['name'], row['name'], row['path'],
                             row['mode'], row['flags'], row['max_bytes']))
    require(tuple(rows) == INSTALLED and len(rows) == 48,
            'complete current forty-eight publication relationship differs')
    top = tuple((row['name'], row['path'], row['mode'], row['flags'], row['max_bytes'])
                for row in plan['publications'] if row['flags'] == 1)
    require(top == tuple(row[2:] for row in INSTALLED),
            'top-level and stage installed publication inventories differ')
    names = {row[3] for row in INSTALLED}
    require(len(names) == 48 and type(tools) is dict and set(tools) == names
            and type(report) is dict and type(report.get('installed_count')) is int
            and report['installed_count'] == 48 and type(report.get('installed')) is dict
            and report['installed'] == tools, 'actual complete installed products differ')
    for row in INSTALLED:
        product = tools[row[3]]
        require(type(product) is dict and set(product) == {'bytes', 'sha256'}
                and type(product['bytes']) is int and 0 < product['bytes'] <= row[6]
                and type(product['sha256']) is str and len(product['sha256']) == 64
                and all(c in '0123456789abcdef' for c in product['sha256']),
                'complete actual installed product pin differs: ' + row[3])
    return True


def _shape(node):
    return ast.dump(node, include_attributes=False)


def _replace(tree, old, new):
    expected, count = _shape(old), 0
    class Replace(ast.NodeTransformer):
        def visit(self, node):
            nonlocal count
            if _shape(node) == expected:
                count += 1
                return ast.copy_location(deepcopy(new), node)
            return super().visit(node)
    result = Replace().visit(tree)
    require(count == 1, 'one complete named AST node required')
    return result


def _program(raw, edits):
    original, current = ast.parse(raw), ast.parse(raw)
    for old, new in edits:
        current = _replace(current, old, new)
    inverse = deepcopy(current)
    for old, new in reversed(edits):
        inverse = _replace(inverse, new, old)
    require(_shape(inverse) == _shape(original), 'complete original program inverse differs')
    return ast.fix_missing_locations(current)


def _definition(tree, name):
    values = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    require(len(values) == 1, 'one original function required: ' + name)
    return values[0]


def _assignment(tree, name, value):
    values = [n for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1
              and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name]
    require(len(values) == 1, 'one original assignment required: ' + name)
    return values[0], ast.parse(name + ' = ' + repr(value)).body[0]


def _counts(function, old, new, count):
    values = [n for n in ast.walk(function) if isinstance(n, ast.Constant)
              and type(n.value) is int and n.value == old]
    require(len(values) == count, 'named original count inventory differs')
    for value in values:
        value.value = new


def binding_program(raw):
    require(pin(raw) == SOURCE_PINS[BINDER], 'complete retained binding source differs')
    tree = ast.parse(raw)
    edits = [_assignment(tree, name, value) for name, value in (
        ('SELF', SELF), ('TEST', TEST), ('PROFILE', PROFILE),
        ('SCHEMA', SCHEMA), ('RECEIPT', RECEIPT))]
    for name, sources, products in (('report_scopes', 3, 2), ('check_bootstrap', 1, 1), ('bind', 1, 0)):
        old = _definition(tree, name)
        new = deepcopy(old)
        _counts(new, 1884, 1913, sources)
        _counts(new, 51, 48, products)
        if name == 'report_scopes':
            new.body.append(ast.parse('_current_report_profiles(documents)').body[0])
        elif name == 'check_bootstrap':
            require(isinstance(new.body[-1], ast.Return), 'retained bootstrap return differs')
            new.body.insert(-1, ast.parse(
                "_current_installed_inventory(source, documents['build'], tools)").body[0])
        edits.append((old, new))
    for name, body in (
        ('modules', 'def modules():\n    return _current_modules()'),
        ('checked_readers', 'def checked_readers(m, read):\n    return _current_checked_readers(m, read)'),
    ):
        edits.append((_definition(tree, name), ast.parse(body).body[0]))
    return _program(raw, edits)


def _statement(tree, expected):
    hits = []
    for parent in ast.walk(tree):
        for _, values in ast.iter_fields(parent):
            if type(values) is list:
                for index, node in enumerate(values):
                    if isinstance(node, ast.stmt) and _shape(node) == _shape(expected):
                        hits.append((values, index))
    require(len(hits) == 1, 'one complete retained statement required')
    return hits[0]


def export_program(raw):
    require(pin(raw) == SOURCE_PINS[EXPORT], 'complete retained export source differs')
    original, selected = ast.parse(raw), ast.parse(raw)
    edits = []
    def change(before, after):
        old, new = ast.parse(before).body, ast.parse(after).body
        require(len(old) == 1, 'one retained export statement required')
        body, index = _statement(selected, old[0])
        body[index:index + 1] = deepcopy(new)
        edits.append((old, new))
    change('args = parser.parse_args()',
           "parser.add_argument('--source-profile', choices=(" + repr(PROFILE) + ",), required=True)\n"
           'args = parser.parse_args()')
    change("selected.read('tools/export_hia_native_cold_bootstrap.py')",
           "selected.read('tools/export_hia_native_cold_bootstrap.py')\n_current_export_sources(selected)")
    change("git(source.root, 'merge-base', '--is-ancestor', base, source.head)",
           "git(source.root, 'merge-base', '--is-ancestor', base, source.head)\n"
           '_current_preparation_selection(source, prep)')
    change("need(prep['qualification_nodes'] == reviewed_preparation_metadata(metadata_raw),\n"
           "     'preparation node count differs from its complete reviewed catalog')",
           "need(prep['qualification_nodes'] == _current_metadata(metadata_raw),\n"
           "     'preparation node count differs from its complete reviewed catalog')")
    change("need(tuple(exported) == BOOTSTRAP_NAMES, 'exported bootstrap domain differs')",
           "need(tuple(exported) == BOOTSTRAP_NAMES, 'exported bootstrap domain differs')\n"
           '_current_installed_inventory(selected, construction, tools)\n'
           "report['source_profile'] = " + repr(PROFILE))
    restored = deepcopy(selected)
    for old, new in reversed(edits):
        body, index = _statement(restored, new[0])
        require([_shape(n) for n in body[index:index + len(new)]] == [_shape(n) for n in new],
                'complete selected export sequence differs')
        body[index:index + len(new)] = deepcopy(old)
    require(_shape(restored) == _shape(original), 'complete original export inverse differs')
    return ast.fix_missing_locations(selected)


def expected_calls(root, producer):
    authority = str(root / AUTHORITY)
    worker = 'tools.generate_hia_native_worker_sources'
    phases = 'tools.generate_hia_cold_source_phase_plans'
    arguments = ['--native-source-authority', authority, '--ndu-profile',
                 NORMAL_PROFILES['ndu_construction_profile']]
    return (
        ('release-source-dependencies', 'tools.hia_native_release_dependencies', ['--check-source-files']),
        ('release-stage-recipes', 'tools.generate_hia_release_stage_recipes', []),
        ('worker-native-authority', worker, arguments),
        ('source-qualification-phases', phases, ['--source', str(root)]),
        ('native-contract-producer', None, [producer]),
        ('worker-native-authority-check', worker, [*arguments, '--check']),
        ('source_release_cold_admit-check', 'tools.generate_hia_source_release_cold_admit',
            ['--contract-root', str(root), '--native-source-authority', authority, '--check']),
        ('cold_report_admit-check', 'tools.generate_hia_cold_report_admit',
            ['--contract-root', str(root), '--native-source-authority', authority, '--check']),
        ('release-stage-recipes-check', 'tools.generate_hia_release_stage_recipes', ['--check']),
        ('source-qualification-phases-check', phases, ['--source', str(root), '--check']),
        ('release-contract-check', 'tools.generate_hia_selfhost_contract', ['--check']),
    )


def check_calls(root, prep):
    for name, value in NORMAL_PROFILES.items():
        require(prep.get(name) == value, 'actual normal preparation profile differs: ' + name)
    require(not any(name in prep for name in (
        'borrowed_u64_successor', 'scalar_workspace_source_successor', 'unified_runtime_source_successor')),
        'current normal preparation cannot impersonate a retained selection receipt')
    calls = prep.get('calls')
    expected = expected_calls(root, prep['native_producer']['path'])
    require(type(calls) is list and len(calls) == len(expected) == 11,
            'complete eleven normal calls required')
    interpreters = set()
    for row, (label, module, arguments) in zip(calls, expected):
        require(type(row) is dict and row.get('label') == label
                and type(row.get('returncode')) is int and row['returncode'] == 0,
                'actual normal call order or outcome differs')
        argv = row.get('argv')
        require(type(argv) is list and all(type(word) is str for word in argv),
                'actual normal argv differs')
        if module is None:
            require(argv == arguments, 'actual native producer differs')
        else:
            code = ('import sys,runpy;sys.path.insert(0,' + repr(str(root))
                    + ');sys.argv=[' + repr(module) + ']+ ' + repr(arguments)
                    + ';runpy.run_module(' + repr(module) + ",run_name='__main__')")
            require(len(argv) == 5 and Path(argv[0]).is_absolute()
                    and argv[1:] == ['-I', '-B', '-c', code],
                    'actual isolated normal author differs: ' + label)
            interpreters.add(argv[0])
        owner = row.get('process_ownership')
        cleanup = owner.get('cleanup') if type(owner) is dict else None
        require(type(owner) is dict and owner.get('qualification_seconds') == (30 if module is None else 120)
                and owner.get('cleanup_seconds') == 3 and owner.get('returncode') == 0
                and owner.get('schema') == 'hepta.hia.selfhost-process-owner.v1'
                and owner.get('status') == 'OWNED_PROCESS_COMPLETED'
                and owner.get('timed_out') is False and owner.get('supervisor_returncode') == 0
                and owner.get('qualification_started') is True
                and owner.get('preparation_completed') is True
                and owner.get('exit_observed_before_deadline') is True
                and owner.get('event_overflow') is False
                and owner.get('historical_descendant_inventory_complete') is False
                and type(cleanup) is dict and cleanup.get('attempted') is True
                and cleanup.get('complete') is True and cleanup.get('deadline_exceeded') is False
                and cleanup.get('leader_reaped') is True and cleanup.get('observed_echild') is True
                and cleanup.get('remaining_direct_children') == [] and cleanup.get('errors') == [],
                'actual normal call owner or original deadline differs: ' + label)
    require(len(interpreters) == 1, 'normal preparation used inconsistent interpreters')


def _code_shape(code):
    require(type(code) is CodeType, 'loaded code required')
    return (code.co_argcount, code.co_posonlyargcount, code.co_kwonlyargcount,
            code.co_nlocals, code.co_stacksize, code.co_flags, code.co_code,
            tuple(_code_shape(x) if type(x) is CodeType else x for x in code.co_consts),
            code.co_names, code.co_varnames, code.co_freevars, code.co_cellvars,
            code.co_exceptiontable)


def _same_data(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) in (tuple, list):
        return len(actual) == len(expected) and all(_same_data(a, b) for a, b in zip(actual, expected))
    if type(expected) is dict:
        return tuple(actual) == tuple(expected) and all(_same_data(actual[k], v) for k, v in expected.items())
    return actual == expected


def _loaded_functions(module, raw):
    namespace = vars(module)
    code = compile(raw, str(ROOT / SELF), 'exec', dont_inherit=True, optimize=0)
    codes = {x.co_name: x for x in code.co_consts if type(x) is CodeType}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.FunctionDef):
            pairs = [(namespace.get(node.name), codes[node.name], node)]
        elif isinstance(node, ast.ClassDef):
            cls = namespace.get(node.name)
            require(type(cls) is type, 'loaded selector class differs')
            methods = {x.co_name: x for x in codes[node.name].co_consts if type(x) is CodeType}
            pairs = [(vars(cls).get(n.name), methods[n.name], n)
                     for n in node.body if isinstance(n, ast.FunctionDef)]
        else:
            continue
        for actual, expected, definition in pairs:
            defaults = tuple(ast.literal_eval(n) for n in definition.args.defaults) or None
            kwdefaults = {n.arg: ast.literal_eval(v) for n, v in
                          zip(definition.args.kwonlyargs, definition.args.kw_defaults) if v is not None} or None
            require(type(actual) is FunctionType and actual.__globals__ is namespace
                    and actual.__closure__ is None and _same_data(actual.__defaults__, defaults)
                    and _same_data(actual.__kwdefaults__, kwdefaults)
                    and _code_shape(actual.__code__) == _code_shape(expected),
                    'loaded selector function, defaults or globals differ: ' + definition.name)
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                expected = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                continue
            require(_same_data(namespace.get(node.targets[0].id), expected),
                    'loaded selector constant differs: ' + node.targets[0].id)


class _ExecutionNamespace:
    def __init__(self, namespace):
        self.__dict__ = namespace


class _ViewGuard:
    """Retain the same private view, bindings, values and function objects."""
    def __init__(self, view):
        self.view = view
        self.namespace = vars(view)
        self.names = tuple(self.namespace)
        self.values = dict(self.namespace)
        self.functions = {}
        self.data = {}
        self.classes = []
        for name, value in self.values.items():
            if type(value) is FunctionType:
                self.functions[name] = (value.__code__, value.__globals__, value.__defaults__,
                                        deepcopy(value.__kwdefaults__), value.__closure__)
            if name != '__builtins__' and type(value) in (dict, list, tuple, set):
                self.data[name] = deepcopy(value)
            if type(value) is type and value.__module__ == self.values.get('__name__'):
                self.classes.append(_ViewGuard(value))

    def verify(self):
        actual = vars(self.view)
        require((type(self.view) is type or actual is self.namespace)
                and tuple(actual) == self.names,
                'private view identity or complete attribute domain differs')
        for name, value in self.values.items():
            require(actual[name] is value, 'private view binding replaced: ' + name)
        for name, value in self.data.items():
            require(_same_data(self.namespace[name], value), 'private view data changed: ' + name)
        for name, expected in self.functions.items():
            actual = self.namespace[name]
            require(actual.__code__ is expected[0] and actual.__globals__ is expected[1]
                    and actual.__defaults__ == expected[2] and actual.__kwdefaults__ == expected[3]
                    and actual.__closure__ is expected[4], 'private function changed: ' + name)
        for guard in self.classes:
            guard.verify()


class _Selection:
    def __init__(self, profile):
        require(profile == PROFILE, 'unknown explicit canonical profile')
        require(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0,
                'isolated Python -I -B with assertions required')
        from tools import bind_hia_scalar_workspace_delivery as previous
        self.previous = previous
        self.original = previous.modules()
        self.retained = self.original.retained
        self.identity = self.retained.git_identity(ROOT)
        require(self.identity['tracked_status'] == '', 'exact clean current source required')
        self.capture = self.retained.Capture()
        self.source = self.retained.Source(ROOT, self.identity['head'], self.capture)
        self.source_classes = {self.retained.Source: self.retained.Capture}
        self.captures = [self.capture]
        self.guards = []
        self.readers = self.original
        self.own = _ExecutionNamespace(globals())
        try:
            self.check_sources(self.source)
            previous.checked_readers(self.original, self.source.read)
            self.check_loaded()
        except BaseException as error:
            try:
                self.capture.verify()
                require(self.retained.git_identity(ROOT) == self.identity,
                        'source changed during rejected selection')
            except BaseException as after:
                error.add_note('rejected selection postflight also failed: ' + repr(after))
            raise

    def check_loaded(self):
        require(Path(__file__).resolve(strict=True) == ROOT / SELF
                and self.source.read(SELF) == EXECUTED_SOURCE, 'executing selector bytes differ')
        _loaded_functions(self.own, EXECUTED_SOURCE)
        self.previous.checked_readers(self.original, self.source.read)
        for guard in self.guards:
            guard.verify()

    def check_sources(self, source):
        require(type(source) in self.source_classes
                and type(source.capture) is self.source_classes[type(source)]
                and source.root == ROOT and source.head == self.identity['head'],
                'physical current source identity differs')
        if not any(source.capture is old for old in self.captures):
            self.captures.append(source.capture)
        require(source.read(SELF) == EXECUTED_SOURCE, 'selector is not the committed current source')
        source.read(TEST)
        declarations = self.original.export.preparation._source_files(
            source.read('tools/hia_selfhost_contract.py'))
        manifest = source.read('MANIFEST.in').decode().splitlines()
        require(all(declarations.count(name) == 1 and manifest.count('include ' + name) == 1
                    for name in (SELF, TEST)), 'new reader and controls must be registered exactly once')
        for name, expected in SOURCE_PINS.items():
            require(pin(source.read(name)) == expected, 'complete original reader differs: ' + name)
        _native_profile(source.read)
        authority_raw = source.read(AUTHORITY)
        require(pin(authority_raw) == AUTHORITY_PIN, 'fixed actual authority bytes differ')
        authority = _json(authority_raw)
        paths = authority['paths']
        require(authority.get('schema') == 'hepta.hia.native-source-authority.v1'
                and type(paths) is list and paths == sorted(set(paths)) and len(paths) == 1913
                and CONTRACT in paths, 'complete explicit authority domain differs')
        files = _json(source.read(COLD_FILES))
        require(files.get('schema') == 'hepta.hia.native-source-files.v1'
                and files.get('mode') == 'native_only'
                and files.get('files') == [name for name in paths if name != CONTRACT],
                'complete current 1912-file inventory differs')
        contract = _json(source.read(CONTRACT))
        current = contract['source_identity']['files']
        require(type(current) is dict and set(current) == set(paths) - {CONTRACT},
                'actual current source contract domain differs')
        for name in paths:
            raw = source.read(name)
            require(name == CONTRACT or sha256(raw).hexdigest() == current[name],
                    'actual current native source differs: ' + name)
        require(pin(source.read(CATALOG)) == CATALOG_PIN, 'complete current phase catalog differs')
        metadata_predecessor(source.read(METADATA))
        require(pin(source.read(BUILD_PLAN)) == BUILD_PLAN_PIN, 'complete current construction plan differs')

    def metadata(self, raw):
        require(raw == self.source.read(METADATA), 'metadata is not the captured current bytes')
        # Only this comparison receives the exact retained metadata. No source,
        # compiler, package or native product is supplied from its predecessor.
        return self.original.export.reviewed_metadata(metadata_predecessor(raw))

    def preparation(self, source, prep):
        self.check_sources(source)
        require(prep.get('base_commit') == source.head
                and prep.get('source_count') == 1913 and prep.get('changed_sources') == []
                and prep.get('changed_development_artifacts') == [],
                'canonical preparation must run on this final unchanged committed source')
        for name in (NORMAL, PROCESS):
            raw = source.read(name)
            require(pin(raw) == SOURCE_PINS[name]
                    and self.retained.git(source.root, 'show', prep['base_commit'] + ':' + name) == raw,
                    'normal producer source differs from its actual commit')
        check_calls(source.root, prep)

    def inventory(self, source, report, tools):
        require(source.root == ROOT and source.head == self.identity['head'],
                'installed inventory belongs to another source')
        return check_inventory(source.read(BUILD_PLAN), report, tools)

    def report_profiles(self, documents):
        require(documents['export'].get('source_profile') == PROFILE,
                'actual export did not select this profile')
        check_calls(ROOT, documents['preparation'])

    def modules(self):
        self.check_loaded()
        return self.readers

    def checked_readers(self, modules, read):
        require(modules is self.readers, 'private module view replaced')
        # Preserve the complete old six-reader and loaded-function checks on
        # their real original modules. The explicit adapter is checked below.
        self.previous.checked_readers(self.original, read)
        self.check_loaded()
        require(read(SELF) == EXECUTED_SOURCE, 'actual selected observer differs')

    def program(self, mode):
        require(mode in ('--export', '--bind'), 'unknown canonical operation')
        self.check_loaded()
        if mode == '--export':
            raw = self.source.read(EXPORT)
            tree = export_program(raw)
            namespace = {'__name__': 'tools._current_composition_export', '__package__': 'tools',
                         '__file__': str(ROOT / EXPORT),
                         '_current_export_sources': self.check_sources,
                         '_current_preparation_selection': self.preparation,
                         '_current_metadata': self.metadata,
                         '_current_installed_inventory': self.inventory}
        else:
            adapter = SimpleNamespace(__file__=str(ROOT / SELF),
                retained=self.retained, preparation=self.original.export.preparation,
                check_executed_sources=self.check_sources,
                check_preparation_selection=self.preparation, reviewed_metadata=self.metadata)
            self.readers = SimpleNamespace(**vars(self.original))
            self.readers.export = adapter
            self.guards.extend((_ViewGuard(adapter), _ViewGuard(self.readers)))
            raw = self.source.read(BINDER)
            tree = binding_program(raw)
            namespace = {'__name__': 'tools._current_composition_binding', '__package__': 'tools',
                         '__file__': str(ROOT / SELF),
                         '_current_modules': self.modules,
                         '_current_checked_readers': self.checked_readers,
                         '_current_report_profiles': self.report_profiles,
                         '_current_installed_inventory': self.inventory}
        module = ModuleType(namespace['__name__'])
        vars(module).update(namespace)
        exec(compile(tree, str(ROOT / (EXPORT if mode == '--export' else SELF)),
                     'exec', dont_inherit=True, optimize=0), vars(module))
        if mode == '--export':
            self.source_classes[module.Source] = module.Capture
        self.guards.append(_ViewGuard(module))
        self.check_loaded()
        return module

    def verify(self):
        errors = []
        try:
            self.check_loaded()
        except BaseException as error:
            errors.append(error)
        for capture in self.captures:
            try:
                capture.verify()
            except BaseException as error:
                errors.append(error)
        try:
            require(self.retained.git_identity(ROOT) == self.identity,
                    'actual source changed during canonical readback')
        except BaseException as error:
            errors.append(error)
        if errors:
            for error in errors[1:]:
                errors[0].add_note('additional postflight failure: ' + repr(error))
            raise errors[0]


def main():
    mode = sys.argv[1:2]
    require(mode in (['--export'], ['--bind']), 'explicit --export or --bind required')
    arguments = sys.argv[2:]
    require(arguments.count('--source-profile') == 1, 'one explicit current profile required')
    index = arguments.index('--source-profile')
    require(index + 1 < len(arguments) and arguments[index + 1] == PROFILE,
            'unknown explicit canonical profile')
    selected = _Selection(PROFILE)
    old = sys.argv
    error = None
    try:
        program = selected.program(mode[0])
        sys.argv = [old[0], *arguments]
        return program.main()
    except BaseException as exc:
        error = exc
        raise
    finally:
        sys.argv = old
        try:
            selected.verify()
        except BaseException as after:
            if error is None:
                raise
            error.add_note('canonical source postflight also failed: ' + repr(after))


if __name__ == '__main__':
    main()
