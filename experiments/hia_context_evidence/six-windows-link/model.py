"""Bit-vector semantics of one fixed PE client, its named import and provider."""
import struct
import z3 as z
from hepta.hia_safe_core import _Theory
from hepta.hia_safe_core_x64 import decode
from image import need


def effects(t, dll, client, leaf, caller, ref, *, bad_slot=False):
    bv = t.bv
    def var(name):
        return z.BitVec(name, 64, ctx=t.ctx)

    # Decode the actual PE text. The caller contains one additional exact
    # indirect CALL form outside Hepta's direct-transfer decoder.
    head, tail = decode(caller[:4]), decode(caller[10:])
    need(len(caller) == 16 and len(head) == 1 and head[0].op == "immediate_alu"
         and head[0].args[:2] == ("sub",4) and caller[4:6] == b"\xff\x15", "client prologue")
    need(list(tail) == [0,1,5] and tail[0].op == "nop" and tail[5].op == "ret"
         and tail[1].op == "immediate_alu" and tail[1].args[:2] == ("add",4), "client epilogue")
    reserve, release = head[0].args[2], tail[1].args[2]
    rel, = struct.unpack_from("<i", caller, 6)
    local = client["base"] + client["export_rva"]
    symbol = dll["base"] + dll["export_rva"]
    need(client["imports"] == [dll["dll"] + "!" + dll["export"]], "IAT/export names")
    iat = client["base"] + client["iat_rva"]
    need(dll["base"] + dll["image_bytes"] <= client["base"], "overlapping images")
    slot = bv(symbol + int(bad_slot))  # Normal premise: correct named import binding.
    s, external = var("entry_rsp"), var("outer_return")
    domain = z.And((s & 15) == 8, z.UGE(s,48), z.UGE(s+40,s),
                   z.Or(z.ULE(s+40,dll["base"]), z.UGE(s-48,client["base"]+client["image_bytes"])))
    regs = [var("reg_" + str(i)) for i in range(16)]
    regs[4] = s
    for i, word in zip((1,2,8,9), t.words):
        regs[i] = word
    initial = list(regs)
    regs[4] -= reserve
    before_call = regs[4]
    continuation = bv(local + 10)
    call_operand = continuation + rel
    selected = z.If(call_operand == iat, slot, var("other_import"))
    regs[4] -= 8
    pushed_at = regs[4]

    def stack_read(address, fresh):
        # One stack write. The IAT and stack are disjoint. Proof obligations
        # below require every read to be an exact, aligned return word.
        return z.If(address == pushed_at, continuation,
                    z.If(address == s, external, var(fresh)))

    code = decode(leaf)
    need(len(code) == 8 and [(p,i.size) for p,i in code.items() if i.op == "ret"] == [(22,1)],
         "provider RET")
    written = set()
    for at, ins in code.items():
        if ins.op == "ret":
            break
        need(ins.op in ("mov","imul","add","sub"), "provider operand")
        dst, src = ins.args
        need(4 not in (dst,src), "stack operand outside profile")
        written.add(dst)
        a, b = regs[dst], regs[src]
        if ins.op == "mov":
            regs[dst] = b
        elif ins.op == "imul":
            # IMUL r64,r64 discards the high half. Both signed
            # representations differ from unsigned by multiples of 2^64.
            # No consumer reads the multiply flags.
            full = z.SignExt(64,a) * z.SignExt(64,b)
            need(z.eq(z.simplify(z.Extract(63,0,full)),z.simplify(a*b)), "low IMUL")
            regs[dst] = a * b
        else:
            regs[dst] = a + b if ins.op == "add" else a - b

    nested_at = regs[4]
    nested = stack_read(nested_at,"unknown_nested_word")
    regs[4] += 8
    after_call = regs[4]
    regs[4] += release
    outer_at = regs[4]
    outer = stack_read(outer_at,"unknown_outer_word")
    regs[4] += 8

    ok = {
        "result": regs[0] == ref,
        "import": z.And(call_operand == iat, selected == symbol),
        "alignment": z.And(before_call & 15 == 0, pushed_at & 15 == 8),
        "home_space": z.And(z.ULE(before_call + 32,s), z.UGE(before_call + 32,before_call)),
        "frame": z.And(z.UGE(pushed_at,s-48), z.ULT(pushed_at,before_call),
                       z.ULE(pushed_at+8,s), z.UGE(pushed_at+8,pushed_at),
                       nested_at == pushed_at, after_call == before_call, outer_at == s),
        "returns": z.And(nested == continuation, outer == external, regs[4] == s+8),
        "nonvolatile": z.And(*(regs[i] == initial[i] for i in (3,5,6,7,12,13,14,15))),
    }
    return domain, ok, sorted(written)


def prove(fn, dll, client, leaf, caller, query, directory):
    t = _Theory(z,60000)
    t.arguments(fn)
    outcome, = t.reference(fn, {"entry":fn["blocks"][0]}, None)
    need(outcome["kind"] == "return" and z.is_true(outcome["path"]), "Core outcome")
    ref = outcome["value"]
    domain, ok, written = effects(t, dll, client, leaf, caller, ref)
    need(written == [0,10,11], "provider destinations")
    x,gain,bias,charge = t.words
    results = {"caller_exists": query(domain,"sat","caller_exists",directory),
               "formula":query(ref != x*gain+bias-charge,"unsat","formula",directory)}
    for key, term in ok.items():
        results[key] = query(z.And(domain,z.Not(term)), "unsat", key, directory)

    # In-memory proof controls, never linked, mapped or run. The nominal
    # IAT slot is held fixed except for the specifically named slot control.
    def edit(data, index, old, new):
        need(data[index] == old, "mutation site")
        return data[:index] + bytes([new]) + data[index+1:]

    wrong = edit(edit(leaf,12,0xc2,0xca),18,0xcb,0xc3)
    changes = {
        "charge_and_bias_swapped": ("result", wrong, caller),
        "sub_to_add": ("result", edit(leaf,17,0x29,0x01), caller),
        "clobbered_rbx": ("nonvolatile", edit(leaf,2,0xc8,0xcb),caller),
        "unaligned_call": ("alignment", leaf,edit(caller,3,40,32)),
        "missing_home_space": ("home_space",leaf,edit(caller,3,40,24)),
        "imbalanced_epilogue": ("returns",leaf,edit(caller,14,40,32)),
        "mismatched_slot": ("import",leaf,caller),
    }
    controls = {}
    sample = (7,6,9,2)
    witness = z.And(*(word == value for word,value in zip(t.words,sample)))
    values = [z.substitute(ref,*[(word,t.bv(value)) for word,value in zip(t.words,inputs)])
              for inputs in (sample,(sample[0],sample[1],sample[3],sample[2]))]
    baseline, swapped_result = (z.simplify(expr).as_long() for expr in values)
    need((baseline,swapped_result) == (49,35), "reference controls")
    for name, (key, changed_leaf, changed_client) in changes.items():
        guard, checks, _ = effects(t,dll,client,changed_leaf,changed_client,ref,
                                   bad_slot=name=="mismatched_slot")
        need(z.eq(domain,guard), "modified caller assumptions")
        controls[name] = query(z.And(domain,witness,z.Not(checks[key])), "sat", name, directory)
    return dict(obligations=results,controls=controls,
                args=["RCX","RDX","R8","R9"],provider_destinations=["RAX","R10","R11"],
                private_stack_bytes=48,home_bytes=32,sp_after_return_delta=8,
                witness=sample,expected=baseline,swapped=swapped_result)
