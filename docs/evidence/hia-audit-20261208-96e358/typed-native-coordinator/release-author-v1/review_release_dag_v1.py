"""Read fixed source/recipe bytes only; never import authors or run a DAG."""
from pathlib import Path
import ast
import collections
import hashlib
import json
import struct

ROOT = Path('/home/agent/hia-release-coordinator-dev-96e358/repository')
OUT = Path(__file__).resolve().parent


def pin(name):
    raw = (ROOT / name).read_bytes()
    return {'path': name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}, raw


def main():
    names = [
        'tools/generate_hia_typed_native_coordinator_release.py',
        'tests/test_hia_typed_native_coordinator_release.py',
        'examples/hia_bootstrap/release_stage_typed_coordinator_v6.hiastd',
        'tools/generate_hia_release_collection_release.py',
        'tools/generate_hia_native_controller_release.py',
        'tools/generate_hia_release_core_recipe.py',
        'tools/generate_hia_release_stage_recipes.py',
        'tools/generate_hia_typed_native_coordinator.py',
        'hepta/hia_typed_native_coordinator.py',
        'tools/generate_hia_release_owner.py',
        'tools/hia_typed_native_coordinator.S',
        'examples/hia_bootstrap/typed_native_coordinator_packer.hepta',
    ]
    inputs = []
    raws = {}
    for name in names:
        item, raw = pin(name)
        inputs.append(item)
        raws[name] = raw
    assert inputs[0]['bytes'] == 6915
    assert inputs[1]['sha256'] == '854133189ab317cf50ca43a5f0c89a10e8eea3fcf92bed600e9319bd8295a8f9'
    b = raws[names[2]]
    assert hashlib.sha256(b).hexdigest() == '6130303de7fae78152f8f65bd0aaf237ff408967014335d3353cd0e1f0b9eb56'
    magic, count, publications = struct.unpack_from('<8s2Q', b)
    assert magic == b'HIASTD01' and count == 230 and publications == 1
    at = 24
    nodes, handles, captures = [], {}, {}
    expected_handle = 1
    reference_args = {2: (0,), 3: (0,), 4: (0,), 6: (0, 2), 7: (0,), 8: (0, 1), 9: (0,), 15: (0,), 17: (0,)}
    for index in range(count):
        assert at + 32 <= len(b)
        op, identity, na, nb = struct.unpack_from('<4Q', b, at)
        at += 32
        assert op in {1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 15, 16, 17}
        assert na <= 128 and at + 8 * na + nb <= len(b)
        args = struct.unpack_from('<' + 'Q' * na, b, at)
        at += 8 * na
        payload = b[at:at + nb]
        at += nb
        for arg in (args if op == 16 else tuple(args[i] for i in reference_args.get(op, ()))):
            assert arg in handles
        if op in (7, 8, 9):
            assert identity == 0
        else:
            assert identity == expected_handle
            expected_handle += 1
        node = {'index': index, 'operation': op, 'handle': identity, 'args': args, 'payload': payload}
        nodes.append(node)
        if identity:
            handles[identity] = node
        if op == 1:
            size, = struct.unpack_from('<Q', payload)
            offset, members = 8, []
            assert 1 <= size <= 128
            for unused in range(size):
                an, pn = struct.unpack_from('<2Q', payload, offset)
                offset += 16
                assert 1 <= an <= 127 and 1 <= pn <= 4095 and offset + an + pn <= len(payload)
                alias = payload[offset:offset + an].decode('ascii')
                offset += an
                path = payload[offset:offset + pn].decode('ascii')
                offset += pn
                assert not path.startswith('/') and '..' not in Path(path).parts
                members.append({'alias': alias, 'path': path})
            assert offset == len(payload) and len({m['alias'] for m in members}) == size
            captures[identity] = members
    assert at == len(b) and expected_handle - 1 == 170
    compiled = [n for n in nodes if n['operation'] == 2]
    assert len(compiled) == 2
    first_members, second_members = [captures[n['args'][0]] for n in compiled]
    assert first_members == second_members and len(first_members) == 10
    compile_paths = [m['path'] for m in first_members]
    source_paths = sorted(set(compile_paths) | {'tools/hia_typed_native_coordinator.S'})
    single_captures = [n for n in nodes if n['operation'] == 1 and len(captures[n['handle']]) == 1]
    assert len(single_captures) == 22
    assert [captures[n['handle']][0]['path'] for n in single_captures[:11]] == source_paths
    assert [captures[n['handle']][0]['path'] for n in single_captures[11:]] == source_paths
    comparisons = {n['args'] for n in nodes if n['operation'] == 8}
    def compared(a, c):
        return (a, c) in comparisons or (c, a) in comparisons
    picks = {}
    for n in nodes:
        if n['operation'] == 4:
            picks[n['args']] = n['handle']
    for ordinal in range(10):
        for mode in (0, 1):
            left_parent = compiled[0]['args'][0] if mode == 0 else compiled[0]['handle']
            right_parent = compiled[1]['args'][0] if mode == 0 else compiled[1]['handle']
            assert compared(picks[(left_parent, ordinal, mode)], picks[(right_parent, ordinal, mode)])
    for before, after in zip(single_captures[:11], single_captures[11:], strict=True):
        path = captures[before['handle']][0]['path']
        initial = picks[(before['handle'], 0, 0)]
        final = picks[(after['handle'], 0, 0)]
        if path in compile_paths:
            actual = picks[(compiled[0]['args'][0], compile_paths.index(path), 0)]
            assert compared(initial, actual) and compared(actual, final)
        else:
            assert compared(initial, final)
    imports = {n['payload'].decode('ascii'): n['handle'] for n in nodes if n['operation'] == 11}
    assert set(imports) == {'selfhost.image.bin', 'hia-nominal-constructor'}
    kits = [n for n in nodes if n['operation'] == 3]
    assert len(kits) == 1
    kit = kits[0]
    assert captures[kit['args'][0]][1] == {'alias': 'selfhost.hepta', 'path': 'examples/hia_bootstrap/selfhost.hepta'}
    assert compared(picks[(kit['handle'], 1, 1)], imports['selfhost.image.bin'])
    actual_nodes = [n for n in nodes if n['operation'] == 6 and n['args'][1] == 0]
    assert len(actual_nodes) == 1
    actual = actual_nodes[0]
    wire = handles[actual['args'][2]]
    assert wire['operation'] == 16 and len(wire['args']) == 16
    parts = [handles[h] for h in wire['args']]
    assert parts[0]['operation'] == 12 and parts[0]['payload'] == struct.pack('<8s3Q', b'HIATCP06', 6, 7, 4)
    assert parts[8]['operation'] == 12 and parts[8]['payload'] == bytes(40)
    for length, body in zip(parts[1:8], parts[9:16], strict=True):
        assert length['operation'] == 17 and length['args'] == (body['handle'],)
    role_paths = ['examples/hia_bootstrap/' + n + '.hepta' for n in (
        'core_chain_workspace_json', 'core_chain_workspace', 'core_module_graph',
        'core_chain_workspace_materializer', 'core_chain_workspace_projector', 'core_admission')]
    for path, n in zip(role_paths, parts[9:15], strict=True):
        assert n['handle'] == picks[(compiled[0]['handle'], compile_paths.index(path), 1)]
    assert parts[15]['handle'] == imports['hia-nominal-constructor']
    full_comparisons = [n for n in nodes if n['operation'] == 8 and actual['handle'] in n['args']]
    assert len(full_comparisons) == 1
    publication = nodes[-1]
    assert publication['operation'] == 7 and publication['payload'] == b'hia-typed-workspace-v6'
    assert publication['args'] == (actual['handle'], 0)
    assert full_comparisons[0]['index'] < single_captures[11]['index'] < publication['index']
    adapter_hash = [n for n in nodes if n['operation'] == 9]
    assert len(adapter_hash) == 1 and adapter_hash[0]['payload'] == hashlib.sha256(raws['tools/hia_typed_native_coordinator.S']).digest()
    test = ast.parse(raws[names[1]].decode())
    tests = [n.name for n in ast.walk(test) if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')]
    assert tests == ['test_distinct_widths_preserve_all_members_and_instruction_targets', 'test_original_maximum_roles_preserve_full_bytes_and_instruction_targets']
    result = {
        'schema': 'hepta.audit.runtime-release-coordinator-static-peer.v1',
        'status': 'PASS_STATIC', 'reviewer': '/root/runtime_agent_ndu',
        'inputs': inputs, 'independent_data_checks': {
            'complete_recipe_bytes': len(b), 'nodes': count, 'handles': len(handles),
            'operations': dict(sorted(collections.Counter(n['operation'] for n in nodes).items())),
            'all_node_record_extents_exact': True, 'all_used_handles_precede_use': True,
            'compiled_paths': compile_paths, 'source_paths': source_paths,
            'two_full_compilations_sources_and_images_paired': True,
            'six_roles_in_exact_wire_order': role_paths, 'wire_header_bytes': 128,
            'wire_magic': 'HIATCP06', 'wire_roles': 6, 'wire_stages': 7, 'nominal_profile': 4,
            'kit_compiler_image_compared_to_current_import': 'selfhost.image.bin',
            'nominal_import': 'hia-nominal-constructor',
            'adapter_source_sha256_literal_matches_actual_source': True,
            'complete_actual_expected_compare_precedes_all_terminal_recaptures': True,
            'all_11_direct_source_recaptures_precede_only_publication': True,
            'publication': 'hia-typed-workspace-v6', 'test_method_ids': tests,
        },
        'manual_source_review': {
            'full_primary_files': names[:3],
            'expected_prefix': 'The fixed author-produced ELF header+adapter is patched only at p_filesz/p_memsz (96/104), six declared e8 rel32 calls, one declared RIP-relative LEA, and the declared mov-edx nominal size. Instruction signatures, unique nonoverlapping holes, replacement widths and all remaining bytes are checked. Original 1 MiB role / 8 MiB nominal / 14 MiB+64 KiB envelope keep 32-bit fields within range.',
            'compiler_binding': 'compile_exact retains the original native compiler route for both compilations. checked_kit retains full policy/packer source+image comparisons. Recipe.kit compares the actual Kit selfhost image to current selfhost.image.bin. The native dag_execute uses the invocation compiler descriptors; no caller compiler path is added.',
            'source_and_import_scope': 'Native dag_capture/capture_row refuses a path missing from the current invocation pin map. The nominal import resolves the retained product registry or products already published in this invocation; there is no free nominal path in this recipe. Actual dependency registration/order and matching cold admission must still be established by the future full release execution.',
            'independent_comparison': 'The expected complete ELF is expressed using retained native literal/length/slice/concat/equality operations, independent of the HIA packer emission. The two existing data tests decode signed rel32 targets and full untouched prefix at distinct sizes and original maxima; this peer read them but did not rerun them.',
        },
        'scope_limits': {
            'author_or_assembler_executed_by_peer': False,
            'existing_two_tests_reexecuted_by_peer': False,
            'native_dag_or_generated_program_executed': False,
            'new_source_matching_cold_qualified': False,
            'production_capsule_qualified': False, 'worker_activated': False,
            'development_selection_is_production': False,
            'production_gap': 'Current selection schema explicitly requires new_source_cold_qualified=false and production_activated=false. This construction recipe publishes one executable; it does not construct the complete production capsule, source authority membership, registration/order, installation route, or external MCP qualification. Those contracts cannot be inferred from a development manifest or the two data tests.',
        },
        'blockers_found_in_reviewed_slice': [],
    }
    target = OUT / 'PEER-STATIC-REVIEW-v1.json'
    data = (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode()
    with target.open('xb') as stream:
        stream.write(data)
    print(json.dumps({'path': str(target), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'status': result['status']}))


if __name__ == '__main__':
    main()
