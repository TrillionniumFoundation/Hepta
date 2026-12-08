"""Execute exact HIA selectors and independently decode their A64 words.

This is a hosted native component oracle. It cannot confer target execution,
full cold, or installed-package authority. The selector author text and emitter
dependency closure are copied exactly from the selected clean source; a native
HIA compiler constructs and executes that component under the original limits.
The independent decoder implements instruction effects, register-31 roles and
the minimum cost over all possible MOVZ/MOVN starting halfwords.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import itertools
import json
from pathlib import Path
import struct
import subprocess
import time
import traceback

MASK = (1 << 64) - 1
CAPACITY = 1 << 20
ROOT = Path(__file__).resolve().parents[1]
REGISTERS = (9, 10, 2, 11, 31, 29, 1, 0)

COMMON = '''def read_record(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def write_record(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0
'''

CONSTANT_ENTRY = '''def component(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if (length(s) & 15) != 0 or length(s) > 524288:
        return 4294967295
    count = length(s) >> 4
    if length(o) < count * 24 or length(w) < 112:
        return 4294967294
    state_put32(w, 48, 2)
    i = 0
    while i < count:
        reg = read_record(s, i * 16)
        if reg > 31:
            return 4294967295
        value = read_record(s, i * 16 + 8)
        at = i * 24
        state_put32(w, 56, at + 8)
        a64_constant(o, w, reg, value)
        write_record(o, at, (state_get32(w, 56) - at - 8) >> 2)
        i = i + 1
    return count * 24
'''

MEMORY_ENTRY = '''def component(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if (length(s) & 31) != 0 or length(s) > 1048576:
        return 4294967295
    count = length(s) >> 5
    if length(o) < count * 32 or length(w) < 112:
        return 4294967294
    state_put32(w, 48, 2)
    i = 0
    while i < count:
        opcode = read_record(s, i * 32)
        reg = read_record(s, i * 32 + 8)
        base = read_record(s, i * 32 + 16)
        disp = read_record(s, i * 32 + 24)
        if reg > 7 or base > 7:
            return 4294967295
        at = i * 32
        state_put32(w, 40, 0)
        state_put32(w, 56, at + 8)
        mem(o, w, opcode, reg, base, disp)
        value = ((state_get32(w, 56) - at - 8) >> 2) | (state_get32(w, 40) << 32)
        write_record(o, at, value)
        i = i + 1
    return count * 32
'''


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def emit(path, raw):
    with path.open('xb') as f:
        f.write(raw)
    return pin(raw)


def identity():
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT, text=True, timeout=15).strip()
    value = {'commit': git('rev-parse', 'HEAD'), 'tree': git('rev-parse', 'HEAD^{tree}'),
             'worktree_clean': not git('status', '--porcelain', '--untracked-files=all')}
    if not value['worktree_clean']:
        raise ValueError('selector qualification requires its exact clean source')
    return value


def component(kind):
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program
    from tools import generate_hia_selfhost_aarch64 as original
    from tools.hia_selfhost_aarch64_compact_codegen import SOURCE
    old, _ = original.source_program()
    functions = original._functions(old)
    selected = original._functions(SOURCE)
    closure = ['emit4', 'emit_bytes', 'emit', 'state_get32', 'state_put32']
    author = CONSTANT_ENTRY if kind == 'constant' else MEMORY_ENTRY
    body = [selected['a64_constant']]
    if kind == 'memory':
        body += [selected['mem'], functions['a64_register'], functions['fail']]
    text = author + '\n' + COMMON + '\n' + '\n\n'.join(body + [functions[n] for n in closure]) + '\n'
    nodes = ast.parse(text).body
    retained = original.retained
    retained.strip_redundant_store_masks(nodes)
    retained.fold_authoring_literals(nodes)
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = retained.total_scalar_functions(nodes)
    output = []
    for node in nodes:
        builder = retained.Builder(node, names, signatures, total)
        builder.statements(node.body)
        output.append({'name': names[node.name], 'params': [builder.param(p) for p in builder.params],
                       'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                       'entry': 'b0', 'blocks': builder.blocks})
    document = retained.compact_authoring_cfg({'schema': 'hepta.hia.program.v9',
        'module': 'a64_compact_' + kind + '_component', 'functions': output})
    verify_program(document)
    return render_assembly(document).encode(), {'author': pin(text.encode()),
        'selector_author': pin(SOURCE.encode()),
        'retained_dependency_author': {n: pin(functions[n].encode()) for n in closure},
        'function_names': names}, text.encode()


def moves_cost(value):
    """Enumerate every initial halfword for both architectural initializers."""
    parts = [(value >> (16 * i)) & 65535 for i in range(4)]
    z = min(1 + sum(parts[j] != 0 for j in range(4) if j != i) for i in range(4))
    n = min(1 + sum(parts[j] != 65535 for j in range(4) if j != i) for i in range(4))
    return min(z, n), 'MOVZ' if z <= n else 'MOVN'


def decode_move(word):
    if type(word) is not int or not 0 <= word < 1 << 32:
        raise ValueError('one complete instruction word required')
    kind = {0xD2800000: 'MOVZ', 0x92800000: 'MOVN', 0xF2800000: 'MOVK'}.get(word & 0xFF800000)
    if kind is None:
        raise ValueError('not a 64-bit wide-move instruction')
    return kind, word & 31, (word >> 21) & 3, (word >> 5) & 65535


def decode_constant(words, reg, expected):
    if not 1 <= len(words) <= 4:
        raise ValueError('one through four wide moves required')
    value, seen = 0, set()
    for i, word in enumerate(words):
        kind, rd, half, immediate = decode_move(word)
        if rd != reg or half in seen or (i == 0) != (kind != 'MOVK'):
            raise ValueError('invalid initial move, destination, or repeated halfword')
        seen.add(half)
        field = immediate << (half * 16)
        if kind == 'MOVZ':
            value = field
        elif kind == 'MOVN':
            value = (~field) & MASK
        else:
            value = (value & ~(65535 << (half * 16))) | field
    minimum, start = moves_cost(expected)
    if value != expected or len(words) != minimum or decode_move(words[0])[0] != start:
        raise ValueError('constant bits, minimum length, or MOVZ tie-break differ')
    # Architectural Rd=31 is XZR, never SP, for every wide move.
    return {'destination': 'XZR' if reg == 31 else 'X' + str(reg), 'value': value}


def memory_effect(words, opcode, reg, base, disp):
    """Interpret only the legal emitted instruction forms with separate SP/ZR."""
    registers = [((i + 1) * 0x102030405060708) & MASK for i in range(31)]
    stack = 0x123456789ABCDEF0
    original = registers.copy()
    rd, rn = REGISTERS[reg], REGISTERS[base]
    base_value = stack if rn == 31 else original[rn]
    expected_address = (base_value + disp) & MASK
    expected_store = 0 if rd == 31 else original[rd]
    accesses = []
    def value(index, *, sp=False):
        return (stack if sp else 0) if index == 31 else registers[index]
    def write(index, result, *, sp=False):
        nonlocal stack
        if index == 31:
            if sp:
                stack = result & MASK
        else:
            registers[index] = result & MASK
    for word in words:
        tag = word & 0xFF800000
        if tag in (0xD2800000, 0x92800000, 0xF2800000):
            kind, target, half, immediate = decode_move(word)
            part = immediate << (half * 16)
            result = part if kind == 'MOVZ' else ((~part) & MASK if kind == 'MOVN'
                else (value(target) & ~(65535 << (half * 16))) | part)
            write(target, result)
        elif word & 0xFF000000 in (0x91000000, 0xD1000000):
            target, source = word & 31, (word >> 5) & 31
            immediate = ((word >> 10) & 4095) << (12 if word & (1 << 22) else 0)
            result = value(source, sp=True) + (-immediate if word & (1 << 30) else immediate)
            write(target, result, sp=True)
        elif word & 0xFFE0FC00 in (0x8B206000, 0xCB206000):
            target, source, rm = word & 31, (word >> 5) & 31, (word >> 16) & 31
            operand = value(rm)
            result = value(source, sp=True) + (-operand if word & (1 << 30) else operand)
            write(target, result, sp=True)
        elif word & 0xFFC00000 in (0xF9400000, 0xF9000000):
            target, source = word & 31, (word >> 5) & 31
            address = (value(source, sp=True) + (((word >> 10) & 4095) * 8)) & MASK
            load = bool(word & (1 << 22))
            accesses.append(('load' if load else 'store', address, value(target)))
            if load:
                write(target, address ^ 0xA5A5A5A55A5A5A5A)
        elif word & 0xFFE00C00 in (0xF8400000, 0xF8000000):
            target, source = word & 31, (word >> 5) & 31
            offset = (word >> 12) & 511
            offset -= 512 if offset & 256 else 0
            address = (value(source, sp=True) + offset) & MASK
            load = bool(word & (1 << 22))
            accesses.append(('load' if load else 'store', address, value(target)))
            if load:
                write(target, address ^ 0xA5A5A5A55A5A5A5A)
        else:
            raise ValueError('unsupported memory-selector instruction: ' + hex(word))
    signed = disp if disp < 1 << 63 else disp - (1 << 64)
    amount = abs(signed)
    if opcode == 141:
        if accesses or value(rd, sp=True) != expected_address:
            raise ValueError('address selector changed the address or SP destination')
        minimum = 1 if amount <= 4095 else moves_cost(amount)[0] + 2
    else:
        if len(accesses) != 1 or accesses[0][0] != ('load' if opcode == 139 else 'store') or accesses[0][1] != expected_address:
            raise ValueError('memory selector changed the access kind or address')
        if opcode == 137 and accesses[0][2] != expected_store:
            raise ValueError('store selected SP in place of the architectural zero register')
        if opcode == 139 and value(rd) != (0 if rd == 31 else expected_address ^ 0xA5A5A5A55A5A5A5A):
            raise ValueError('load selected SP or changed the destination value')
        short = (0 <= signed <= 32760 and signed % 8 == 0) or -256 <= signed <= 255
        minimum = 1 if short else moves_cost(amount)[0] + 2
    if len(words) != minimum:
        raise ValueError('memory selector did not use the declared shortest legal addressing form')


def constant_batches():
    for background in (0, MASK):
        for half in range(4):
            for start in (0, 32768):
                values = [(9, (background & ~(65535 << (half * 16))) | (v << (half * 16)))
                          for v in range(start, start + 32768)]
                yield f'halfword-{background != 0:d}-{half}-{start}', values
    parts = (0, 1, 0x7FFF, 0x8000, 0xFFFE, 0xFFFF)
    values = [sum(v << (16 * i) for i, v in enumerate(combination))
              for combination in itertools.product(parts, repeat=4)]
    yield 'composite-halfwords', [(9, value) for value in values]
    specials = [0, 1, 65535, 65536, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF,
                0x100000000, 0x7FFFFFFFFFFFFFFF, 0x8000000000000000, MASK]
    yield 'all-registers-and-width-boundaries', list(itertools.product(range(32), specials))


def memory_batches():
    values = sorted(set(list(range(-9, 10)) + [-32769, -32768, -4097, -4096, -4095,
        -257, -256, -255, 254, 255, 256, 257, 4095, 4096, 4097, 32759, 32760,
        32761, 32767, 32768, 32769, 65535, 65536, 0x7FFFFFFF, 0x80000000,
        0xFFFFFFFF, 0x100000000, (1 << 63) - 1, -(1 << 63)]))
    records = [(op, reg, base, disp & MASK) for op, reg, base, disp
               in itertools.product((139, 137, 141), range(8), range(8), values)]
    for start in range(0, len(records), 32768):
        yield 'memory-boundaries-' + str(start), records[start:start + 32768]
    # Invalid private helper parameters are outside the proved compiler domain;
    # this records the new explicit fail-before-emission behavior, not old parity.
    yield 'private-invalid-opcodes', [(op, reg, base, disp & MASK)
        for op, reg, base, disp in itertools.product((0, 138, 140, MASK), (0, 4, 7), (0, 4, 5), (0, 1, -1, 4096))]


def qualify(args):
    from tools.qualify_hia_selfhost import compile_stage, invoke, _compile_observation_size
    args.output.mkdir(mode=0o700)
    started = time.monotonic_ns()
    report = {'schema': 'hepta.hia.aarch64-compact-selector-oracle.v1', 'passed': False,
        'scope': 'HOSTED_NATIVE_SELECTOR_COMPONENT_ORACLE_ONLY', 'native_target_execution': False,
        'full_cold_qualified': False, 'installed_package_qualified': False, 'automatic_retries': 0,
        'components': {}, 'batches': [], 'source_identity_before': identity()}
    try:
        source_paths = ['tools/hia_selfhost_aarch64_compact_codegen.py',
            'tools/generate_hia_selfhost_aarch64.py', 'tools/hia_selfhost_aarch64_codegen.py',
            'tools/generate_hia_selfhost.py', 'tools/qualify_hia_selfhost.py',
            'tools/hia_selfhost_child.py', 'tools/qualify_hia_aarch64_compact_selectors.py']
        originals = {name: (ROOT / name).read_bytes() for name in source_paths}
        report['source_manifest'] = {name: pin(raw) for name, raw in originals.items()}
        compiler = args.compiler.read_bytes()
        if sha256(compiler).hexdigest() != args.compiler_sha256 or len(compiler) > CAPACITY:
            raise ValueError('explicit native compiler bytes differ or exceed original image limit')
        report['compiler'] = {'path': str(args.compiler), **pin(compiler), 'source_cold_authority_claimed': False}
        totals = {'constant': 0, 'memory': 0, 'private_invalid': 0}
        first_words = None
        for kind, batches, width, fields in (('constant', constant_batches(), 24, 2),
                                            ('memory', memory_batches(), 32, 4)):
            raw, proof, author = component(kind)
            emit(args.output / (kind + '.hepta'), raw)
            emit(args.output / (kind + '.author.py'), author)
            image, receipt = compile_stage(args.output, kind + '-component', args.compiler, raw)
            image_raw = image.read_bytes()
            report['components'][kind] = {'source': pin(raw), 'author_proof': proof,
                                         'image': pin(image_raw), 'construction': receipt}
            for label, records in batches:
                source = b''.join(struct.pack('<' + 'Q' * fields, *row) for row in records)
                result, output = invoke(args.output, label, image, source)
                size = _compile_observation_size(result, output, image_format='flat-x86-64',
                    compiler_sha256=sha256(image_raw).hexdigest(), source_sha256=sha256(source).hexdigest(), input_bytes=len(source))
                row = {'kind': kind, 'label': label, 'records': len(records), 'receipt': result}
                report['batches'].append(row)
                if size != len(records) * width or output[size:] != bytes([0xA5]) * (CAPACITY - size):
                    raise ValueError({'component_result_rejected': label, 'size': size})
                for i, record in enumerate(records):
                    chunk = output[i * width:(i + 1) * width]
                    header = struct.unpack_from('<Q', chunk)[0]
                    count, status = header & 0xFFFFFFFF, header >> 32
                    if count > (width - 8) // 4:
                        raise ValueError('selector wrote more than its maximum instruction count')
                    words = list(struct.unpack_from('<' + 'I' * count, chunk, 8))
                    if chunk[8 + count * 4:] != bytes([0xA5]) * (width - 8 - count * 4):
                        raise ValueError('selector changed retained unused output bytes')
                    if kind == 'constant':
                        if status:
                            raise ValueError('constant component returned unexpected status')
                        decode_constant(words, *record)
                        totals['constant'] += 1
                        first_words = first_words or (words, record)
                    elif record[0] not in (139, 137, 141):
                        if status != 69 or words:
                            raise ValueError('invalid private opcode did not fail before emission')
                        totals['private_invalid'] += 1
                    else:
                        if status:
                            raise ValueError('memory component returned unexpected status')
                        memory_effect(words, *record)
                        totals['memory'] += 1
                row['independent_decode_passed'] = True
                print(json.dumps({'selector_batch': label, 'records': len(records), 'passed': True}), flush=True)
        # A decoder that silently accepts malformed machine words is not an oracle.
        words, record = first_words
        controls = [([], record), ([words[0] ^ (1 << 31)], record),
                    ([words[0] ^ 1], record), ([words[0] ^ (1 << 5)], record)]
        for altered, parameters in controls:
            try:
                decode_constant(altered, *parameters)
            except ValueError:
                pass
            else:
                raise ValueError('independent decoder accepted an invalid negative control')
        if identity() != report['source_identity_before'] or args.compiler.read_bytes() != compiler:
            raise ValueError('source identity or native compiler changed')
        if any((ROOT / name).read_bytes() != raw for name, raw in originals.items()):
            raise ValueError('selector or observer dependency changed')
        report.update(passed=True, totals=totals, decoder_negative_controls=len(controls),
                      source_identity_after=identity(), complete_input_before_after_equal=True,
                      x31_roles={'wide_move': 'XZR', 'address_Rn_Rd': 'SP',
                                 'load_store_Rn': 'SP', 'load_store_Rt': 'XZR'},
                      minimum_cost_rule='enumerate both initializers at each of four halfword positions')
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
    report['elapsed_ns'] = time.monotonic_ns() - started
    emit(args.output / 'REPORT.json', (json.dumps(report, sort_keys=True, indent=2) + '\n').encode())
    print(json.dumps({key: report[key] for key in ('passed', 'scope', 'totals', 'error') if key in report}), flush=True)
    return 0 if report['passed'] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--compiler-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.compiler = args.compiler.resolve(strict=True)
    args.output = args.output.resolve()
    return qualify(args)


if __name__ == '__main__':
    raise SystemExit(main())
