"""One unaligned scalar 16-bit store per already-checked pair of marks."""
from hashlib import sha256
from pathlib import Path
import subprocess

from hepta import hia_program_native as native
from hepta.hia_program import verify_program
from hepta.hia_leaf_stream import _identity, FLAGS
from hepta.hia_leaf_registers import validate
from hepta.hia_leaf_facts import analyze, need
from hepta.hia_leaf_indexed import indexed, address_table
from experiments.hia_leaf_pairs.paired import PairFlow


class WordFlow(PairFlow):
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
            # mov word ptr [r13 + r15 + disp8], r8w. The prefix and
            # REX.RXB precede opcode 89 with a SIB and signed offset.
            need((dst, idx, state) == ('r13', 'r15', 'r8') and k in (0, 2, 4, 6),
                 'word store addressing')
            c.emit(bytes((0x66, 0x47, 0x89, 0x44, 0x3d, k)))
            c.shift_imm('shr', state, 16)
        c.alu_imm('add', idx, 8)
        c.cmp(idx, 'r10')
        c.jcc('b', loop)
        c.jmp(self.block_label(header))
        c.label(slow)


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
        leaf = WordFlow(emitter, fn, n)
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
    path = folder / 'store16.so'
    with (folder / 'store16.o').open('xb') as f:
        f.write(obj)
    need(not path.exists(), 'new artifact')
    subprocess.run(['cc', *FLAGS, 'store16.o', '-o', path.name], cwd=folder, timeout=30, check=True)
    native.inspect_owned_shared_elf(path.read_bytes(), tuple(sorted(dict(exports))))
    need(emit(program, exports) == (obj, report), 'repeated emission')
    return report
