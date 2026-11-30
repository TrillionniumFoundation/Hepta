"""Bind retained native release recipes to a fully compared current compiler.

This development operation preserves historical construction receipts. It
changes zero or two existing compiler identity literals and adds native
checks of the complete comparison declaration. It cannot grant whole-release
qualification. All source compilation and product checks remain in HIASTD01.
"""
from hashlib import sha256
from pathlib import Path
import json
import os
import stat
import struct

DECLARATION = 'docs/HIA_CURRENT_NATIVE_COMPILER_BINDING.json'
SCHEMA = 'hia.native-current-compiler-binding.v2'
PRIOR = {'bytes': 813129, 'sha256': '494833999e25ac74ea6ad1de41235c01bfa036951f212604026cb8be686c78af'}
CURRENT = {'bytes': 816980, 'sha256': '7cb6daf92874c25d507f55256232c41e5410130867daf8c7ed24c58052d3abe1'}
BACKEND = {'bytes': 641344, 'sha256': 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'}
PINNED = frozenset(('runtime', 'value', 'value_extension', 'llvm_engine', 'llvm_budget',
                    'llvm_public', 'proof', 'background_core', 'background_rank',
                    'generation_sidecar', 'generation_frontend', 'generation_prepare', 'generation_root'))


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def physical(root, name):
    if (type(name) is not str or not name or name.startswith('/') or '\\' in name
            or any(piece in ('', '.', '..') for piece in name.split('/'))):
        raise ValueError('invalid compiler-binding source path')
    root = Path(root).absolute()
    path = root / name
    parent = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        for piece in path.parts[1:-1]:
            child = os.open(piece, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW,
                            dir_fd=parent)
            os.close(parent)
            parent = child
        fd = os.open(path.name, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
                     dir_fd=parent)
        with os.fdopen(fd, 'rb') as stream:
            before = os.fstat(stream.fileno())
            if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                    or not 1 <= before.st_size <= 1048576):
                raise ValueError('compiler-binding input is not one bounded regular file')
            raw = stream.read(1048577)
            after = os.fstat(stream.fileno())
    finally:
        os.close(parent)
    identity = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_size,
                               value.st_mtime_ns, value.st_ctime_ns)
    if identity(before) != identity(after) or identity(before) != identity(path.lstat()):
        raise ValueError('compiler-binding input changed while being read')
    return raw


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('repeated compiler-binding JSON key')
        result[key] = value
    return result


