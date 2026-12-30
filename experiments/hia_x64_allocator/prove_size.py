"""Optional all-u64 policy check. Decode size.o as data, never execute it."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import z3

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_link import parts, check

WORD = 1 << 64
CAP = 16 << 20
WRAPPER = bytes.fromhex(
    '55 4889e5 4881ec60000000 4889f8 488985a0ffffff 4889f0 488985b0ffffff '
    '488dbda0ffffff 488db5c0ffffff e8')
RETURN = bytes.fromhex('488b85c0ffffff c9c3')
OUTPUT = bytes.fromhex('488b95f8ffffff 48898200000000 c9c3')
x, y = z3.Ints('input0 input1')
DOMAIN = z3.And(x >= 0, x < WORD, y >= 0, y < WORD)


def decide(formula):
    solver = z3.Solver()
    solver.set(timeout=5000)
    solver.add(DOMAIN, formula)
    answer = solver.check()
    check(answer != z3.unknown, 'solver returned unknown')
    return None if answer == z3.unsat else [solver.model().eval(i, model_completion=True).as_long()
                                           for i in (x, y)]


def signed(text, offset):
    return struct.unpack_from('<i', text, offset)[0]


def target(text, at):
    # Exact SysV wrapper: saves rdi, rsi in 16-byte argument slots and retrieves
    # the result qword from a disjoint output slot in its own 96-byte frame.
    check(text.startswith(WRAPPER, at), 'unexpected argument wrapper')
    pc = at + len(WRAPPER)
    check(text.startswith(RETURN, pc + 4), 'unexpected return wrapper')
    return pc + 4 + signed(text, pc)


def paths(text, entry, end):
    check(text.startswith(bytes.fromhex('55 4889e5 4881ec'), entry), 'bad frame')
    frame = signed(text, entry + 7)
    check(16 <= frame <= 4096 and frame % 16 == 0, 'bad frame extent')
    check(text.startswith(bytes.fromhex('488b0424 4889b5f8ffffff'), entry + 11),
          'missing stack probe or output save')
    # rdi points to the caller's argument area. The output pointer at -8 is
    # reserved for the return sequence. No other operation uses that slot.
    work = [(entry + 22, {}, None, None, z3.BoolVal(True))]
    visited = set()
    while work:
        pc, slots, a, c, condition = work.pop()
        while True:
            check(entry <= pc < end, 'edge crosses a function boundary')
            start = pc
            op = text[pc:pc+3]
            if text.startswith(OUTPUT, pc):
                check(a is not None, 'uninitialized result')
                visited.update(range(pc, pc+len(OUTPUT)))
                yield condition, a
                break
            if op == b'\x48\x8b\x87':
                offset = signed(text, pc+3)
                check(offset in (0, 16), 'bad argument access')
                a, pc = (x if offset == 0 else y), pc + 7
            elif op in (b'\x48\x89\x85', b'\x48\x8b\x85', b'\x48\x8b\x8d'):
                offset = signed(text, pc+3)
                check(-frame <= offset <= -16 and offset % 8 == 0, 'bad stack access')
                if op[1] == 0x89:
                    check(a is not None, 'uninitialized stack write')
                    slots[offset] = a
                elif op[2] == 0x85:
                    a = slots[offset]
                else:
                    c = slots[offset]
                pc += 7
            elif op[:2] in (b'\x48\xb8', b'\x48\xb9'):
                value = z3.IntVal(struct.unpack_from('<Q', text, pc+2)[0])
                if op[1] == 0xb8:
                    a = value
                else:
                    c = value
                pc += 10
            elif op == b'\x48\x39\xc8' and text[pc+3] == 15:
                check(text.startswith(bytes.fromhex('c0 0fb6c0'), pc+5), 'bad setcc/movzx')
                flag = {0x94: a == c, 0x95: a != c, 0x96: a <= c, 0x97: a > c}[text[pc+4]]
                a, pc = z3.If(flag, 1, 0), pc + 9
            elif text.startswith(bytes.fromhex('4885c0 0f84'), pc):
                pc += 9
                delta = signed(text, pc-4)
                check(delta >= 0, 'unexpected loop')
                work.append((pc + delta, slots.copy(), a, c, z3.And(condition, a == 0)))
                condition = z3.And(condition, a != 0)
            elif text[pc] == 0xe9:
                delta = signed(text, pc+1)
                check(delta >= 0, 'unexpected loop')
                visited.update(range(pc, pc+5))
                pc += 5 + delta
                continue
            elif op == b'\x48\x01\xc8':
                a, pc = (a + c) % WORD, pc + 3
            elif text.startswith(bytes.fromhex('480fafc1'), pc):
                # imul's low 64 bits equal unsigned multiplication modulo 2^64.
                # Prove that reaching this operation already excludes truncation.
                check(decide(z3.And(condition, a*c >= WORD)) is None, 'multiplication can wrap')
                a, pc = a*c, pc + 4
            else:
                raise ValueError(f'unsupported instruction at {pc}')
            visited.update(range(start, pc))
    check(visited == set(range(entry+22, end)), 'uncovered instruction region')


def prove(text, symbols):
    a, b = symbols['hia_alloc_size'], symbols['hia_alloc_check']
    check(b-a == len(text)-b == len(WRAPPER)+4+len(RETURN), 'wrapper layout')
    size, saved = target(text, a), target(text, b)
    check(size == 0 and size < saved < a, 'internal call target')
    wanted = {
        'hia_alloc_size': z3.If(z3.And(x*y > 0, x*y <= CAP), x*y + 16, 0),
        'hia_alloc_check': z3.If(z3.And(x > 16, x <= CAP + 16, y == WORD-1-x), x, 0)}
    counts = {}
    for name, begin, end in [('hia_alloc_size', size, saved), ('hia_alloc_check', saved, a)]:
        covered = []
        for condition, result in paths(text, begin, end):
            check(decide(condition) is not None, 'vacuous path')
            witness = decide(z3.And(condition, result != wanted[name]))
            if witness is not None:
                return {'counterexample': witness, 'name': name}
            covered.append(condition)
        check(decide(z3.Not(z3.Or(*covered))) is None, 'input not covered')
        counts[name] = len(covered)
    return {'feasible_paths_without_counterexample': counts, 'coverage_complement': 'unsat'}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('object', type=Path)
    raw = cli.parse_args().object.read_bytes()
    original, symbols, relocs = parts(raw)
    check(not relocs and set(symbols) == {'hia_alloc_size', 'hia_alloc_check'}, 'unexpected imports')
    proof = prove(original, symbols)
    check('counterexample' not in proof, str(proof))
    # Perturb only data supplied to the model, never any executed file.
    refusals = []
    for tag, pattern, replacement in [
            ('max_payload', b'\x48\xb9' + struct.pack('<Q', CAP), CAP - 1),
            ('header_size', b'\x48\xb9' + struct.pack('<Q', 16), 15),
            ('metadata_check', b'\x48\xb9' + struct.pack('<Q', WORD - 1), WORD - 2)]:
        altered = original.replace(pattern, pattern[:2] + struct.pack('<Q', replacement), 1)
        failure = prove(altered, symbols)
        check('counterexample' in failure, 'mutant survived')
        refusals.append(tag)
    print(json.dumps({**proof, 'image_sha256': sha256(raw).hexdigest(), 'solver': z3.get_version_string(),
                      'counterexample_found_for': refusals, 'scope': 'two leaf scalar policies only'},
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
