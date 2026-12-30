"""Experimental direct x86-64 lowering for closed byte-transducer loops."""
from hashlib import sha256
from pathlib import Path
import subprocess

from hepta import hia_program_native as native
from hepta.hia_program import verify_program
from hepta.hia_leaf_stream import _identity, FLAGS
from hepta.hia_leaf_flow import Flow
from hepta.hia_leaf_registers import validate
from hepta.hia_leaf_facts import analyze, need
from hepta.hia_leaf_indexed import indexed, address_table
from hepta.hia_leaf_table import transition


def compose(rows):
    """Group bytes by their complete one-step effects. Reject open state sets."""
    if len(rows) != 2048 or max(rows[1::2]) >= 4:
        return None
    classes = {}
    ids = []
    for i in range(0, len(rows), 8):
        ids.append(classes.setdefault(rows[i:i+8], len(classes)))
    n = len(classes)
    if n > 16:
        return None
    # With little-endian input, the first byte is the low byte of the key.
    keys = bytes(a*n + b for b in ids for a in ids)
    combined = bytearray()
    for first in classes:
        for second in classes:
            for s in range(4):
                mark, carry = first[2*s:2*s+2]
                combined.append(mark)
                combined.extend(second[2*carry:2*carry+2])
                combined.extend(bytes(5))
    return keys, bytes(combined)


def pattern(leaf, block, item):
    """Require read -> pure diamond -> write -> advance -> test on every trip."""
    types = ['readbuf', 'mutbuf', 'usize', 'u32']
    if [p['type'] for p in block['params']] != types:
        return None
    src, dst, idx, state = [p['name'] for p in block['params']]
    if block['ops'][0]['args'] != [src, idx]:
        return None
    join = leaf.blocks[item.join]
    if [p['type'] for p in join['params']] != [*types[:3], 'u8', 'u32']:
        return None
    a, b, i, mark, carry = [p['name'] for p in join['params']]
    if [op['op'] for op in join['ops']] != ['buffer.store', 'const', 'int.add.checked']:
        return None
    write, one, step = join['ops']
    back = join['term']
    if (write['args'] != [b, i, mark] or one['attrs']['value'] != 1 or
            step['args'] != [i, one['out'][0]['name']] or back['op'] != 'jump' or
            back['args'] != [a, b, step['out'][0]['name'], carry]):
        return None
    header = leaf.blocks[back['target']]
    if ([p['type'] for p in header['params']] != types or
            [op['op'] for op in header['ops']] != ['buffer.len', 'compare.lt']):
        return None
    args = [p['name'] for p in header['params']]
    length, cmp = header['ops']
    test = header['term']
    if (length['args'] != [args[0]] or cmp['args'] != [args[2], length['out'][0]['name']] or
            test['op'] != 'branch' or test['cond'] != cmp['out'][0]['name'] or
            test['then']['target'] != block['id'] or test['then']['args'] != args or
            leaf.moves(test['then'])):
        return None
    # The diamond matcher has already certified passthrough locations.
    # All six input words must retain their own registers at the loop edge.
    registers = [leaf.locations[x, j] for x, j in
                 ((src, 0), (src, 1), (dst, 0), (dst, 1), (idx, 0), (state, 0))]
    if registers != ['rbx', 'r12', 'r13', 'r14', 'r15', 'r8']:
        return None
    return header['id']


