"""Author the syscall-only five-owner borrowed workspace linker product.

The retained scalar carrier's typed x86 encoder remains intact. Exact source
edits select the resource frame, explicit signature, public symbol and appended
descriptor. HIA measures every label and patches calls to actual HIA products.
"""
from __future__ import annotations
import argparse
import ast
from pathlib import Path
import struct

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_scalar_workspace_pipeline as scalar
from tools import generate_hia_borrowed_workspace as workspace
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
PACKER = 'examples/hia_bootstrap/borrowed_workspace_packer.hepta'
MAGIC = int.from_bytes(b'HIABWP01', 'little')
ROLES = scalar.ROLES
SOURCES = (
    workspace.SOURCES['internal'], 'examples/hia_bootstrap/core_admission.hepta',
    workspace.SOURCES['projector'], 'examples/hia_bootstrap/borrowed_module_object.hepta',
    'examples/hia_bootstrap/borrowed_module_linker.hepta',
)
LABELS = scalar.LABELS


def replace_once(raw, before, after):
    if raw.count(before) != 1:
        raise ValueError('borrowed carrier boundary is not unique: ' + before[:80])
    return raw.replace(before, after, 1)


def source_program():
    raw = scalar.SOURCE
    raw = replace_once(raw, 'at = instruction(o, phase, at, 18, 64, 14, 0, 16, 0, 128)',
                            'at = instruction(o, phase, at, 18, 64, 14, 0, 16, 0, 64)')
    raw = replace_once(raw, 'at = instruction(o, phase, at, 2, 64, 0, 0, 16, 0, 3544424541281405256)',
                            'at = instruction(o, phase, at, 2, 64, 0, 0, 16, 0, ' +
                            str(int.from_bytes(b'HIABWS01', 'little')) + ')')
    raw = replace_once(raw, 'at = instruction(o, phase, at, 2, 64, 0, 0, 16, 0, 3544415706399459656)',
                            'at = instruction(o, phase, at, 2, 64, 0, 0, 16, 0, ' +
                            str(int.from_bytes(b'HIABRL01', 'little')) + ')')
    raw = replace_once(raw, '''    # cmpq META+8(%r12), %rcx
    at = instruction(o, phase, at, 19, 64, 1, 12, 16, (META+8), 0)''', '''    # Complete public symbol has the exact 31-byte borrowed signature prefix.
    at = instruction(o, phase, at, 3, 64, 0, 12, 16, (META+8), 0)
    at = instruction(o, phase, at, 16, 64, 0, 0, 16, 0, 31)
    at = instruction(o, phase, at, 9, 64, 1, 0, 16, 0, 0)''')
    raw = replace_once(raw, '''    # cmpq $0, 24(%rbx)
    at = instruction(o, phase, at, 11, 64, 0, 3, 16, 24, 0)
    # jne invalid
    at = branch(o, phase, at, 5, 14)''', '''    # The explicit logical slot count is one resource plus at most 15 u64s.
    at = instruction(o, phase, at, 3, 64, 0, 3, 16, 24, 0)
    at = instruction(o, phase, at, 10, 64, 0, 0, 16, 0, 0)
    at = branch(o, phase, at, 4, 14)
    at = instruction(o, phase, at, 18, 64, 0, 0, 16, 0, 16)
    at = branch(o, phase, at, 7, 14)''')
    raw = replace_once(raw, '''    # cmpl $64, %eax
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 64)
    # jb invalid
    at = branch(o, phase, at, 2, 14)
    # cmpl $WIRE_LIMIT, %eax''', '''    # Minimum executable page plus the complete outside-image ABI descriptor.
    at = instruction(o, phase, at, 18, 32, 0, 0, 16, 0, 4352)
    # jb invalid
    at = branch(o, phase, at, 2, 14)
    # cmpl $WIRE_LIMIT, %eax''')
    constants = {name: getattr(scalar, name) for name in (
        'BAD', 'BUNDLE_LIMIT', 'MAPPING_BYTES', 'META', 'WIRE_LIMIT',
        'JSON_OFFSET', 'JSON_BYTES', 'WORK_OFFSET', 'WORKSPACE_BYTES',
        'CORE_BYTES', 'CORE_STATE', 'CORE_ARENA', 'FRAMES_OFFSET',
        'OBJECT_OFFSET', 'LINK_OFFSET', 'FINAL_OFFSET', 'IMAGE_LIMIT', 'LINKER_STATE')}
    constants.update(MAGIC=MAGIC, PROJECTOR_BYTES=workspace.STATE_BYTES,
                     PROJECTOR_CONFIG=workspace.CONFIG, LABEL_COUNT=len(LABELS))
    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            return ast.copy_location(ast.Constant(constants[node.id]), node) if node.id in constants else node
    return ast.unparse(ast.fix_missing_locations(Expand().visit(ast.parse(raw)))) + '\n'


def document():
    nodes = ast.parse(source_program()).body
    names = {fn.name: 'f' + str(i) for i, fn in enumerate(nodes)}
    signatures = {fn.name: ([a.annotation.id for a in fn.args.args], fn.returns.id) for fn in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                  'module': 'borrowed_workspace_packer', 'functions': functions})


def template(root=ROOT):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    path = Path(root) / PACKER
    captured = path.read_bytes()
    if captured != render_assembly(document()).encode():
        raise ValueError('actual HIA borrowed carrier source differs')
    checked = assemble_program(captured)
    names = {node.name: 'f' + str(i) for i, node in enumerate(ast.parse(source_program()).body)}
    functions = {fn['name']: fn for fn in checked.as_dict()['functions']}
    machine = _Machine(checked, 50000000, 64 << 20, None, 256)
    owner = _Owner(-1, bytearray(4096))
    view = _View(owner, True)
    def invoke(name, *arguments):
        return machine.invoke(functions[names[name]], [view, *arguments])[0]
    size = invoke('carrier', 2)
    if not 176 < size <= 4096 or invoke('carrier', 0) != size:
        raise ValueError('HIA borrowed carrier label layout differs')
    holes = {name: struct.unpack_from('<Q', owner.data, LABELS.index(name + '_hole') * 8)[0]
             for name in ROLES}
    if invoke('carrier', 1) != size:
        raise ValueError('HIA borrowed carrier encoding differs')
    invoke('elf_header', 0)
    raw = bytes(owner.data[:size])
    if any(raw[at - 1:at + 4] != b'\xe8' + bytes(4) for at in holes.values()):
        raise ValueError('HIA borrowed carrier call holes differ')
    if path.read_bytes() != captured:
        raise ValueError('HIA borrowed carrier source changed during interpretation')
    return raw, holes


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = render_assembly(document()).encode()
    target = ROOT / PACKER
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit('borrowed native carrier is stale')
    else:
        target.write_bytes(raw)
    print(PACKER, len(raw), flush=True)