def load(root):
    from tools.hia_native_release_dependencies import registered_dags
    raw = physical(root, DECLARATION)
    if not 1 <= len(raw) <= 1048576:
        raise ValueError('compiler-binding declaration exceeds the original capture bound')
    value = json.loads(raw, object_pairs_hook=_object)
    if (value.get('schema') != SCHEMA or value.get('scope') != 'FOUR_ACTUAL_NATIVE_COMPILES_PER_CAPTURED_SOURCE'
            or value.get('coverage') != 'REGISTERED_OP2_OP3_STATIC_CAPTURES_ONLY'
            or value.get('generated_source_compilation_qualified') is not False
            or value.get('prior_compiler') != PRIOR or value.get('current_compiler') != CURRENT
            or value.get('backend') != BACKEND or value.get('retained_historical_receipts_rewritten') is not False
            or value.get('whole_native_release_qualified') is not False):
        raise ValueError('compiler-binding declaration has an unsupported domain')
    names = registered_dags(root)
    recipes, sources = value.get('recipes'), value.get('sources')
    if (type(recipes) is not dict or set(recipes) != set(names) or len(names) != 27
            or type(sources) is not dict or not 1 <= len(sources) <= 4096
            or type(value.get('actual_compile_calls')) is not int
            or value['actual_compile_calls'] != 4 * len(sources)):
        raise ValueError('compiler-binding declaration does not cover every registered recipe')
    covered = set()
    for name, row in recipes.items():
        if (type(row) is not dict or row.get('path') != 'examples/hia_bootstrap/release_stage_' + name + '.hiastd'
                or type(row.get('compiler_identity_guarded')) is not bool
                or row['compiler_identity_guarded'] != (name in PINNED)
                or type(row.get('compiler_pin_rebound')) is not bool
                or type(row.get('compiler_literal_changes')) is not int
                or type(row.get('compile_sources')) is not list
                or row['compile_sources'] != sorted(set(row['compile_sources']))
                or any(type(path) is not str for path in row['compile_sources'])):
            raise ValueError('invalid compiler-binding recipe declaration: ' + name)
        base_compiler = row.get('base_compiler')
        if name in PINNED:
            if base_compiler not in (PRIOR, CURRENT):
                raise ValueError('unknown actual base compiler identity: ' + name)
            changed = base_compiler != CURRENT
        else:
            if base_compiler is not None:
                raise ValueError('unreviewed compiler pin on an unguarded recipe: ' + name)
            changed = False
        if (row['compiler_pin_rebound'] is not changed
                or row['compiler_literal_changes'] != (2 if changed else 0)):
            raise ValueError('compiler transition does not match its actual predecessor: ' + name)
        base = row.get('base_recipe')
        if (type(base) is not dict or set(base) != {'bytes', 'sha256'}
                or type(base['bytes']) is not int or not 24 <= base['bytes'] <= 1048576
                or type(base['sha256']) is not str or len(base['sha256']) != 64
                or any(char not in '0123456789abcdef' for char in base['sha256'])):
            raise ValueError('invalid complete predecessor recipe pin: ' + name)
        covered.update(row['compile_sources'])
    if covered != set(sources):
        raise ValueError('compiler-binding declaration has missing or unused compilation inputs')
    for name, row in sources.items():
        if (type(row) is not dict or row.get('four_native_builds_identical') is not True
                or row.get('actual_compile_calls') != 4 or type(row.get('actual_compile_calls')) is not int
                or not name.endswith('.hepta')):
            raise ValueError('invalid complete native compilation comparison: ' + name)
        for field in ('source', 'flat'):
            item = row.get(field)
            if (type(item) is not dict or set(item) != {'bytes', 'sha256'}
                    or type(item['bytes']) is not int or item['bytes'] <= 0
                    or type(item['sha256']) is not str or len(item['sha256']) != 64
                    or any(char not in '0123456789abcdef' for char in item['sha256'])):
                raise ValueError('invalid complete compilation pin: ' + name)
    return raw, value


def decode(raw):
    from tools.hia_native_release_dependencies import read_recipe
    checked = read_recipe(raw)
    _, count, published = struct.unpack_from('<8s2Q', raw)
    cursor, nodes = 24, []
    for _ in range(count):
        op, identity, argc, size = struct.unpack_from('<4Q', raw, cursor)
        cursor += 32
        args = struct.unpack_from('<' + 'Q' * argc, raw, cursor)
        cursor += 8 * argc
        payload = raw[cursor:cursor + size]
        cursor += size
        nodes.append((op, identity, args, payload))
    if cursor != len(raw):
        raise ValueError('compiler-binding decoder did not consume the complete recipe')
    return nodes, published, checked


def encode(nodes, published):
    result = bytearray(struct.pack('<8s2Q', b'HIASTD01', len(nodes), published))
    for operation, identity, args, payload in nodes:
        result += struct.pack('<4Q', operation, identity, len(args), len(payload))
        result += struct.pack('<' + 'Q' * len(args), *args) + payload
    raw = bytes(result)
    decode(raw)
    return raw


def _references(node):
    operation, _, args, _ = node
    if operation in (1, 11, 12):
        return ()
    if operation in (2, 3, 4, 13, 14, 15, 17):
        return args[:1]
    if operation == 5:
        return args[4:]
    if operation == 6:
        return (args[0], args[2])
    if operation in (7, 8, 9, 16, 19):
        return args
    if operation == 10:
        return args[2:]
    if operation == 18:
        return args[1:6]
    raise ValueError('unknown native recipe operation')


