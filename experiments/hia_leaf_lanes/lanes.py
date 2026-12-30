"""Private four-way histogram updates for one frozen verified HIA Core."""
from hashlib import sha256
import subprocess

from hepta import hia_program_native as native
from hepta.hia_program import verify_program
from hepta.hia_leaf_stream import _identity, FLAGS
from hepta.hia_leaf_flow import Flow
from hepta.hia_leaf_registers import validate
from hepta.hia_leaf_facts import analyze, need
from hepta.hia_leaf_indexed import indexed

CORE = 'fb52d2d9763e7ae54d515912e7eba3ab2260d469c14b2f400e087998443999b3'
EXTRA = 3 * 256 * 8


class Lanes(Flow):
    def __init__(self, *args):
        super().__init__(*args)
        self.use_tables = True
        self.applied = 0
        if self.fn['name'] == 'histogram':
            self.frame += EXTRA
            need(self.frame <= native.MAX_FRAME_BYTES, 'private histogram frame')

    def unroll(self, header):
        if self.fn['name'] == 'histogram' and header['id'] == 'scan':
            args = [(p['name'], j) for p in header['params']
                    for j in range(1 if p['type'] == 'usize' else 2)]
            need([self.locations[p] for p in args] == ['rbx', 'r12', 'r13', 'r14', 'r15'],
                 'unexpected scan register allocation')
            self.accumulate()
            self.applied += 1
        super().unroll(header)

    def accumulate(self):
        """Emit a long-input prefix. Keep the original tail and error paths."""
        c = self.c
        out, idx, n, src = 'r13', 'r15', 'r12', 'rbx'
        private = ('r8', 'r9', 'rsi')
        lanes = ('rdi', *private)
        slow, zero, bulk, merge, skip = [self.label(s) for s in ('slow', 'zero', 'bulk', 'merge', 'skip')]
        c.alu_imm('cmp', n, 4096)
        c.jcc('b', slow)
        c.mov_rr('r10', n)
        c.alu_imm('sub', 'r10', 7)
        c.cmp(idx, 'r10')
        c.jcc('ae', slow)
        c.mov_rr('rdi', out)
        # The ordinary prologue allocates and probes the enlarged stack frame.
        for i, reg in enumerate(private):
            c.lea(reg, 'rsp', i*2048)
        c.xor('rcx', 'rcx')
        c.xor('rax', 'rax')
        c.label(zero)
        for reg in private:
            indexed(c, 'write64', 'rax', reg, 'rcx', 8)
        c.alu_imm('add', 'rcx', 1)
        c.alu_imm('cmp', 'rcx', 256)
        c.jcc('b', zero)
        c.align(32)
        c.label(bulk)
        for i in range(8):
            indexed(c, 'read8', 'rax', src, idx, 1, i)
            indexed(c, 'add64', 1, lanes[i % 4], 'rax', 8)
        c.alu_imm('add', idx, 8)
        c.cmp(idx, 'r10')
        c.jcc('b', bulk)
        c.xor('rcx', 'rcx')
        c.label(merge)
        indexed(c, 'read64', 'rax', private[0], 'rcx', 8)
        for reg in private[1:]:
            indexed(c, 'read64', 'rdx', reg, 'rcx', 8)
            c.add('rax', 'rdx')
        # Do not introduce accesses to caller bins absent from the input.
        c.test('rax', 'rax')
        c.jcc('e', skip)
        indexed(c, 'read64', 'rdx', out, 'rcx', 8)
        c.add('rax', 'rdx')
        indexed(c, 'write64', 'rax', out, 'rcx', 8)
        c.label(skip)
        c.alu_imm('add', 'rcx', 1)
        c.alu_imm('cmp', 'rcx', 256)
        c.jcc('b', merge)
        c.label(slow)


def emit(program, exports):
    identity = _identity()
    checked = verify_program(program)
    need(checked.canonical_bytes == program.canonical_bytes and checked.structured_bytes is None
         and sha256(checked.canonical_bytes).hexdigest() == CORE, 'frozen state workload Core only')
    ordinary = native.emit_program_machine(checked, foreign_buffer_exports=exports)
    doc = checked.as_dict()
    need(dict(ordinary.foreign_buffer_exports) == {'histogram': 1048576, 'json_marks': 1048576},
         'frozen borrowed exports')
    emitter = native._Emitter(doc, checked.scalar_entrypoints, foreign_buffer_exports=ordinary.foreign_buffer_exports)
    emitter.c = native.Code(move_immediate='mov32_if_exact', alu_immediate='imm8_if_exact')
    leaves = []
    for n, fn in enumerate(doc['functions']):
        validate(fn)
        leaf = Lanes(emitter, fn, n)
        _, actions = analyze(fn)
        leaf.omit = {id(b['ops'][i]): reason for b in fn['blocks']
                     for i, reason in actions[b['id']].items()}
        leaf.render()
        leaves.append(leaf)
    need(sum(leaf.applied for leaf in leaves) == 1, 'exactly one prefix')
    for fn in doc['functions']:
        emitter.wrapper(fn)
    for leaf in leaves:
        leaf.emit_tables()
    text, relocations = emitter.c.finalize()
    need(len(text) <= native.MAX_TEXT_BYTES and tuple(sorted(emitter.exports)) == ordinary.exports,
         'text budget and exports')
    obj = native.write_elf_object(text, emitter.symbols, relocations, text_alignment=16)
    need(len(obj) <= native.MAX_ARTIFACT_BYTES and
         native._inspect_object(obj, ordinary.exports)['undefined'] == ['abort'], 'ELF imports')
    need(identity == _identity(), 'backend changed')
    return obj, dict(core_sha256=checked.sha256, ordinary_object_sha256=ordinary.sha256,
                     backend=identity, frames=dict(emitter.frames), object_sha256=sha256(obj).hexdigest(),
                     text_bytes=len(text), machine_refinement_proved=False, production_qualified=False)


def build(program, folder, exports):
    obj, report = emit(program, exports)
    path = folder / 'lanes.so'
    with (folder / 'lanes.o').open('xb') as f:
        f.write(obj)
    need(not path.exists(), 'new artifact')
    subprocess.run(['cc', *FLAGS, 'lanes.o', '-o', path.name], cwd=folder, timeout=30, check=True)
    native.inspect_owned_shared_elf(path.read_bytes(), tuple(sorted(dict(exports))))
    need(emit(program, exports) == (obj, report), 'repeated emission')
    return report
