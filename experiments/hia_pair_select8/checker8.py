"""An experimental checker for the fixed unsigned pair leaf, outside release selection."""
from hashlib import sha256
import z3
from hepta.hia_safe_core_leaf_elf import bind_pair_artifact
from tools.qualify_hia_pair_select import request_for


def require(ok, message):
    if not ok:
        raise ValueError(message)


def prove_words(text, relation, reverse):
    """Decode only the allowed MOV, CMP, CMOVcc, RET layout."""
    require(type(text) is bytes and len(text) == 8 and
            text[0] == 0x89 and text[2:5] == b'\x39\xf7\x0f' and text[7] == 0xc3,
            'expected the fixed complete leaf')
    require((text[1], text[6]) in ((0xf0, 0xc7), (0xf8, 0xc6))
            and 0x42 <= text[5] <= 0x47, 'unrecognized instruction form')
    rdi, rsi = z3.BitVecs('rdi rsi', 64)
    x, y = z3.Extract(31, 0, rdi), z3.Extract(31, 0, rsi)
    target = (x == y, x != y, z3.ULT(x, y), z3.ULE(x, y), z3.UGT(x, y), z3.UGE(x, y))[relation]
    result = z3.If(target, y, x) if reverse else z3.If(target, x, y)
    # Decode MOV.reg and CMOV.r/m. Derive borrow and zero from subtraction.
    wide = z3.ZeroExt(1, x) - z3.ZeroExt(1, y)
    cf, zf = z3.Extract(32, 32, wide) == 1, z3.Extract(31, 0, wide) == 0
    cond = (cf, z3.Not(cf), zf, z3.Not(zf), z3.Or(cf, zf),
            z3.And(z3.Not(cf), z3.Not(zf)))[text[5] - 0x42]
    fallback = y if text[1] == 0xf0 else x
    selected = x if text[6] == 0xc7 else y
    rax = z3.ZeroExt(32, z3.If(cond, selected, fallback))
    solver = z3.SolverFor('QF_BV')
    solver.set(timeout=3000)
    require(solver.check() == z3.sat, 'empty or unknown input domain')
    solver.add(rax != z3.ZeroExt(32, result))
    answer = solver.check()
    if answer == z3.sat:
        raise ValueError('different unsigned result')
    require(answer == z3.unsat, 'incomplete proof')


def verify(program, obj, final, literal):
    checked, name, request = request_for(program)
    owned = bind_pair_artifact(obj, final, name)
    require(owned['entry'] == 0 and owned['text'] == literal, 'fixed Lean body differs')
    prove_words(owned['text'], *request)
    return {'image_binding': owned['binding'],
            'subject': {'core_sha256': checked.sha256, 'entry_symbol': name,
                        'object_sha256': sha256(obj).hexdigest(),
                        'final_image_sha256': sha256(final).hexdigest()},
            'profile': 'offline-unsigned-pair8-register-result.v1',
            'obligations': [{'name': 'nonempty-domain', 'result': 'sat'},
                            {'name': 'return-value-disagreement', 'result': 'unsat'}],
            'agent_release_receipt': False}


def negative_controls(bodies):
    for mutant, reason in ((bodies[4, 0], 'different unsigned result'),
                           (bodies[2, 1], 'different unsigned result'),
                           (bodies[2, 0][:-1], 'expected the fixed complete leaf')):
        try:
            prove_words(mutant, 2, 0)
        except ValueError as exc:
            require(str(exc) == reason, 'wrong refusal')
        else:
            raise ValueError('incorrect body accepted')
    return 3
