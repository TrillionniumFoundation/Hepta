"""Development author for a HIA-owned Darwin closed-leaf process controller.

The runtime process policy, complete file hashes, original work/cleanup
deadlines, child identity, wait results and receipt bytes are authored in HIA.
The assembly capsule translates bounded buffer offsets and dispatches calls.
This Darwin profile admits four exact native leaf executables; it does not
claim Linux subreaper or arbitrary detached descendant ownership.
"""
from pathlib import Path
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
import re
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from authoring.aarch64_darwin_executable.generate import document as native_document

ALLOWED = [
    (1007372, '4c02977a5778e25c2c51d0aee2896de28c16ff9c6cee38b7b6ff1d0f10afb11d', 'current-a2d7-C2'),
    (115724, 'b7cdb233bade7eff12ebc30c010fc3e4cb6f332300edf8025b3c5d69d0b7f2c5', 'retained-profile3-P2'),
    (132236, '23d6b6449f0b0cff6540442ead8725e1c116026179d4eb2097328db09629a8d8', 'current-a2d7-object-writer'),
    (99212, 'c3b968e325462e44dc0d840d9be481241b6c824f9a1933c07616b7728bc9229e', '974b-profile4-entry-packer')]


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def sha_source():
    path = ROOT / 'authoring/aarch64_darwin_executable/generate.py'
    original_author = path.read_bytes()
    assert pin(original_author) == {'bytes': 16319, 'sha256': 'd909e079e0f873bc4a09edbc36fb684c0625b26926325fec798d599ec3c3db70'}
    spec = importlib.util.spec_from_file_location('retained_page_sha_author', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    original_text, predecessor_relation = module.sha_page_source()
    original = ast.parse(original_text)
    derived = copy.deepcopy(original)
    changes = []
    undo = []

    def at_path(tree, path):
        item = tree
        for part in path:
            item = item[part] if isinstance(part, int) else getattr(item, part)
        return item

    def replace(path, value, reason):
        parent = at_path(derived, path[:-1])
        old = copy.deepcopy(at_path(derived, path))
        undo.append((list(path), old, copy.deepcopy(value)))
        changes.append({'path': path, 'reason': reason, 'before': ast.dump(old, include_attributes=False),
                        'after': ast.dump(value, include_attributes=False)})
        if isinstance(path[-1], int):
            parent[path[-1]] = value
        else:
            setattr(parent, path[-1], value)

    def paths(node, path=()):
        yield list(path), node
        for field, value in ast.iter_fields(node):
            if isinstance(value, ast.AST):
                yield from paths(value, path + (field,))
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    if isinstance(item, ast.AST):
                        yield from paths(item, path + (field, i))

    # Replace complete scalar contract before transforming the unchanged rounds.
    args = ast.parse('def hash_blob(w:mutbuf, base:u64, count:u64, digest:u64) -> u64:\n    pass\n').body[0].args
    replace(['body', 0, 'args'], args, 'One state buffer with separately reserved SHA scratch, input, digest regions.')
    guard = ast.parse('if count > 1048576 or base > length(w) or count > length(w) - base or digest > length(w) or 32 > length(w) - digest or length(w) < 3146816:\n    return 4294967293\n').body[0]
    replace(['body', 0, 'body', 0], guard, 'Original one-MiB full-file bound and complete reserved scratch bound.')
    for path_to_node, node in list(paths(derived)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ('word_load', 'word_store'):
            assert isinstance(node.args[0], ast.Name) and node.args[0].id == 'w'
            address = ast.BinOp(left=ast.Constant(value=3145728), op=ast.Add(), right=copy.deepcopy(node.args[1]))
            replace(path_to_node + ['args', 1], address, 'Relocate original complete SHA scratch to state offset 3 MiB.')
    rename = {'hash_page': 'hash_blob', 'padded_byte': 'sha_padded_byte', 'rotate': 'sha_rotate',
              'get': 'sha_get', 'put': 'sha_put'}
    for path_to_node, node in list(paths(derived)):
        if isinstance(node, ast.FunctionDef) and node.name in rename:
            before = copy.deepcopy(node)
            after = copy.deepcopy(node)
            after.name = rename[node.name]
            replace(path_to_node, after, 'Keep every original helper under an explicit SHA namespace.')
        elif isinstance(node, ast.Name) and node.id in rename:
            replace(path_to_node, ast.Name(id=rename[node.id], ctx=copy.deepcopy(node.ctx)), 'Rename complete helper call.')
        elif isinstance(node, ast.Name) and node.id == 'o':
            replace(path_to_node, ast.Name(id='w', ctx=copy.deepcopy(node.ctx)), 'Use bounded state for input and digest outside reserved scratch.')
    ast.fix_missing_locations(derived)
    restored = copy.deepcopy(derived)
    for path_to_node, old, changed in reversed(undo):
        current = at_path(restored, path_to_node)
        assert ast.dump(current, include_attributes=False) == ast.dump(changed, include_attributes=False)
        parent = at_path(restored, path_to_node[:-1])
        if isinstance(path_to_node[-1], int):
            parent[path_to_node[-1]] = old
        else:
            setattr(parent, path_to_node[-1], old)
    assert ast.dump(restored, include_attributes=False) == ast.dump(original, include_attributes=False)
    text = ast.unparse(derived) + '\n'
    return text, {'original_author': pin(original_author), 'predecessor_relation': predecessor_relation,
                  'original_complete_source': original_text, 'derived_complete_source': text,
                  'complete_ast_changes': changes, 'complete_original_ast_inverse_exact': True,
                  'rounds_schedule_and_constants_unchanged': True, 'scratch_state_offset': 3145728}


def capsule(output):
    source = Path(__file__).with_name('syscalls.S')
    raw = source.read_bytes()
    llvm = Path('/usr/lib/llvm-21/bin')
    tools = {name: pin((llvm / name).read_bytes()) for name in ('llvm-mc', 'llvm-objcopy', 'llvm-nm', 'llvm-readobj')}
    object_path = output / 'capsule.o'
    command = [str(llvm / 'llvm-mc'), '-triple=aarch64-unknown-linux-gnu', '-filetype=obj', str(source), '-o', str(object_path)]
    with (output / 'capsule-assemble.stdout').open('xb') as stdout, (output / 'capsule-assemble.stderr').open('xb') as stderr:
        result = subprocess.run(command, stdout=stdout, stderr=stderr, timeout=20)
    assert result.returncode == 0 and not (output / 'capsule-assemble.stderr').read_bytes()
    subprocess.run([str(llvm / 'llvm-objcopy'), '--dump-section', '.text=' + str(output / 'capsule.flat'), str(object_path)], check=True, capture_output=True, timeout=20)
    symbols_raw = subprocess.check_output([str(llvm / 'llvm-nm'), '--defined-only', '--numeric-sort', str(object_path)], timeout=20)
    relocation_raw = subprocess.check_output([str(llvm / 'llvm-readobj'), '--relocations', str(object_path)], timeout=20)
    (output / 'capsule-symbols.txt').write_bytes(symbols_raw)
    (output / 'capsule-relocations.txt').write_bytes(relocation_raw)
    assert b'R_AARCH64' not in relocation_raw
    symbols = {}
    for line in symbols_raw.decode().splitlines():
        fields = line.split()
        if len(fields) == 3:
            symbols[fields[2]] = int(fields[0], 16)
    code = (output / 'capsule.flat').read_bytes()
    assert symbols['_start'] == 0 and 0 < len(code) < 16384 and len(code) % 4 == 0
    hole = symbols['_hia_policy_hole']
    assert struct.unpack_from('<I', code, hole)[0] == 0x94000000
    assert source.read_bytes() == raw
    return code, hole, {'source': pin(raw), 'native_code': pin(code), 'object': pin(object_path.read_bytes()),
                       'policy_call_offset': hole, 'symbols': symbols, 'whole_relocation_read': relocation_raw.decode(),
                       'author_tools': tools, 'author_argv': command}


def packer_source(code, hole):
    text = '''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 20 or length(s) > 1048592 or uint(s, 0) != MAGIC_PACK:
        return 4294967295
    size = uint(s, 8)
    if size == 0 or size > 1048576 or size & 3 != 0 or length(s) != size + 16:
        return 4294967295
    total = size + PREFIX_BYTES
    if total > 1048576 or length(o) < total or length(o) > 1048576:
        return 4294967294
'''
    text = text.replace('MAGIC_PACK', str(int.from_bytes(b'HIDCOP01', 'little'))).replace('PREFIX_BYTES', str(len(code)))
    for at in range(0, len(code), 8):
        part = code[at:at + 8]
        if len(part) == 8:
            text += '    put(o, %d, %d)\n' % (at, int.from_bytes(part, 'little'))
        else:
            for j, byte in enumerate(part):
                text += '    store(o, %d, %d)\n' % (at + j, byte)
    delta = len(code) - hole
    assert delta % 4 == 0 and 0 < delta < 1 << 27
    instruction = struct.pack('<I', 0x94000000 | (delta // 4))
    for i, byte in enumerate(instruction):
        text += '    store(o, %d, %d)\n' % (hole + i, byte)
    text += '''    i = 0
    while i < size:
        store(o, PREFIX_BYTES + i, byte(s, 16 + i))
        i = i + 1
    return total
'''.replace('PREFIX_BYTES', str(len(code)))
    policy = Path(__file__).with_name('policy.author.py').read_text()
    tree = ast.parse(policy)
    for name in ('uint', 'put'):
        node = next(n for n in tree.body if n.name == name)
        text += '\n' + ast.get_source_segment(policy, node) + '\n'
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir()
    original = Path(__file__).with_name('policy.author.py').read_bytes()
    text = original.decode()
    for name, value in {'MAGIC_REQUEST': b'HIDCOW01', 'MAGIC_RECEIPT': b'HIDCOR01', 'MAGIC_EVENT': b'HIDCEV01'}.items():
        text = re.sub(r'\b' + name + r'\b', str(int.from_bytes(value, 'little')), text)
    text += '\ndef allowed_target(s:readbuf) -> u64:\n'
    for size, digest, label in ALLOWED:
        values = struct.unpack('<4Q', bytes.fromhex(digest))
        condition = ' and '.join(['uint(s, 80) == %d' % size] + ['uint(s, %d) == %d' % (128 + 8 * i, v) for i, v in enumerate(values)])
        text += '    if ' + condition + ':\n        return 1\n'
    text += '    return 0\n\ndef constants(w:mutbuf) -> u64:\n'
    for at, name in ((65536, b'hia-leaf\0'), (65552, b'hia-input\0')):
        for i, value in enumerate(name):
            text += '    store(w, %d, %d)\n' % (at + i, value)
    text += '    return 0\n'
    sha, relation = sha_source()
    text += '\n' + sha
    code, hole, mechanical = capsule(args.output)
    definitions = []
    for name, source in (('darwin_leaf_process_owner', text), ('darwin_leaf_process_owner_packer', packer_source(code, hole))):
        value = native_document(source)
        value["module"] = name
        assembly = render_assembly(value).encode()
        counts = {'functions': len(value['functions']), 'blocks': sum(len(f['blocks']) for f in value['functions']),
                  'operations': sum(len(b['ops']) for f in value['functions'] for b in f['blocks'])}
        assert counts['functions'] <= 128 and counts['blocks'] <= 1536 and counts['operations'] <= 8192 and len(assembly) <= 1048576
        path = ROOT / 'examples/hia_bootstrap' / (name + '.hepta')
        with path.open('xb') as stream:
            stream.write(assembly)
        definitions.append({'name': name, 'source': pin(assembly), 'authored_source': source, 'counts': counts})
    report = {'schema': 'hepta.hia.darwin-leaf-owner-source.v1', 'policy_template': pin(original),
              'native_policy': definitions, 'mechanical_adapter': mechanical, 'sha_relation': relation,
              'allowed_native_leafs': [{'bytes': size, 'sha256': digest, 'label': label} for size, digest, label in ALLOWED],
              'request_bytes': 192, 'state_bytes': 4194304, 'plan_bytes': 128,
              'original_native_compiler_source_output_workspace_bytes': 1048576,
              'original_work_seconds': [15, 20, 180], 'original_cleanup_seconds': 3,
              'scope': 'Exact native compiler/packer leafs, private copied input and target; no arbitrary descendant adoption claim.',
              'native_owner_qualified': False, 'full_darwin_cold_qualified': False,
              'installation_qualified': False, 'whole_native_delivery_qualified': False}
    with Path(__file__).with_name('definition.json').open('xb') as stream:
        stream.write(canonical(report))
    (args.output / 'REPORT.json').write_bytes(canonical(report))
    print(json.dumps({'status': 'PASS', 'definitions': [{k: row[k] for k in ('name', 'source', 'counts')} for row in definitions],
                      'mechanical': mechanical['native_code'], 'native_owner_qualified': False}, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
