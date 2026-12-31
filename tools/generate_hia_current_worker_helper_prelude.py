"""Author two independent current image/manifest release preludes.

The helper domain is the exact current HELPERS declaration. Machine-plan is
separate. Each stage double-compiles the real HIA, obtains manifests from the
current native HIAWMF04 framer, recaptures every input, and only then publishes.
This Python author emits data; it never claims native or installation success.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import struct

from tools import hia_current_worker_manifest as manifest
from tools.hia_release_prelude_recipe import PreludeRecipe, decode_prelude
from tools.hia_release_source_plan import read_regular, write_author_output

ROOT = Path(__file__).resolve().parents[1]
BOOT = 'examples/hia_bootstrap/'
AUTHOR = 'tools/generate_hia_current_worker_helper_prelude.py'
DECLARATION = 'hepta/hia_native_helpers.py'
PLAN_DECLARATION = 'hepta/hia_machine_plan_native.py'
KINDS = ('helpers', 'machine-plan')
OUTPUT_SCHEMA = 'hepta.hia.current-worker-prelude-image-manifest.v1'
DEFINITION_SCHEMA = 'hepta.hia.current-worker-prelude-image-definition.v1'
STAGES = {'helpers': BOOT + 'release_stage_current_worker_helpers.hiastd',
          'machine-plan': BOOT + 'release_stage_current_machine_plan.hiastd'}
STEMS = {'helpers': 'current_worker_helper_manifest',
         'machine-plan': 'current_machine_plan_manifest'}
ENGINE_PATHS = (
    'tools/hia_current_worker_manifest.py',
    'tools/generate_hia_current_worker_capsule_recipes.py',
    'tools/hia_native_worker_recipe.py',
    'tools/hia_native_worker_capsule_roles.py',
    'tools/hia_release_prelude_recipe.py',
    'tools/hia_release_source_plan.py',
    'tools/generate_hia_native_filter.py',
    'tools/generate_hia_direct_load_plan.py',
    'tools/generate_hia_selfhost.py',
    'tools/generate_hia_sha256.py',
    'tools/generate_hia_sha256_stream.py',
    'tools/hia_current_worker_continuation_frontend.py',
    'hepta/hia_agent_assembly.py',
    AUTHOR,
)
COMPILE_BASE = (BOOT + 'selfhost.hepta', BOOT + 'source_build_packer.hepta',
                BOOT + 'native_filter_wide_packer.hepta')


def kind_paths(kind):
    if kind not in KINDS:
        raise ValueError('closed helper or independent machine-plan kind required')
    stem = STEMS[kind]
    return {'source': BOOT + 'source_' + stem + '.hepta',
            'table': BOOT + stem + '_tables.hiastd',
            'definition': 'docs/' + stem.upper() + '.json', 'stage': STAGES[kind]}


def assigned(tree, name):
    values = [n.value for n in tree.body if isinstance(n, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    if len(values) != 1:
        raise ValueError('one complete declaration required: ' + name)
    return values[0]


def literal(tree, name):
    try:
        return ast.literal_eval(assigned(tree, name))
    except (TypeError, SyntaxError, ValueError) as exc:
        raise ValueError('literal declaration required: ' + name) from exc


def helper_declarations(raw):
    if type(raw) is not bytes:
        raise ValueError('complete helper declaration bytes required')
    tree = ast.parse(raw)
    node = assigned(tree, 'HELPERS')
    if (not isinstance(node, ast.Dict) or any(not isinstance(k, ast.Constant) for k in node.keys)
            or len({k.value for k in node.keys}) != len(node.keys)):
        raise ValueError('unique literal helper selectors required')
    value = literal(tree, 'HELPERS')
    if type(value) is not dict or len(value) != 29:
        raise ValueError('exact current 29-helper domain required')
    rows = []
    for selector, declaration in value.items():
        if (type(selector) is not str or re.fullmatch(r'HEPTA_HIA_[A-Z0-9_]+_MANIFEST', selector) is None
                or type(declaration) is not tuple or len(declaration) != 2
                or any(type(x) is not str for x in declaration)
                or re.fullmatch(r'hia_[a-z0-9_]+', declaration[0]) is None
                or re.fullmatch(r'Native[A-Za-z0-9]+', declaration[1]) is None):
            raise ValueError('ordered current helper declarations differ')
        rows.append((selector, 'hepta.' + declaration[0], declaration[1]))
    if any(len({row[i] for row in rows}) != len(rows) for i in (0, 1, 2)):
        raise ValueError('duplicate helper selector, module or public class')
    return tuple(rows)


def source_declaration(raw, selector, module, class_name, role, *, machine=False):
    tree = ast.parse(raw)
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name]
    if len(classes) != 1:
        raise ValueError('exact public native class missing or ambiguous')
    source_node = assigned(tree, 'SOURCE')
    if (not isinstance(source_node, ast.Call) or not isinstance(source_node.func, ast.Name)
            or source_node.func.id not in ('_source_resource_path', '_agent_resource_path')
            or len(source_node.args) != 1 or source_node.keywords
            or not isinstance(source_node.args[0], ast.Constant)
            or type(source_node.args[0].value) is not str):
        raise ValueError('current source resource declaration differs')
    source = source_node.args[0].value
    if not source.startswith(BOOT) or not source.endswith('.hepta') or PurePosixPath(source).as_posix() != source:
        raise ValueError('exact current HIA source path required')
    from tools.hia_native_worker_recipe import relative_name
    relative_name(source)
    schema = literal(tree, 'SCHEMA')
    if (type(schema) is not str or re.fullmatch(r'hepta\.hia\.[a-z0-9-]+-native\.v[1-9][0-9]*', schema) is None):
        raise ValueError('current native image schema required')
    selectors = [n for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == 'SELECTOR' for t in n.targets)]
    if selectors and literal(tree, 'SELECTOR') != selector:
        raise ValueError('public selector differs from helper domain')
    name = selector[len('HEPTA_HIA_'):-len('_MANIFEST')].lower().replace('_', '-')
    if machine and (name != 'machine-plan' or source != BOOT + 'machine_plan.hepta'
                    or schema != 'hepta.hia.machine-plan-native.v1'):
        raise ValueError('independent machine-plan identity differs')
    return {'role': role, 'name': name, 'selector': selector, 'module': module,
            'class': class_name, 'source': source, 'schema': schema,
            'image_path': 'machine-plan.image.bin' if machine else PurePosixPath(source).stem + '.image.bin',
            'manifest_product': name + '-manifest.json'}


def declaration_records(kind, inputs):
    kind_paths(kind)
    if type(inputs) is not dict or any(type(k) is not str or type(v) is not bytes for k, v in inputs.items()):
        raise ValueError('complete declaration byte map required')
    if kind == 'helpers':
        declarations = helper_declarations(inputs[DECLARATION])
        expected = {DECLARATION, *(module.replace('.', '/') + '.py' for _, module, _ in declarations)}
        if set(inputs) != expected:
            raise ValueError('complete helper declaration map differs')
        result = [source_declaration(inputs[module.replace('.', '/') + '.py'], selector,
                                     module, cls, i) for i, (selector, module, cls) in enumerate(declarations, 1)]
    else:
        if set(inputs) != {PLAN_DECLARATION}:
            raise ValueError('machine-plan must be a separate one-source domain')
        result = [source_declaration(inputs[PLAN_DECLARATION], 'HEPTA_HIA_MACHINE_PLAN_MANIFEST',
                                     'hepta.hia_machine_plan_native', 'NativeMachinePlan', 1, machine=True)]
    for field in ('source', 'name', 'image_path', 'manifest_product'):
        if len({r[field] for r in result}) != len(result):
            raise ValueError('duplicate current image/manifest identity: ' + field)
    if kind == 'helpers' and any(r['name'] == 'machine-plan' for r in result):
        raise ValueError('machine-plan is not a thirtieth helper')
    return tuple(result)


def format_table(records):
    if type(records) is not tuple or len(records) not in (1, 29):
        raise ValueError('closed image record domain required')
    entries = [manifest.image_recipe(1, r['role'], r['schema'], r['image_path'], r['manifest_product']) for r in records]
    if tuple(r['role'] for r in records) != tuple(range(1, len(records) + 1)):
        raise ValueError('complete ordered image role domain required')
    payload = b''.join(r.encode() for r in entries)
    table = struct.pack('<8s3Q', manifest.TABLE_MAGIC, 1, len(entries), 32 + len(payload)) + payload
    if len(table) > 1 << 20:
        raise ValueError('original manifest table budget exceeded')
    return table, entries


def fixed_word_load_source(original):
    """Unroll only the exact eight-byte reader, preserving ordered byte traps.

    The HIA operations, u64 additions, little-endian shifts and return value
    are unchanged. No wider load or hash primitive replaces the original.
    """
    expected = 'def word_load(w:mutbuf, at:u64) -> u64:\n    value = 0\n    i = 0\n    while i < 8:\n        value = value | (byte(w, at + i) << (i * 8))\n        i = i + 1\n    return value\n'
    if type(original) is not str or ast.dump(ast.parse(original)) != ast.dump(ast.parse(expected)):
        raise ValueError('exact current eight-byte word reader required')
    lines = ['def word_load(w:mutbuf, at:u64) -> u64:', '    value = 0']
    for i in range(8):
        lines.append('    value = value | (byte(w, at + %d) << %d)' % (i, i * 8))
    return '\n' + '\n'.join((*lines, '    return value')) + '\n'


def fixed_sha_byte_bases(original):
    """Hoist only the repeated relocated base of the exact byte readers.

    Each of the same eight byte operations remains in its original order.
    The u64 address is (524288 + index + i) modulo 2**64 in both forms;
    computing the common base cannot read, write or trap. All other SHA and
    framing functions retain their complete source bytes. At the first byte
    only, add-zero, shift-zero and zero-or are identities on typed integers;
    removing them retains the same first access and partial-store behavior.
    """
    if type(original) is not str:
        raise ValueError('complete current SHA helper source required')
    tree = ast.parse(original)
    result = original
    for name in ('sha_get', 'sha_put'):
        selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
        if len(selected) != 1:
            raise ValueError('one exact current SHA byte helper required')
        if name == 'sha_get':
            header = 'def sha_get(w:mutbuf, index:u64) -> u64:'
            expected = [header, '    value = 0']
            changed = [header, '    base = 524288 + index', '    value = byte(w, base)']
            for i in range(8):
                expected.append('    value = value | (byte(w, 524288 + (index + %d)) << %d)' % (i, i * 8))
                if i:
                    changed.append('    value = value | (byte(w, base + %d) << %d)' % (i, i * 8))
            expected.append('    return value'); changed.append('    return value')
        else:
            header = 'def sha_put(w:mutbuf, index:u64, value:u64) -> u64:'
            expected = [header]
            changed = [header, '    base = 524288 + index', '    store(w, base, value & 255)']
            for i in range(8):
                expected.append('    store(w, 524288 + (index + %d), (value >> %d) & 255)' % (i, i * 8))
                if i:
                    changed.append('    store(w, base + %d, (value >> %d) & 255)' % (i, i * 8))
            expected.append('    return 0'); changed.append('    return 0')
        if ast.dump(selected[0]) != ast.dump(ast.parse('\n'.join(expected)).body[0]):
            raise ValueError('exact current SHA eight-byte access body required')
        segment = ast.get_source_segment(original, selected[0])
        if segment is None or result.count(segment) != 1:
            raise ValueError('exact SHA helper source segment required')
        result = result.replace(segment, '\n'.join(changed), 1)
    return result


def pool_block_integer_constants(document):
    """Share identical typed literals only inside one verified basic block.

    Nothing except a duplicate integer const is removed. Byte accesses, calls,
    checked arithmetic and all other operations retain their order. The first
    identical literal precedes every redirected use; no value crosses a block
    boundary, and the ordinary Core verifier checks both documents.
    """
    from copy import deepcopy
    from hepta.hia_program import verify_program
    verify_program(document)
    result = deepcopy(document)
    integer_types = ('u8', 'u32', 'u64', 'usize')
    for function in result['functions']:
        for block in function['blocks']:
            canonical, aliases, operations = {}, {}, []
            for operation in block['ops']:
                operation['args'] = [aliases.get(name, name) for name in operation['args']]
                outputs = operation['out']
                attrs = operation['attrs']
                if (set(operation) == {'op', 'args', 'out', 'attrs'}
                        and operation['op'] == 'const' and operation['args'] == []
                        and len(outputs) == 1 and set(outputs[0]) == {'name', 'type'}
                        and outputs[0]['type'] in integer_types
                        and set(attrs) == {'value'} and type(attrs['value']) is int):
                    key = outputs[0]['type'], attrs['value']
                    if key in canonical:
                        aliases[outputs[0]['name']] = canonical[key]
                        continue
                    canonical[key] = outputs[0]['name']
                operations.append(operation)
            term = block['term']
            if term['op'] == 'ret':
                term['values'] = [aliases.get(name, name) for name in term['values']]
            elif term['op'] == 'jump':
                term['args'] = [aliases.get(name, name) for name in term['args']]
            elif term['op'] == 'branch':
                term['cond'] = aliases.get(term['cond'], term['cond'])
                for label in ('then', 'else'):
                    term[label]['args'] = [aliases.get(name, name) for name in term[label]['args']]
            else:
                raise ValueError('current generated formatter terminator differs')
            block['ops'] = operations
    verify_program(result)
    return result


def formatter_source(table):
    """Reuse the complete current parser/render policy, including its pinned table."""
    if type(table) is not bytes or not 32 <= len(table) <= 1 << 20:
        raise ValueError('bounded exact current native table required')
    source = manifest.native_source_policy(manifest.POLICY_SOURCE)
    for name, value in dict(MAGIC_REQUEST=manifest.REQUEST_MAGIC, MAGIC_TABLE=manifest.TABLE_MAGIC,
                            MAGIC_SPI=b'HIASPI01', MAGIC_INPROCESS=b'HIAINP01').items():
        source = source.replace(name, str(int.from_bytes(value, 'little')))
    source += '\ndef table_pin(o:mutbuf) -> u64:\n'
    for offset in range(0, 32, 8):
        source += '    if get(o, %d) != %d:\n        return 0\n' % (offset, int.from_bytes(sha256(table).digest()[offset:offset + 8], 'little'))
    from tools.hia_current_worker_continuation_frontend import WORD_LOAD_SOURCE
    return source + '    return 1\n' + fixed_sha_byte_bases(manifest.sha_source()) + fixed_word_load_source(WORD_LOAD_SOURCE)


def formatter_document(kind, table):
    from tools.generate_hia_direct_load_plan import LinkerBuilder
    from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions
    nodes = ast.parse(formatter_source(table)).body
    if any(not isinstance(n, ast.FunctionDef) for n in nodes):
        raise ValueError('current framer has non-function source')
    names = {n.name: 'f' + str(i) for i, n in enumerate(nodes)}
    if len(names) != len(nodes):
        raise ValueError('current framer function names collide')
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total, functions = total_scalar_functions(nodes), []
    for node in nodes:
        builder = LinkerBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(a) for a in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    document = pool_block_integer_constants(compact_authoring_cfg({'schema': 'hepta.hia.program.v9',
                'module': PurePosixPath(kind_paths(kind)['source']).stem, 'functions': functions}))
    if (len(document['functions']) > 128 or sum(len(f['blocks']) for f in document['functions']) > 1536
            or sum(len(b['ops']) for f in document['functions'] for b in f['blocks']) > 8192
            or any(len(b['params']) > 32 for f in document['functions'] for b in f['blocks'])):
        raise ValueError('original Core program bounds exceeded')
    return document


def render_formatter(kind, records):
    from hepta.hia_agent_assembly import render_assembly
    table, entries = format_table(records)
    document = formatter_document(kind, table)
    source = render_assembly(document).encode()
    if len(source) > 1 << 20:
        raise ValueError('original framer source bound exceeded')
    return source, table, document


def request(table, role, pieces):
    if (type(table) is not bytes or len(table) < 32 or table[:8] != manifest.TABLE_MAGIC
            or type(role) is not int or not 1 <= role <= struct.unpack_from('<Q', table, 16)[0]
            or type(pieces) not in (list, tuple) or len(pieces) != 3
            or any(type(p) is not bytes or not 1 <= len(p) <= 1 << 20 for p in pieces)):
        raise ValueError('complete source/image/compiler request required')
    if len(table) > 1 << 20:
        raise ValueError('original table bound exceeded')
    complete = (*pieces, table)
    return struct.pack('<8s3Q', manifest.REQUEST_MAGIC, 1, role, 4) + b''.join(struct.pack('<Q', len(p)) + p for p in complete)


class CurrentImagePrelude(PreludeRecipe):
    def build(self, root, kind, declarations, records, generated):
        paths = kind_paths(kind)
        compiled = tuple(sorted({*(r['source'] for r in records), *COMPILE_BASE, paths['source']}))
        actual_paths = tuple(sorted({*declarations, *(p for p in compiled if p != paths['source']), *ENGINE_PATHS}))
        held = {p: read_regular(root / p, 64 << 20) for p in actual_paths}
        try:
            if any(held[p][0] != raw for p, raw in declarations.items()):
                raise ValueError('current declaration changed before DAG authoring')
            imported = {AUTHOR: Path(__file__), 'tools/hia_current_worker_manifest.py': Path(manifest.__file__)}
            for path, loaded in imported.items():
                if loaded.resolve(strict=True) != root / path or read_regular(loaded, 64 << 20)[0] != held[path][0]:
                    raise ValueError('loaded author or framer is not the selected Core')
            inputs = {p: value[0] for p, value in held.items()}
            inputs.update({paths['source']: generated[0], paths['table']: generated[1]})
            for p in sorted(inputs):
                self.source(p)
                self.node(9, (self.source_views[p],), sha256(inputs[p]).digest())
            self.compile_exact(compiled)
            # The ordinary native packer is checked against the entire ELF.
            framer = self.native_filter(self.compiled[paths['source']], wide=True)
            table = self.source_views[paths['table']]
            compiler = self.import_product('selfhost.image.bin')
            products = []
            for row in records:
                image = self.compiled[row['source']]
                parts = (self.source_views[row['source']], image, compiler, table)
                framed = self.concat(self.q(int.from_bytes(manifest.REQUEST_MAGIC, 'little'), 1, row['role'], 4),
                                     *(value for part in parts for value in (self.length(part), part)))
                value = self.run(framer, framed, 0)
                products.extend(((row['image_path'], image), (row['manifest_product'], value)))
            self.recapture_paths(tuple(sorted(inputs)))
            for name, value in products:
                self.publish(name, value)
            raw = self.binary(); decoded = decode_prelude(raw)
            expected = tuple(name for name, _ in products)
            if decoded['outputs'] != expected or decoded['imports'] != ('selfhost.image.bin',):
                raise ValueError('exact helper/machine publication domain differs')
            self.source_captures = {p: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()} for p, raw in inputs.items()}
            self.records = records
            return self
        finally:
            for path, before in held.items():
                if read_regular(root / path, 64 << 20) != before:
                    raise ValueError('whole declaration/HIA/tool source changed: ' + path)


def build_recipe(root, kind):
    root = Path(root)
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise ValueError('canonical current Core root required')
    kind_paths(kind)
    first = DECLARATION if kind == 'helpers' else PLAN_DECLARATION
    initial = read_regular(root / first, 64 << 20)
    names = [first]
    if kind == 'helpers':
        names.extend(module.replace('.', '/') + '.py' for _, module, _ in helper_declarations(initial[0]))
    held = {p: read_regular(root / p, 64 << 20) for p in names}
    try:
        if held[first] != initial:
            raise ValueError('helper declaration changed during collection')
        declarations = {p: value[0] for p, value in held.items()}
        records = declaration_records(kind, declarations)
        generated = render_formatter(kind, records)
        result = CurrentImagePrelude().build(root, kind, declarations, records, generated)
        return result, generated
    finally:
        for path, before in held.items():
            if read_regular(root / path, 64 << 20) != before:
                raise ValueError('complete declared helper set changed: ' + path)


def bind_current_model(root, kind, records, source_captures, model):
    manifest.validate_model(model)
    if kind == 'helpers':
        keys = ('role', 'name', 'selector', 'source', 'schema', 'image_path')
        expected = [{key: row[key] for key in keys} for row in records]
        actual = [{key: row[key] for key in keys} for row in model['helpers']]
        if actual != expected or any(row['installed'] is not True for row in model['helpers']):
            raise ValueError('same current_model ordered helper authority required')
    elif len(records) != 1 or records[0]['name'] != 'machine-plan':
        raise ValueError('independent machine-plan authority required')
    pins = model['native_source_authority']['source_pins']
    for path in (*(row['source'] for row in records), *COMPILE_BASE):
        if pins.get(path) != source_captures.get(path):
            raise ValueError('current_model complete native source pin differs: ' + path)
    return {'schema': 'hepta.hia.current-image-prelude-authority-relation.v1',
            'model_sha256': sha256((json.dumps(model, sort_keys=True, separators=(',', ':'))+'\n').encode()).hexdigest(),
            'core': model['core'], 'core_tree': model['core_tree'],
            'native_source_authority': model['native_source_authority'],
            'helper_count': len(model['helpers']), 'complete_worker_authority': False,
            'actual_product_execution': False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--core-root', type=Path, default=ROOT)
    p.add_argument('--kind', choices=KINDS, required=True)
    p.add_argument('--manifest-context', type=Path, required=True)
    p.add_argument('--output-directory', type=Path, required=True)
    a = p.parse_args(argv)
    directory = a.output_directory
    if (a.core_root != ROOT or not directory.is_absolute() or directory.resolve(strict=True) != directory
            or not directory.is_dir() or any(directory.iterdir()) or directory == ROOT
            or ROOT in directory.parents or directory in ROOT.parents):
        raise ValueError('current Core and independent empty output directory required')
    capture = manifest.Capture()
    context_raw = capture.read(a.manifest_context)
    context = manifest.json_bytes(context_raw)
    if context.get('core', {}).get('root') != str(ROOT):
        raise ValueError('same selected Core required by manifest context')
    model = manifest.current_model(capture, context)
    recipe, (source, table, document) = build_recipe(ROOT, a.kind)
    relation = bind_current_model(ROOT, a.kind, recipe.records, recipe.source_captures, model)
    capture.close()
    paths = kind_paths(a.kind)
    definition = {'schema': DEFINITION_SCHEMA, 'kind': a.kind, 'request': 'HIAWMF04',
                  'table': 'HIAWMT04', 'records': recipe.records, 'sources': recipe.source_captures,
                  'manifest_context': {'path': str(a.manifest_context), 'bytes': len(context_raw),
                                       'sha256': sha256(context_raw).hexdigest()},
                  'authority_relation': relation,
                  'stage': paths['stage'], 'native_product_calls': 0, 'installation_qualified': False}
    payload = {paths['source']: source, paths['table']: table, paths['stage']: recipe.binary(),
               paths['definition']: (json.dumps(definition, sort_keys=True, indent=2) + '\n').encode()}
    outputs = {}
    for logical, raw in payload.items():
        destination = directory / PurePosixPath(logical).name
        write_author_output(destination, raw, exclusive=True)
        outputs[logical] = {'path': str(destination), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
    capture.close()
    print(json.dumps({'schema': OUTPUT_SCHEMA, 'kind': a.kind, 'outputs': outputs,
         'records': recipe.records, 'authority_relation': relation, 'nodes': len(recipe.nodes), 'handles': recipe.next_handle - 1,
         'published': recipe.published, 'imports': recipe.imports, 'source_captures': recipe.source_captures,
         'original_limits': {'nodes': 8192, 'handles': 2048, 'stage_bytes': 1 << 20, 'publications': 512},
         'native_product_calls': 0, 'release_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
