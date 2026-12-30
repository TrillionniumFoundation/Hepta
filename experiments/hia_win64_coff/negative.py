# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rejection controls. Mutated object streams are data only."""
from fixtures import need,program
from coff import inspect,prove,pe,UNWIND
import frame_model


def plans(run,asm):
    valid=program(1,"good",["mov r0 r1"])
    bad={
        "arity0":program(0,"zero",["lit r0 00000000"]),
        "arity7":program(7,"seven",["mov r0 r1"]),
        "name64":program(1,"a"*64,["mov r0 r1"]),
        "name_symbol":program(1,"b.c",["mov r0 r1"]),
        "read_undefined":program(1,"foo",["mov r0 r2"]),
        "return_undefined":program(1,"foo",["mov r2 r1"]),
        "cmov_without_flags":program(1,"foo",["mov r0 r1","clt r0 r1"]),
        "ceq_after_add":program(1,"foo",["mov r0 r1","add r0 r1","ceq r0 r1"]),
        "flags_after_xor":program(1,"foo",["mov r0 r1","cmp r0 r1","xor r0 r1","cge r0 r1"]),
        "foreign_op":program(1,"foo",["mov r0 r1","div r0 r1"]),
        "literal_case":program(1,"foo",["lit r0 fffFffff"]),
        "register9":program(1,"foo",["mov r9 r1","mov r0 r9"]),
        "steps129":program(1,"foo",["mov r0 r1"]*129),
        "trailing_token":valid+b"ret\n","missing_newline":valid[:-1],
        "length4097":valid.ljust(4097,b"\0"),
    }
    for label,raw in bad.items():
        need(run([asm],raw,2)==b"","invalid plan "+label)
    return sorted(bad)


def controls(checker,sysv,obj,ops,image,functions):
    name="weighted_fold"
    code=functions[name][0]
    base=(144+len(code)+3)&~3
    def flip(data,pos):
        return data[:pos]+bytes([data[pos]^1])+data[pos+1:]
    rejected=[]
    def reject(label,fn,*args):
        try:
            fn(*args)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("accepted mutation "+label)
    for label,off in {"timestamp":4,"text_permissions":59,"unwind":base+5,
                      "function_end":base+16,"relocation_type":base+32,
                      "symbol_binding":base+54+16}.items():
        reject(label,inspect,flip(obj,off),name,True)
    for label,off in {"fifth_offset":10,"sixth_offset":15,"missing_restore":-2}.items():
        reject(label,prove,checker,sysv,flip(code,off%len(code)),name,6,True,ops)
    # Well-formed ADD -> SUB in the final operation. This must fail arithmetic
    # equivalence, not just the shape check.
    need(code[-9:-7]==b"\x01\xf0","fixed ADD")
    try:
        prove(checker,sysv,code[:-9]+b"\x29"+code[-8:],name,6,True,ops)
    except ValueError as exc:
        need("unproved return equivalence" in str(exc),"unexpected decoding failure")
        rejected.append("return_value")
    else:
        raise ValueError("arithmetic mutation")
    try:
        frame_model.prove(code,6,True,flip(UNWIND,4))
    except ValueError as exc:
        need(str(exc)=="stack model mismatch","unexpected unwind failure")
        rejected.append("unwind_pc")
    else:
        raise ValueError("incorrect unwind PC accepted")
    reject("linked_text",pe,flip(image,image.index(code)+18),functions)
    return sorted(rejected)
