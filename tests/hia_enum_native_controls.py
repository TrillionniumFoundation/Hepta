"""Isolated actual enum HIA controls using complete retained original methods.

This observer selects bounded native images and the complete recorded source
domain. It is test machinery, not a workspace resolver or a runtime fallback.
"""
from __future__ import annotations
import ast
import copy
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import resource
import struct
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib


METHODS = (
    'test_enum_tag_is_counted_in_both_retained_flat_signature_limits',
    'test_v7_magic_and_schema_are_separate_from_unchanged_v6',
    'test_materializer_requires_complete_v7_reply_and_exact_occurrence_identities',
    'test_decoded_duplicate_fields_and_open_envelopes_are_rejected_before_type_owner',
)
CLASSES = ('TypedJsonRejected', 'NativeTypedJsonFacts', 'NativeTypedJsonMaterializer', 'NativeEnumWorkspace')
FUNCTIONS = ('_wire', '_frame', '_call', 'link_enum_workspace_json')


def main():
    if len(sys.argv) != 4 or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError('isolated current enum control request required')
    root, output = (Path(p).absolute() for p in sys.argv[1:3])
    sys.path.insert(0, str(root))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (170, 170))
    from tools.qualify_hia_borrowed_native import Custody, canonical, pin
    from tools.hia_retained_git_sources import read
    from tools.generate_hia_enum_history import COMMIT, FIXTURE, PATHS
    from tools.generate_hia_enum_release import ROLES
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from hepta.hia_core_admission_native import NativeCoreAdmission
    from hepta.hia_core_module_graph_native import NativeCoreModuleGraph
    from hepta.hia_typed_workspace_native import ERRORS as TYPE_ERRORS
    from hepta import hia_chain_workspace_json_native as chain
    from tests.hia_enum_workspace_cases import mixed_widths, width_case
    from tools.qualify_hia_scalar_helper_native import definitions
    held = Custody()
    raw = held.read(output / 'REQUEST.json')
    if sha256(raw).hexdigest() != sys.argv[3]:
        raise ValueError('complete enum control request differs')
    request = json.loads(raw)
    if set(request) != {'schema', 'images'} or request['schema'] != 'hepta.hia.enum-control-request.v1':
        raise ValueError('closed enum control request required')
    expected = {Path(p).stem for _, p in ROLES} | {
        'core_chain_workspace_json', 'core_chain_workspace', 'core_chain_workspace_materializer'}
    if set(request['images']) != expected:
        raise ValueError('complete current and v6 image set required')
    archive = read(held.read(root / FIXTURE), commit=COMMIT, paths=PATHS)
    if held.read(root / 'tests/hia_enum_workspace_cases.py') != archive['tests/hia_enum_workspace_cases.py']:
        raise ValueError('complete original enum cases changed')
    images = {}
    for stem, row in request['images'].items():
        if set(row) != {'path', 'bytes', 'sha256'}:
            raise ValueError('closed enum physical image binding required')
        body = held.read(row['path'])
        if pin(body) != {name: row[name] for name in ('bytes', 'sha256')}:
            raise ValueError('current enum image bytes differ')
        images[stem] = body
        held.read(root / ('examples/hia_bootstrap/' + stem + '.hepta'))
    for name in ('hepta/hia_program_selfhost.py', 'hepta/hia_selected_input.py',
                 'hepta/hia_json_preflight_native.py', 'hepta/hia_core_module_graph_native.py',
                 'hepta/hia_core_admission_native.py', 'hepta/hia_typed_workspace_native.py',
                 'hepta/hia_chain_workspace_json_native.py', 'tests/hia_enum_native_controls.py'):
        held.read(root / name)
    bindings = {'TYPE_SOURCE': 'core_enum_workspace', 'FACTS_SOURCE': 'core_enum_workspace_json',
        'MATERIAL_SOURCE': 'core_enum_workspace_materializer', 'GRAPH_SOURCE': 'core_module_graph',
        'PROJECT_SOURCE': 'core_chain_workspace_projector', 'CORE_SOURCE': 'core_admission'}
    scope = {'__name__': 'hepta._retained_enum_controls', '__package__': 'hepta',
        'ctypes': ctypes, 'sha256': sha256, 'struct': struct, 'NativeHiaJsonImage': NativeHiaJsonImage,
        'NativeCoreAdmission': NativeCoreAdmission, 'NativeCoreModuleGraph': NativeCoreModuleGraph,
        'NativeTypedJsonProjector': chain.NativeTypedJsonProjector, 'ORIGINAL_TYPE_ERRORS': TYPE_ERRORS,
        'MAX_BYTES': 8 << 20, 'STATE_BYTES': 128 << 20, 'FACTS_OUTPUT_BYTES': (16 << 20) + 4096,
        'TYPE_REPLY_BASE': 126 << 20, 'GRAPH_REPLY_BASE': 127 << 20,
        'SELECTOR_LIMIT': 32 + 128 * 16 + 128 * 96, 'HEADER': struct.Struct('<8s7Q')}
    scope.update({k: root / ('examples/hia_bootstrap/' + v + '.hepta') for k, v in bindings.items()})
    def unexpected_nominal(*args, **kwargs):
        raise AssertionError('these original finite controls must refuse before nominal admission')
    scope['lower_nominal'] = unexpected_nominal
    adapter = archive['hepta/hia_enum_workspace_json_native.py']
    nodes = [node for node in ast.parse(adapter).body
             if (isinstance(node, ast.ClassDef) and node.name in CLASSES)
             or (isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS)]
    if {node.name for node in nodes} != {*CLASSES, *FUNCTIONS} or len(nodes) != 8:
        raise ValueError('complete original opaque enum provider inventory differs')
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])),
                 '<complete-original-enum-test-providers>', 'exec'), scope)
    pipeline = SimpleNamespace(**scope)
    entries, mapped = [], []
    def image(stem, factory):
        body = images[stem]
        owner = factory(body, sha256(body).hexdigest())
        owner.admitted_source_sha256 = sha256(held.read(root / ('examples/hia_bootstrap/' + stem + '.hepta'))).hexdigest()
        original = owner._entry
        if not isinstance(original, ctypes._CFuncPtr):
            raise ValueError('actual native enum entry required')
        def observed(source, source_size, result, capacity, state, scratch):
            before = ctypes.string_at(source, source_size)
            initial = ctypes.string_at(result, capacity)
            status = int(original(source, source_size, result, capacity, state, scratch))
            full = ctypes.string_at(result, capacity)
            if ctypes.string_at(source, source_size) != before:
                raise ValueError('native enum owner changed complete input')
            label = str(len(entries) + 1) + '-' + stem
            packed = zlib.compress(full, 9)
            path = output / (label + '.output.zlib')
            path.write_bytes(packed)
            held.read(path)
            entries.append({'ordinal': len(entries) + 1, 'owner': stem, 'input': pin(before),
                'input_unchanged': True, 'initial_output': pin(initial), 'full_output': pin(full),
                'output_path': path.name, 'output_zlib': pin(packed), 'status_u32': status,
                'capacity': capacity, 'scratch': scratch, 'actual_native_entry': True})
            return status
        owner._entry = observed
        mapped.append(owner)
        return owner
    owners = {
        'native_facts': image('core_enum_workspace_json', pipeline.NativeTypedJsonFacts),
        'native_types': image('core_enum_workspace', pipeline.NativeEnumWorkspace),
        'native_functions': image('core_module_graph', NativeCoreModuleGraph),
        'native_materializer': image('core_enum_workspace_materializer', pipeline.NativeTypedJsonMaterializer),
        'native_projector': image('core_chain_workspace_projector', chain.NativeTypedJsonProjector),
        'native_admission': image('core_admission', NativeCoreAdmission),
    }
    old_types = image('core_chain_workspace', chain.NativeTypedWorkspace)
    old_facts = image('core_chain_workspace_json', chain.NativeTypedJsonFacts)
    original_chain = SimpleNamespace(TypedJsonRejected=chain.TypedJsonRejected,
        installed_chain_types=lambda p: old_types, installed_typed_json_facts=lambda p: old_facts)
    observations = []
    namespace = definitions(archive['tests/test_hia_enum_workspace_native.py'], ('wire', 'allocation'),
        {'json': json, 'struct': struct, 'ctypes': ctypes, 'copy': copy, 'sha256': sha256,
         'pipeline': pipeline, 'old_chain': original_chain, 'mixed_widths': mixed_widths,
         'width_case': width_case, 'OBSERVATIONS': observations, 'patch': patch,
         'COMPONENT': {'legacy_v6': {'framing': 'captured', 'types': 'captured', 'materializer': 'captured'}}})
    test_raw = archive['tests/test_hia_enum_workspace_native.py']
    cls = next(node for node in ast.parse(test_raw).body
               if isinstance(node, ast.ClassDef) and node.name == 'EnumWorkspaceNativeTests')
    selected = [node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name in METHODS]
    if {node.name for node in selected} != set(METHODS) or len(selected) != len(METHODS):
        raise ValueError('complete original enum method inventory differs')
    for module in tuple(sys.modules.values()):
        file = getattr(module, '__file__', None)
        if file is not None:
            path = Path(file).absolute()
            if path.is_relative_to(root) and path.suffix == '.py':
                held.read(path)
    case = unittest.TestCase()
    case.owners = owners
    completed_methods = []
    for method in selected:
        exec(compile(ast.fix_missing_locations(ast.Module(body=[method], type_ignores=[])),
                     '<complete-original-enum-method>', 'exec'), namespace)
        namespace[method.name](case)
        completed_methods.append({'method': method.name,
            'complete_ast_sha256': sha256(ast.dump(method, include_attributes=False).encode()).hexdigest(),
            'original_body_unchanged': True})
    held.verify()
    for owner in mapped:
        owner._mapping.close()
    result = {'schema': 'hepta.hia.enum-retained-native-controls.v1', 'passed': True,
        'source_commit': COMMIT, 'original_test_source': pin(test_raw),
        'methods': completed_methods, 'observations': observations, 'entries': entries,
        'source_and_artifact_terminal_custody_equal': True, 'custody': held.report(),
        'whole_original_suite_qualified': False, 'historical_qualification_transferred': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False}
    (output / 'REPORT.json').write_bytes(canonical(result))
    print(json.dumps({'passed': True, 'complete_original_methods': len(completed_methods),
                      'actual_native_entries': len(entries), 'report': pin(canonical(result))}), flush=True)


if __name__ == '__main__':
    main()