def _compiler_literals(nodes):
    imports = [node for node in nodes if node[0] == 11 and node[3] == b'hia-source-build']
    if len(imports) != 1:
        raise ValueError('compiler binding needs exactly one original compiler import')
    by_id = {node[1]: (index, node) for index, node in enumerate(nodes) if node[1]}
    imported, selected = imports[0][1], {}
    for operation, field in ((13, 'sha256'), (17, 'bytes')):
        computed = [node for node in nodes if node[0] == operation and node[2] == (imported,) and not node[3]]
        if len(computed) != 1:
            raise ValueError('compiler binding requires the original digest and extent checks')
        identity = computed[0][1]
        uses = [(index, node) for index, node in enumerate(nodes) if identity in _references(node)]
        if len(uses) != 1 or uses[0][1][0] != 8 or len(uses[0][1][2]) != 2:
            raise ValueError('compiler identity check has other native uses')
        assertion_index, assertion = uses[0]
        others = [item for item in assertion[2] if item != identity]
        if len(others) != 1 or others[0] not in by_id:
            raise ValueError('compiler identity assertion has no single literal')
        literal_index, literal = by_id[others[0]]
        if literal[0] != 12 or literal[2]:
            raise ValueError('compiler identity assertion is not a literal')
        if [index for index, node in enumerate(nodes) if literal[1] in _references(node)] != [assertion_index]:
            raise ValueError('compiler identity literal is shared with other native data')
        selected[field] = literal_index
    if len(set(selected.values())) != 2:
        raise ValueError('compiler digest and length alias the same literal')
    return selected


def actual_compiler_identity(nodes):
    """Read the complete already-checked identity, including current bases.

    A current graph's real construction receipt is never rewritten to pretend
    that its predecessor used the historical compiler. Mixed and unknown
    digest/extent pairs are rejected as a pair.
    """
    positions = _compiler_literals(nodes)
    for identity in (PRIOR, CURRENT):
        if all(nodes[index][3] == (bytes.fromhex(identity[field]) if field == 'sha256'
                                  else struct.pack('<Q', identity[field]))
               for field, index in positions.items()):
            return dict(identity)
    raise ValueError('recipe has an unknown or mixed actual compiler identity')


def captured_compile_sources(nodes):
    """Return every statically captured op2/op3 input, excluding derived data."""
    from tools.hia_native_release_dependencies import capture_paths
    captured, selected = {}, set()
    for operation, identity, args, payload in nodes:
        if operation == 1:
            if len(args) != 1:
                raise ValueError('native source capture has an invalid tag')
            captured[identity] = (args[0], capture_paths(payload))
        elif operation in (2, 3):
            if len(args) != 1 or args[0] not in captured:
                raise ValueError('native compilation has no preceding complete source capture')
            tag, paths = captured[args[0]]
            expected = int.from_bytes(b'HIANAM01' if operation == 2 else b'HIAKOBJ1', 'little')
            if tag != expected or any(not name.endswith('.hepta') for name in paths):
                raise ValueError('native compilation capture has an unexpected source domain')
            selected.update(paths)
    return sorted(selected)


def _guard(nodes, declaration):
    first = max(node[1] for node in nodes) + 1
    if first + 5 > 2048 or len(nodes) + 8 > 8192:
        raise ValueError('compiler binding exceeds the original native recipe limits')
    alias, path = Path(DECLARATION).name.encode(), DECLARATION.encode()
    payload = struct.pack('<3Q', 1, len(alias), len(path)) + alias + path
    return [(1, first, (int.from_bytes(b'HIARAW01', 'little'),), payload),
            (4, first + 1, (first, 0, 0), b''),
            (13, first + 2, (first + 1,), b''),
            (12, first + 3, (), sha256(declaration).digest()),
            (8, 0, (first + 2, first + 3), b''),
            (17, first + 4, (first + 1,), b''),
            (12, first + 5, (), struct.pack('<Q', len(declaration))),
            (8, 0, (first + 4, first + 5), b'')]