class PairFlow(Flow):
    def __init__(self, *args):
        super().__init__(*args)
        self.use_tables = True
        self.extra = []

    def fast_diamond(self, block):
        item = transition(self, block) if not self.extra else None
        if item is not None:
            header = pattern(self, block, item)
            tables = compose(item.raw) if header is not None else None
            if tables is not None:
                self.emit_pairs(header, tables)
        super().fast_diamond(block)

    def emit_pairs(self, header, tables):
        c = self.c
        keys, values = self.label('keys'), self.label('values')
        self.extra.extend(zip((keys, values), tables))
        slow, loop = self.label('tail'), self.label('pairs')
        src, n, dst, cap, idx, state = 'rbx', 'r12', 'r13', 'r14', 'r15', 'r8'
        c.alu_imm('cmp', state, 4)
        c.jcc('ae', slow)
        c.cmp(n, cap)
        c.jcc('ne', slow)
        c.alu_imm('cmp', n, 8)
        c.jcc('b', slow)
        c.mov_rr('r10', n)
        c.alu_imm('sub', 'r10', 7)
        c.cmp(idx, 'r10')
        c.jcc('ae', slow)
        address_table(c, values)
        c.mov_rr('rdi', 'r11')
        address_table(c, keys)
        c.label(loop)
        for k in (0, 2, 4, 6):
            indexed(c, 'read16', 'rax', src, idx, 1, k)
            indexed(c, 'read8', 'rcx', 'r11', 'rax')
            c.shift_imm('shl', 'rcx', 5)
            c.add('rcx', 'rdi')
            indexed(c, 'read64', state, 'rcx', state, 8)
            indexed(c, 'write8', state, dst, idx, 1, k)
            c.mov_rr('rax', state)
            c.shift_imm('shr', 'rax', 8)
            indexed(c, 'write8', 'rax', dst, idx, 1, k+1)
            c.shift_imm('shr', state, 16)
        c.alu_imm('add', idx, 8)
        c.cmp(idx, 'r10')
        c.jcc('b', loop)
        c.jmp(self.block_label(header))
        c.label(slow)

    def emit_tables(self):
        records = super().emit_tables()
        for label, data in self.extra:
            self.c.align(64)
            self.c.label(label)
            records.append(dict(offset=self.c.offset, bytes=len(data), sha256=sha256(data).hexdigest()))
            self.c.emit(data)
        return records


def emit(program, exports):
    identity = _identity()
    checked = verify_program(program)
    need(checked.canonical_bytes == program.canonical_bytes and checked.structured_bytes is None,
         'verified primitive Core')
    ordinary = native.emit_program_machine(checked, foreign_buffer_exports=exports)
    doc = checked.as_dict()
    need(1 <= len(doc['functions']) <= 32 and
         set(dict(ordinary.foreign_buffer_exports)) == {f['name'] for f in doc['functions']},
         'all exports borrowed')
    emitter = native._Emitter(doc, checked.scalar_entrypoints, foreign_buffer_exports=ordinary.foreign_buffer_exports)
    emitter.c = native.Code(move_immediate='mov32_if_exact', alu_immediate='imm8_if_exact')
    leaves = []
    for n, fn in enumerate(doc['functions']):
        validate(fn)
        leaf = PairFlow(emitter, fn, n)
        _, actions = analyze(fn)
        leaf.omit = {id(b['ops'][i]): reason for b in fn['blocks']
                     for i, reason in actions[b['id']].items()}
        leaf.render()
        leaves.append(leaf)
    for fn in doc['functions']:
        emitter.wrapper(fn)
    tables = {leaf.fn['name']: leaf.emit_tables() for leaf in leaves}
    text, relocations = emitter.c.finalize()
    need(len(text) <= native.MAX_TEXT_BYTES and tuple(sorted(emitter.exports)) == ordinary.exports,
         'text budget and exports')
    obj = native.write_elf_object(text, emitter.symbols, relocations, text_alignment=16)
    need(len(obj) <= native.MAX_ARTIFACT_BYTES and
         native._inspect_object(obj, ordinary.exports)['undefined'] == ['abort'], 'ELF imports')
    need(identity == _identity(), 'backend changed')
    return obj, dict(core_sha256=checked.sha256, ordinary_object_sha256=ordinary.sha256,
                     generator_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), backend=identity,
                     tables=tables, object_sha256=sha256(obj).hexdigest(), text_bytes=len(text),
                     machine_refinement_proved=False, production_qualified=False)


def build(program, folder, exports):
    """Create private experiment artifacts only, using the same link flags."""
    obj, report = emit(program, exports)
    path = folder / 'paired.so'
    with (folder / 'paired.o').open('xb') as f:
        f.write(obj)
    need(not path.exists(), 'new artifact')
    subprocess.run(['cc', *FLAGS, 'paired.o', '-o', path.name], cwd=folder, timeout=30, check=True)
    native.inspect_owned_shared_elf(path.read_bytes(), tuple(sorted(dict(exports))))
    need(emit(program, exports) == (obj, report), 'repeated emission')
    return report
