# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Encode the two Core programs separately over shared arbitrary bit-vector inputs."""
from functools import lru_cache

BITS = {"u8": 8, "u32": 32, "u64": 64, "usize": 64}
FUNCTION = {"int.add.wrap": "bvadd", "int.sub.wrap": "bvsub", "int.mul.wrap": "bvmul",
            "bit.and": "bvand", "bit.or": "bvor", "bit.xor": "bvxor"}


def miter(left, right):
    if left.word != right.word or len(left.parameters) != len(right.parameters):
        raise ValueError("incompatible domain")
    sort = f"(_ BitVec {BITS[left.word]})"
    commands = ["(set-logic QF_BV)"]
    inputs = [f"x{i}" for i in range(len(left.parameters))]
    for x in inputs:
        commands.append(f"(declare-fun {x} () {sort})")
    observed = []
    for prefix, program in (("lhs", left), ("rhs", right)):
        names = dict(zip(program.parameters, inputs, strict=True))
        for i, (dst, op, a, b) in enumerate(program.rows):
            term = f"({FUNCTION[op]} {names[a]} {names[b]})"
            names[dst] = f"{prefix}{i}"
            commands.append(f"(define-fun {names[dst]} () {sort} {term})")
        observed.append(names[program.result])
    commands.extend([f"(assert (distinct {observed[0]} {observed[1]}))", "(check-sat)"])
    return ("\n".join(commands)+"\n").encode("ascii")


@lru_cache(maxsize=1)
def library():
    # The distribution's runtime often ships without z3py.
    import ctypes as c
    import ctypes.util
    from pathlib import Path
    name = c.util.find_library("z3")
    if not name:
        import z3
        folder = Path(z3.__file__).resolve().parent/"lib"
        name = next((str(p) for p in (folder/"libz3.so", folder/"libz3.dylib") if p.is_file()), None)
    if not name:
        raise ValueError("libz3 required")
    api = c.CDLL(name)
    ptr, text = c.c_void_p, c.c_char_p
    for key, result, args in (("Z3_mk_config", ptr, []), ("Z3_del_config", None, [ptr]),
                              ("Z3_mk_context", ptr, [ptr]), ("Z3_del_context", None, [ptr]),
                              ("Z3_get_full_version", text, []),
                              ("Z3_eval_smtlib2_string", text, [ptr, text])):
        f = getattr(api, key)
        f.restype = result
        f.argtypes = args
    return api


def solve(text):
    api = library()
    config = api.Z3_mk_config()
    ctx = api.Z3_mk_context(config)
    api.Z3_del_config(config)
    try:
        output = api.Z3_eval_smtlib2_string(ctx, b"(set-option :timeout 30000)\n"+text)
        return output.decode("ascii").strip()
    finally:
        api.Z3_del_context(ctx)