def rebind(name, raw, declaration, value):
    """Apply exactly one reversible, declared compiler identity transition."""
    row = value['recipes'][name]
    nodes, published, _ = decode(raw)
    if name not in PINNED:
        if pin(raw) != row['base_recipe'] or captured_compile_sources(nodes) != row['compile_sources']:
            raise ValueError('unrebound registered recipe changed: ' + name)
        return raw
    predecessor = row['base_compiler']
    if predecessor not in (PRIOR, CURRENT):
        raise ValueError('recipe has no reviewed actual predecessor compiler')
    base = list(nodes)
    if pin(raw) != row['base_recipe']:
        if len(nodes) < 9:
            raise ValueError('current compiler recipe has no complete declaration guard')
        base = nodes[:-8]
        if nodes[-8:] != _guard(base, declaration):
            raise ValueError('current compiler recipe has a changed declaration guard')
        positions = _compiler_literals(base)
        for field, index in positions.items():
            expected = bytes.fromhex(CURRENT[field]) if field == 'sha256' else struct.pack('<Q', CURRENT[field])
            old = bytes.fromhex(predecessor[field]) if field == 'sha256' else struct.pack('<Q', predecessor[field])
            if base[index][3] != expected:
                raise ValueError('current compiler literal differs from the qualified image')
            base[index] = (*base[index][:3], old)
        if pin(encode(base, published)) != row['base_recipe']:
            raise ValueError('compiler binding changed a non-compiler recipe operation')
    if captured_compile_sources(base) != row['compile_sources']:
        raise ValueError('compiler declaration differs from complete recipe compilation captures')
    if actual_compiler_identity(base) != predecessor:
        raise ValueError('recipe compiler differs from its actual declared predecessor')
    positions = _compiler_literals(base)
    updated = list(base)
    for field, index in positions.items():
        old = bytes.fromhex(predecessor[field]) if field == 'sha256' else struct.pack('<Q', predecessor[field])
        new = bytes.fromhex(CURRENT[field]) if field == 'sha256' else struct.pack('<Q', CURRENT[field])
        if base[index][3] != old:
            raise ValueError('original compiler identity is not the declared predecessor')
        updated[index] = (*base[index][:3], new)
    updated.extend(_guard(updated, declaration))
    return encode(updated, published)


def verify_sources(root, value):
    for name, row in value['sources'].items():
        if pin(physical(root, name)) != row['source']:
            raise ValueError('complete native compile input changed: ' + name)


def bind_author(recipe, name, root, resources):
    """Final step for a retained development author of one original recipe."""
    if name not in PINNED:
        raise ValueError('this author has no reviewed compiler identity transition')
    declaration, value = load(root)
    verify_sources(root, value)
    raw = rebind(name, recipe.binary(), declaration, value)
    nodes, _, _ = decode(raw)
    recipe.nodes = nodes
    recipe.next_handle = max(node[1] for node in nodes) + 1
    # Authors call this after constructing their graph. Do not reuse their old
    # literal caches after changing a compiler identity literal in place.
    if hasattr(recipe, 'constants'):
        recipe.constants = {node[3]: node[1] for node in nodes if node[0] == 12}
    verify_sources(root, value)
    if physical(root, DECLARATION) != declaration:
        raise ValueError('current compiler declaration changed during author binding')
    return sorted(set(resources) | {DECLARATION})


def prepare(root, *, check=False):
    declaration, value = load(root)
    verify_sources(root, value)
    prepared, originals = {}, {}
    for name, row in value['recipes'].items():
        current = physical(root, row['path'])
        originals[row['path']] = current
        prepared[row['path']] = rebind(name, current, declaration, value)
        if check and prepared[row['path']] != current:
            raise ValueError('registered recipe has not selected the qualified current compiler: ' + name)
    if not check:
        for path, raw in prepared.items():
            current = physical(root, path)
            if current != originals[path]:
                raise ValueError('registered recipe changed before compiler binding was written')
            if raw != current:
                target = Path(root) / path
                temporary = target.with_suffix('.compiler-binding-pending')
                with temporary.open('xb') as stream:
                    stream.write(raw)
                    stream.flush()
                    os.fsync(stream.fileno())
                temporary.chmod(stat.S_IMODE(target.stat().st_mode))
                os.replace(temporary, target)
    verify_sources(root, value)
    if physical(root, DECLARATION) != declaration:
        raise ValueError('current compiler declaration changed during preparation')
    if any(physical(root, name) != raw for name, raw in prepared.items()):
        raise ValueError('registered current compiler recipe changed at terminal')
    return {name: pin(raw) for name, raw in prepared.items()}


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    recipes = prepare(args.source, check=args.check)
    print(json.dumps({'schema': 'hia.current-compiler-recipe-preparation.v1',
                      'registered_recipes': recipes,
                      'check': args.check,
                      'historical_receipts_rewritten': False,
                      'whole_native_release_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
