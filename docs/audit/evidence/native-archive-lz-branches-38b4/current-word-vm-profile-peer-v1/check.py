"""Independent current VM caller source/data peer; imports no project code."""
from pathlib import Path
import ast
import copy
import gzip
import hashlib
import json
import struct

BASE = Path('/workspace/scratch/38b49c2e4241/native-continuation-001')
ROOT = BASE.parent / 'root-vm-current-profile-001/source'
OUT = Path(__file__).resolve().parent


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def literal(tree, name):
    return ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign)
                                 and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)))


def helper(index, name):
    alias = ('artifact-%03d-%s' % (index, name)).encode('ascii')
    path = b'roots/' + alias
    return struct.pack('<4Q', 0, len(alias), len(path), 0) + bytes(32) + alias.ljust(128, b'\0') + path.ljust(192, b'\0')


def main():
    source_map = {r['path']: r for r in json.loads(gzip.decompress(
        (BASE / 'fullcold-original-001/readback/members/observation/SOURCE_BEFORE.json.gz').read_bytes()))}
    tracked = {}
    def read(rel, expected=None):
        raw = (ROOT / rel).read_bytes()
        actual = pin(raw)
        if expected is not None:
            assert all(actual[k] == expected[k] for k in actual), rel
        tracked[rel] = actual
        return raw
    module = read('tools/hia_reference_word_current_cold_profile.py')
    assert pin(module)['git_blob'] == 'd9f7c03c801f7c882acfd0646ef39d23d22ded0c'
    tree = ast.parse(module)
    author = read('tools/generate_hia_cold_toolchain_build.py', source_map['tools/generate_hia_cold_toolchain_build.py'])
    assert (len(author), hashlib.sha256(author).hexdigest()) == literal(tree, 'AUTHOR_PIN')
    old_tree = ast.parse(author)
    rows = literal(tree, 'VM_ROWS')
    assert rows == ((56, 'reference_word_vm', 'cold_reference_word/owned_reference', 7, 'vm', 47),
                    (57, 'reference_word_vm_30m', 'cold_reference_word/cold_export_reference_vm', 33, 'vm_30m', 2))
    current_bundle = 'examples/hia_bootstrap/cold_reference_word_current/cold_bundle_recipe.hiadat'
    old_bundle = read('examples/hia_bootstrap/cold_bundle_recipe.hiadat', source_map['examples/hia_bootstrap/cold_bundle_recipe.hiadat'])
    new_bundle = read(current_bundle)
    assert (len(old_bundle), hashlib.sha256(old_bundle).hexdigest()) == literal(tree, 'BUNDLE_PIN')
    assert old_bundle[:8] == new_bundle[:8] == b'HIAQBT01'
    assert struct.unpack_from('<3Q', old_bundle, 16) == (56, 60, 907)
    assert struct.unpack_from('<3Q', new_bundle, 16) == (58, 60, 907)
    assert len(new_bundle) == len(old_bundle) + 768 == 256 + (58 + 60) * 384 + 907 * 288
    assert struct.unpack_from('<2Q', new_bundle, 96) == (len(new_bundle), len(new_bundle))
    assert old_bundle[256:256 + 56 * 384] == new_bundle[256:256 + 56 * 384]
    assert old_bundle[256 + 55 * 384:256 + 56 * 384] == helper(55, 'qualification_factory')
    for index, name, *_ in rows:
        assert new_bundle[256 + index * 384:256 + (index + 1) * 384] == helper(index, name)
    end = 256 + 56 * 384
    inverse = bytearray(new_bundle[:end] + new_bundle[end + 768:])
    struct.pack_into('<Q', inverse, 16, 56)
    struct.pack_into('<2Q', inverse, 96, len(inverse), len(inverse))
    start = 256 + (56 + 60) * 384
    changed = []
    counts = {'vm': 0, 'vm_30m': 0}
    for index in range(907):
        at = start + 288 * index
        kind, role, source, size = struct.unpack_from('<4Q', inverse, at)
        assert size <= 128
        alias = bytes(inverse[at + 160:at + 160 + size])
        old_record = old_bundle[at:at + 288]
        if old_record != inverse[at:at + 288]:
            matching = [row for row in rows if row[0] == role and row[4].encode() == alias]
            assert len(matching) == 1 and kind == 0
            item = matching[0]
            original_kind, original_role, original_source, original_size = struct.unpack_from('<4Q', old_record)
            assert (original_kind, original_role, original_source, original_size) == (kind, item[3], source, size)
            struct.pack_into('<Q', inverse, at + 8, item[3])
            assert inverse[at:at + 288] == old_record
            counts[item[4]] += 1
            changed.append(index)
    assert counts == {'vm': 47, 'vm_30m': 2} and len(changed) == 49
    assert bytes(inverse) == old_bundle
    phase_start_old, phase_start_new = 256 + 56 * 384, 256 + 58 * 384
    assert old_bundle[phase_start_old:phase_start_old + 60 * 384] == new_bundle[phase_start_new:phase_start_new + 60 * 384]
    factory_index = literal(old_tree, 'QUALIFICATION_FACTORY_BINDING')
    assert factory_index == 268 and factory_index not in changed
    factory = old_bundle[start + 288 * factory_index:start + 288 * (factory_index + 1)]
    assert struct.unpack_from('<4Q', factory) == (0, 55, 0, 7) and factory[160:167] == b'factory'
    # Independent forward construction exactly matches the actual current file.
    forward = bytearray(old_bundle[:end] + b''.join(helper(row[0], row[1]) for row in rows) + old_bundle[end:])
    struct.pack_into('<Q', forward, 16, 58)
    struct.pack_into('<2Q', forward, 96, len(forward), len(forward))
    start_new = 256 + (58 + 60) * 384
    for index in changed:
        at = start_new + index * 288
        role = struct.unpack_from('<Q', forward, at + 8)[0]
        mapping = {7: 56, 33: 57}
        struct.pack_into('<Q', forward, at + 8, mapping[role])
    assert bytes(forward) == new_bundle

    authority_raw = read('docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
    authority = json.loads(authority_raw)
    assert set(authority) == {'schema', 'paths'} and authority['paths'] == sorted(set(authority['paths']))
    assert len(authority['paths']) == 1914 and current_bundle in authority['paths']
    inverse_auth = (json.dumps(dict(authority, paths=[p for p in authority['paths'] if p != current_bundle]), indent=2) + '\n').encode()
    assert pin(inverse_auth) == {k: source_map['docs/HIA_NATIVE_SOURCE_AUTHORITY.json'][k] for k in pin(inverse_auth)}
    assert (len(inverse_auth), hashlib.sha256(inverse_auth).hexdigest()) == literal(tree, 'AUTHORITY_PIN')
    for rel in ('examples/hia_bootstrap/cold_reference_word/owned_reference.hepta',
                'examples/hia_bootstrap/cold_reference_word/cold_export_reference_vm.hepta',
                'examples/hia_bootstrap/owned_reference.hepta', 'examples/hia_bootstrap/cold_export_reference_vm.hepta'):
        assert rel in authority['paths']
        read(rel, source_map[rel])
    read('tools/hia_reference_word_access.py', source_map['tools/hia_reference_word_access.py'])

    prepare = read('tools/hia_native_cold_prepare.py')
    additions = literal(tree, 'PREPARE_ADDITIONS')
    assert len(additions) == 5
    inverse_prepare = prepare
    for addition in additions:
        raw = addition.encode()
        assert inverse_prepare.count(raw) == 1
        inverse_prepare = inverse_prepare.replace(raw, b'', 1)
    assert pin(inverse_prepare) == {k: source_map['tools/hia_native_cold_prepare.py'][k] for k in pin(inverse_prepare)}
    assert (len(inverse_prepare), hashlib.sha256(inverse_prepare).hexdigest()) == literal(tree, 'PREPARE_PIN')
    expected_additions = (
        '    parser.add_argument("--reference-vm-profile", choices=("current-guarded-word-v1",))\n',
        '    if args.reference_vm_profile is not None and (args.source_phase_profile != "current-source-length-frame-v1"\n'
        '            or args.qualification_factory_profile != "current-word-factory-v1"):\n'
        '        parser.error("current reference VM profile requires the current source-phase and factory profiles")\n',
        '    if args.reference_vm_profile is not None:\n        report["reference_vm_profile"] = args.reference_vm_profile\n',
        '        if args.reference_vm_profile is not None:\n            from tools.hia_reference_word_current_cold_profile import generate\n',
        '        if args.reference_vm_profile is not None:\n            from tools.hia_reference_word_current_cold_profile import CURRENT_BUNDLE\n'
        '            plan_output_names.add(CURRENT_BUNDLE)\n')
    assert additions == expected_additions
    old_functions = {n.name: ast.get_source_segment(inverse_prepare.decode(), n) for n in ast.parse(inverse_prepare).body if isinstance(n, ast.FunctionDef)}
    new_functions = {n.name: ast.get_source_segment(prepare.decode(), n) for n in ast.parse(prepare).body if isinstance(n, ast.FunctionDef)}
    assert old_functions.keys() == new_functions.keys() and old_functions['pin'] == new_functions['pin']
    assert new_functions['main'].replace(additions[0], '', 1).replace(additions[1], '', 1).replace(additions[2], '', 1).replace(additions[3], '', 1).replace(additions[4], '', 1) == old_functions['main']

    original_vm = next(n for n in old_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'stage_vms')
    original_vm_raw = ast.get_source_segment(author.decode(), original_vm).encode()
    assert b'p.word(projected, 0, int.from_bytes(b"HIAERW02", "little"))' in original_vm_raw
    assert b'p.word(projected, 56, 0)' in original_vm_raw
    transformed = copy.deepcopy(original_vm)
    transformed.name = 'append_current_reference_word_vms'
    transformed.args.args[0].arg = 's'
    transformed.body = transformed.body[1:]
    loop = next(n for n in transformed.body if isinstance(n, ast.For))
    loop.iter = ast.parse(repr(tuple(row[:3] for row in rows)), mode='eval').body
    new_vm_text = ast.unparse(ast.fix_missing_locations(transformed)).encode()
    assert b'p.word(projected, 56, 0)' in new_vm_text
    restored = copy.deepcopy(transformed)
    restored.name = original_vm.name
    restored.args = copy.deepcopy(original_vm.args)
    restored.body.insert(0, copy.deepcopy(original_vm.body[0]))
    next(n for n in restored.body if isinstance(n, ast.For)).iter = copy.deepcopy(next(n for n in original_vm.body if isinstance(n, ast.For)).iter)
    assert ast.dump(restored, include_attributes=False) == ast.dump(original_vm, include_attributes=False)
    # The producer implements precisely the same narrow AST changes; the
    # original whole author is pinned before extraction, so no alternate body
    # or custom native-call owner enters this serializer.
    append_source = ast.get_source_segment(module.decode(), next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'appended_vm_author'))
    for line in ('new = copy.deepcopy(old)', 'new.args.args[0].arg = "s"', 'new.body = new.body[1:]',
                 'repr(tuple(row[:3] for row in VM_ROWS))', 'scope = dict(vars(original))'):
        assert line in append_source
    graph = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'graph')
    graph_source = ast.get_source_segment(module.decode(), graph)
    assert 'original.stage_vms(build)\n    if current:\n        appended_vm_author()(build.stages[-1])' in graph_source
    assert 'original.stage_inventories(build, original.phase_sources(parent))' in graph_source
    assert 'all(len(stage.bindings) <= 64 for stage in build.stages)' in graph_source
    assert 'require(build.reference_bundle_uses == 1' in graph_source
    # No project import, producer main, graph serializer, native image or VM was
    # invoked during this peer. Actual generated plan checks belong to Root.
    for rel, expected in tracked.items():
        assert pin((ROOT / rel).read_bytes()) == expected, rel
    report = {
        'schema': 'hepta.current-word-vm-caller-independent-peer.v1', 'status': 'STATIC_SOURCE_AND_COMPLETE_RECIPE_PEER_GO',
        'source_parent': '27cf72205df9af0c740f13c1f54acc078ee2b0df', 'checked_files': tracked,
        'reader': pin(Path(__file__).read_bytes()), 'product_executed': False,
        'project_python_imported_or_executed': False, 'existing_author_full_bytes_unchanged': True,
        'parent_roots': 56, 'new_roots': [56, 57], 'phase_count': 60, 'total_bindings': 907,
        'changed_binding_counts': counts, 'changed_binding_indices': changed,
        'all_56_parent_root_records_exact': True, 'factory_root_55_and_binding_268_exact': True,
        'all_60_phase_records_exact': True, 'other_858_bindings_exact': True,
        'complete_recipe_forward_and_inverse_exact': True,
        'source_authority_old_paths': 1913, 'source_authority_new_paths': 1914,
        'only_source_authority_addition': current_bundle, 'authority_complete_inverse_exact': True,
        'original_vm_hia_and_guarded_vm_hia_all_fixed_source_bytes_equal': True,
        'original_vm_author': pin(original_vm_raw), 'stage_vm_complete_ast_inverse_exact': True,
        'stage_vm_original_header_and_offset_56_assertions_retained': True,
        'original_56_products_remain_constructed': True,
        'prepare_exactly_five_additions_and_full_inverse': True,
        'default_prepare_behavior_unchanged': True,
        'profile_requires_current_source_phase_and_factory': True,
        'original_owners_cleanup_budgets_and_stage_import_bound_unchanged': True,
        'whole_cold_qualified': False, 'native_compiler_or_runtime_qualification_added': False,
        'remaining': ['Root normal source graph and deterministic plan observations',
                      'Same-source ordinary preparation/construct/export/full-cold at unchanged limits'],
    }
    raw = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()
    (OUT / 'READBACK.json').write_bytes(raw)
    print(json.dumps({'status': report['status'], 'report': pin(raw), 'module': pin(module),
                      'prepare': pin(prepare), 'new_bundle': pin(new_bundle)}))


if __name__ == '__main__':
    main()
