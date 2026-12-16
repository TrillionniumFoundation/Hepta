"""Standard-library reader of private-function boundaries in retained objects.

No project imports, HIA execution, native loading, or target execution occur.
The result is relative to the pinned producer's metadata contract, not a
compiler-correctness proof or a new native qualification.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import time
import traceback

MAX_BYTES = 1 << 20
MASK64 = (1 << 64) - 1
NAMESPACE = b".hia_budget_core_slots_v1."
TYPE = {"u64": 1, "usize": 2, "u32": 3, "u8": 4, "bool": 5, "readbuf": 6, "mutbuf": 7}
PROOF_BYTES = {"bytes": 227, "git_blob": "a1c23c521c0db4dfc2c2275d04a728d528c7c845",
               "sha256": "02bf0e8cd03618649a9a68678ba67c6da769401fd48cc54e563b098c732f93ab"}
PRODUCER_REPORT = {"bytes": 27459, "git_blob": "a2005789107fe005b77a0bc8a99aeb37a93a5c4e",
                   "sha256": "2b7dc5238d26e6e7dd225a142d42c4a48a48a58cd29f6f68000a32a66aab69a3"}
FUNCTION_HEADER = re.compile(r"fn ([A-Za-z_][A-Za-z_0-9]*)\(([^()]*)\) -> \((\w+)\) effects\(([^()]*)\) entry\((\w+)\)")
PARAM = re.compile(r"([A-Za-z_][A-Za-z_0-9]*):(\w+)")
NAME = re.compile(rb"[A-Za-z_][A-Za-z_0-9]{0,127}")

class Invalid(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise Invalid(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def matches(raw, expected):
    actual = pin(raw)
    return all(actual[k] == expected[k] for k in ("bytes", "sha256", "git_blob"))

def stamp(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns]

def capture(path):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "ordinary single-link input: " + str(path))
    raw = path.read_bytes()
    require(stamp(before) == stamp(path.lstat()), "input changed while reading: " + str(path))
    return raw, {**pin(raw), "mode": stat.S_IMODE(before.st_mode), "physical": stamp(before)}

def parameters(raw):
    rows = []
    for text in raw.split(",") if raw else []:
        match = PARAM.fullmatch(text)
        require(match is not None and match[2] in TYPE, "invalid typed parameter")
        rows.append((match[1], match[2]))
    require(len(rows) <= 16 and len({n for n, _ in rows}) == len(rows), "duplicate/too many parameters")
    return rows

def functions(raw, *, module=None):
    """Parse complete definition extents while preserving all body bytes."""
    require(type(raw) is bytes and raw.endswith(b"\n"), "assembly must end with LF")
    lines = raw.decode("ascii", "strict").splitlines(keepends=True)
    header = lines.pop(0).rstrip("\n")
    prefix = "hia-asm.v1 hepta.hia.program."
    require(header.startswith(prefix), "unexpected assembly header")
    version, actual_module = header[len(prefix):].split(" ", 1)
    require(version in ("v8", "v9") and NAME.fullmatch(actual_module.encode()), "header profile")
    if module is not None:
        require(actual_module == module, "packet/assembly module differs")
    result, current = [], None
    for line in lines:
        if current is None:
            if line == "\n":
                continue
            m = FUNCTION_HEADER.fullmatch(line.rstrip("\n"))
            require(m is not None, "unframed text/public wrapper directive")
            require(m[3] in TYPE and m[4] == "read,write,trap", "signature/effect domain")
            current = {"name": m[1], "params": parameters(m[2]), "return": m[3],
                       "effects": 14, "entry": m[5], "lines": [line]}
        else:
            require(not line.startswith("fn "), "nested function")
            current["lines"].append(line)
            if line == "end\n":
                current["raw"] = "".join(current.pop("lines")).encode()
                result.append(current)
                current = None
    require(current is None and 0 < len(result) <= 128, "unterminated/empty/oversized definitions")
    require(len({r["name"] for r in result}) == len(result), "duplicate function name")
    return actual_module, result

def packet(raw):
    require(64 <= len(raw) <= MAX_BYTES, "packet extent")
    magic, version, nm, ni, ne, ns, z1, z2 = struct.unpack_from("<8Q", raw)
    require(magic == int.from_bytes(b"HIACPC01", "little") and version == 1, "packet magic/version")
    # Only the actual no-import/no-public-wrapper helper case is supported.
    require(1 <= nm <= 128 and ni == 0 and 1 <= ne <= 128 and ns > 0 and z1 == z2 == 0,
            "helper packet requires zero imports/reserved words")
    pos = 64
    module_raw = raw[pos:pos + nm]
    require(len(module_raw) == nm and NAME.fullmatch(module_raw), "module name")
    pos += nm
    exports = []
    for _ in range(ne):
        require(pos + 16 <= len(raw), "truncated export frame")
        nl, na = struct.unpack_from("<2Q", raw, pos)
        pos += 16
        require(1 <= nl <= 128 and 1 <= na <= 128 and pos + nl + na <= len(raw), "export extents")
        local, alias = raw[pos:pos + nl], raw[pos + nl:pos + nl + na]
        require(NAME.fullmatch(local) and NAME.fullmatch(alias), "export name")
        exports.append((local.decode(), alias.decode()))
        pos += nl + na
    require(ns == len(raw) - pos, "packet body size/trailing bytes")
    module, defined = functions(raw[pos:], module=module_raw.decode())
    names = {r["name"] for r in defined}
    require(len({a for a, _ in exports}) == ne and len({b for _, b in exports}) == ne, "duplicate export")
    require(all(local in names for local, _ in exports), "export does not name a definition")
    return {"module": module, "exports": exports, "functions": defined,
            "assembly": raw[pos:], "assembly_offset": pos, "public_wrappers": 0}

def symbol_name(module, alias, fn):
    m, f = module.encode(), alias.encode()
    return (NAMESPACE + b"m" + f"{len(m):04x}".encode() + m + b"f" + f"{len(f):04x}".encode() + f
            + b"p" + f"{len(fn['params']):02x}".encode()
            + b"".join(f"{TYPE[t]:02x}".encode() for _, t in fn["params"])
            + b"r" + f"{TYPE[fn['return']]:02x}".encode() + b"e" + f"{fn['effects']:02x}".encode())

def cstring(raw, offset):
    require(0 <= offset < len(raw), "string index outside table")
    end = raw.find(b"\0", offset)
    require(end >= 0, "unterminated ELF string")
    return raw[offset:end]

def object_metadata(raw):
    require(64 <= len(raw) <= MAX_BYTES, "object extent")
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", raw)
    require(h[0] == b"\x7fELF\x02\x01\x01" + b"\0" * 9 and h[1:4] == (1, 62, 1),
            "ELF64 LE x86-64 relocatable header")
    require(h[4] == h[5] == 0 and h[7] == 827343688 and h[8:11] == (64, 0, 0)
            and h[11:] == (64, 7, 4), "fixed object section/header contract")
    shoff = h[6]
    require(shoff % 8 == 0 and shoff + 7 * 64 == len(raw), "section table extent")
    sh = [struct.unpack_from("<IIQQQQIIQQ", raw, shoff + i * 64) for i in range(7)]
    require(sh[0] == (0,) * 10, "null section")
    for row in sh[1:]:
        require(row[3] == 0 and row[4] + row[5] <= shoff, "section data extent/address")
    names = raw[sh[4][4]:sh[4][4] + sh[4][5]]
    require(names == b"\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0.rela.text\0",
            "fixed section names")
    require([cstring(names, r[0]) for r in sh] ==
            [b"", b".text", b".symtab", b".strtab", b".shstrtab", b".note.GNU-stack", b".rela.text"],
            "section ordering")
    text, syms, strings, rela = sh[1], sh[2], sh[3], sh[6]
    require(text[1:4] == (1, 6, 0) and text[4] == 64 and text[8:] == (16, 0), "text contract")
    require(syms[1:4] == (2, 0, 0) and syms[6:] == (3, 2, 8, 24) and syms[5] % 24 == 0,
            "symbol table contract")
    require(strings[1:4] == (3, 0, 0) and strings[6:] == (0, 0, 1, 0), "string table contract")
    require(rela[1:4] == (4, 0, 0) and rela[6:] == (2, 1, 8, 24) and rela[5] == 0,
            "helper must have no external text relocations")
    require(syms[4] == (64 + text[5] + 7) // 8 * 8
            and strings[4] == syms[4] + syms[5] and sh[4][4] == strings[4] + strings[5]
            and sh[5][4] == sh[4][4] + sh[4][5] and sh[5][5] == 0
            and rela[4] == shoff, "complete section packing")
    strraw = raw[strings[4]:strings[4] + strings[5]]
    table = []
    for i in range(syms[5] // 24):
        off = syms[4] + 24 * i
        name, info, other, section, value, size = struct.unpack_from("<IBBHQQ", raw, off)
        table.append({"index": i, "record_offset": off, "name_offset": name,
                      "name": cstring(strraw, name).decode("ascii"), "info": info,
                      "other": other, "section": section, "value": value, "size": size})
    require(raw[syms[4]:syms[4] + 24] == bytes(24), "null symbol")
    require(raw[syms[4] + 24:syms[4] + 48] == struct.pack("<QQQ", 281487861612544, 0, 0),
            "local section symbol")
    require(strraw[:1] == b"\0" and len({r['name'] for r in table[2:]}) == len(table) - 2,
            "duplicate/global string names")
    return {"text": raw[64:64 + text[5]], "text_offset": 64, "text_size": text[5],
            "symbols": table, "sections": [list(r) for r in sh], "rela_count": 0}

def derive_boundaries(pkt, obj, target="f127"):
    """Apply the pinned emitter's successor rule to named metadata.

    No instruction search or numeric function-name sorting establishes a start.
    Each public symbol supplies its start AND its immediate source successor's
    start. Consecutive private definitions may remain unresolved.
    """
    defs = pkt["functions"]
    names = [r["name"] for r in defs]
    by_name = {r["name"]: r for r in defs}
    require(target in by_name and target not in {a for a, _ in pkt["exports"]}, "target is not private")
    require(len(obj["symbols"]) == len(pkt["exports"]) + 2 and pkt["public_wrappers"] == 0,
            "unexpected import/private/public-wrapper symbol")
    starts, anchors = {}, []
    def assign(name, value, reason):
        require(0 <= value < obj["text_size"], "start outside text")
        if name in starts:
            require(starts[name] == value, "inconsistent adjacent public boundary")
        starts[name] = value
        anchors.append({"definition": name, "start": value, "reason": reason})
    for (local, alias), sym in zip(pkt["exports"], obj["symbols"][2:]):
        expected = symbol_name(pkt["module"], alias, by_name[local]).decode()
        require(sym["name"] == expected and (sym["info"], sym["other"], sym["section"]) == (18, 2, 1),
                "typed symbol/export relation")
        require(sym["size"] > 0 and sym["value"] + sym["size"] <= obj["text_size"], "symbol extent")
        i = names.index(local)
        assign(local, sym["value"], {"kind": "named_symbol", "symbol_index": sym["index"]})
        end = sym["value"] + sym["size"]
        if i + 1 < len(names):
            assign(names[i + 1], end, {"kind": "immediate_definition_successor", "of": local,
                                      "symbol_index": sym["index"], "value": sym["value"], "size": sym["size"]})
        else:
            require(end == obj["text_size"], "last definition end differs from body end")
    known = [(i, starts[n]) for i, n in enumerate(names) if n in starts]
    require(known and known[0] == (0, 0), "first definition must start at text origin")
    require(all(a[1] < b[1] for a, b in zip(known, known[1:])), "source-order boundary inversion")
    i = names.index(target)
    require(target in starts, "no metadata anchor for private start")
    require(i + 1 == len(names) or names[i + 1] in starts, "private end is not established")
    end = obj["text_size"] if i + 1 == len(names) else starts[names[i + 1]]
    require(end > starts[target], "empty private function")
    return {"target": target, "ordinal": i, "definition_count": len(names), "source_order": names,
            "start": starts[target], "end": end, "size": end - starts[target], "anchors": anchors,
            "known_starts": starts, "unresolved_starts": [n for n in names if n not in starts],
            "target_body_pin": pin(by_name[target]["raw"])}

def linked_span(image, text, start, end):
    require(64 <= len(image) <= 8 << 20, "linked image extent")
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", image)
    require(h[0][:7] == b"\x7fELF\x02\x01\x01" and h[1:4] == (2, 62, 1), "linked ELF header")
    require(h[5] == 64 and h[6] == 0 and h[8:14] == (64, 56, 3, 0, 0, 0), "linked ELF table shape")
    require(64 + h[10] * 56 <= len(image), "program header extent")
    positions = []
    for i in range(h[10]):
        typ, flags, off, va, pa, filesz, memsz, align = struct.unpack_from("<II6Q", image, 64 + i * 56)
        require(off + filesz <= len(image), "load segment extent")
        if typ != 1 or flags != 5:
            continue
        require(memsz >= filesz and align != 0 and off % align == va % align, "RX segment layout")
        at = image.find(text, off, off + filesz)
        while at >= 0:
            positions.append((at, va + at - off, i))
            at = image.find(text, at + 1, off + filesz)
    require(len(positions) == 1, "complete helper text is not uniquely preserved in RX load bytes")
    off, va, segment = positions[0]
    require(0 <= start < end <= len(text), "private text range")
    require(image[off + start:off + end] == text[start:end], "linked target bytes")
    return {"helper_text_file_offset": off, "helper_text_virtual_address": va, "segment_index": segment,
            "target_file_offset": off + start, "target_file_end": off + end,
            "target_virtual_address": va + start, "whole_helper_text_equal": True,
            "target_bytes": pin(text[start:end])}

# Closed symbolic expression substitution on selected, explicit HIA block
# paths. These operations build syntax trees. They cannot access HIA buffers,
# follow arbitrary branches/loops, invoke a call, or execute a native image.
def E(op, *args):
    if all(type(a) is int for a in args):
        if op == "int.add.wrap": return (args[0] + args[1]) & MASK64
        if op == "int.sub.wrap": return (args[0] - args[1]) & MASK64
        if op == "int.mul.wrap": return (args[0] * args[1]) & MASK64
        if op == "bit.or": return args[0] | args[1]
        if op == "int.shl.checked":
            require(0 <= args[1] < 64, "constant shift is not defined")
            return (args[0] << args[1]) & MASK64
    return (op, *args)

def A(a, b): return E("int.add.wrap", a, b)
def S(a, b): return E("int.sub.wrap", a, b)
def M(a, b): return E("int.mul.wrap", a, b)
def G(w, a): return ("get", w, a)
def V(name): return ("parameter", name)

def block_table(fn):
    result, current = {}, None
    for line in fn["raw"].decode().splitlines()[1:]:
        if line == "end":
            break
        m = re.fullmatch(r"block (b\d+)\(([^()]*)\)", line)
        if m:
            require(m[1] not in result, "duplicate HIA block")
            current = {"params": parameters(m[2]), "lines": []}
            result[m[1]] = current
        else:
            require(current is not None and line.startswith("  "), "HIA block framing")
            current["lines"].append(line.strip())
    require(fn["entry"] in result, "missing HIA entry")
    return result

def symbolic_path(fn, path):
    blocks = block_table(fn)
    require(path and len(path) <= 8 and len(set(path)) == len(path), "finite acyclic slice only")
    env = {n: V(n) for n, _ in blocks[path[0]]["params"]}
    calls, guards = [], []
    for number, name in enumerate(path):
        block = blocks[name]
        term = None
        for line in block["lines"]:
            op = re.fullmatch(r"(\w+):(\w+) = ([A-Za-z0-9_.]+)\(([^()]*)\)(?: (\{.*\}))?", line)
            if op:
                require(op[1] not in env, "duplicate SSA definition within slice")
                args = [env[n] for n in op[4].split(",") if n]
                attrs = json.loads(op[5]) if op[5] else {}
                if op[3] == "const":
                    require(not args and set(attrs) == {"value"} and type(attrs["value"]) is int,
                            "noninteger constant in symbolic slice")
                    value = attrs["value"]
                    require(0 <= value <= MASK64, "constant range")
                elif op[3] == "call":
                    require(set(attrs) == {"function"}, "call attributes")
                    target = attrs["function"]
                    calls.append((name, target, tuple(args)))
                    value = G(*args) if target == "f51" else ("call", target, *args)
                else:
                    require(not attrs and op[3] in {
                        "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "int.shl.checked",
                        "bit.or", "compare.lt", "compare.ge", "compare.ne", "compare.eq"},
                        "unsupported symbolic slice operation")
                    require(len(args) == 2, "binary expression arity")
                    value = E(op[3], *args)
                env[op[1]] = value
                continue
            require(term is None, "multiple slice terminators")
            term = line
        require(term is not None, "missing slice terminator")
        if number + 1 == len(path):
            break
        target = path[number + 1]
        jump = re.fullmatch(r"jump (b\d+)\(([^()]*)\)", term)
        branch = re.fullmatch(r"branch (\w+) (b\d+)\(([^()]*)\) (b\d+)\(([^()]*)\)", term)
        if jump:
            require(jump[1] == target, "wrong symbolic jump edge")
            actual = jump[2]
        else:
            require(branch is not None and target in (branch[2], branch[4])
                    and branch[2] != branch[4], "wrong/ambiguous symbolic branch edge")
            take_true = target == branch[2]
            guards.append({"block": name, "condition": env[branch[1]], "taken": take_true})
            actual = branch[3] if take_true else branch[5]
        values = [env[n] for n in actual.split(",") if n]
        formals = blocks[target]["params"]
        require(len(values) == len(formals), "parallel edge argument arity")
        # Simultaneous immutable substitution; no sequential phi overwrite.
        env = {n: value for (n, _), value in zip(formals, values)}
    return {"calls": calls, "guards": guards, "environment": env}

def verify_emitter_expressions(hia):
    _, rows = functions(hia, module="current_budgeted_core_object")
    by_name = {r["name"]: r for r in rows}
    # Both branches of the actual f21 export loop are checked, including its
    # last-definition fallback. The actual body is pinned independently.
    regular = symbolic_path(by_name["f21"], ["b5", "b7", "b9"])
    last = symbolic_path(by_name["f21"], ["b5", "b9"])
    w, out, index = V("v87"), V("v86"), V("v91")
    f = G(w, A(A(1023168, M(index, 32)), 8))
    fb = A(4096, M(f, 320))
    start = G(w, fb)
    next_start = G(w, A(4096, M(A(f, 1), 320)))
    guard = E("compare.lt", A(f, 1), G(w, 64))
    expected = (out, w, V("v95"), 1, S(start, 64), S(next_start, start), 2)
    got = [args for _, name, args in regular["calls"] if name == "f20"]
    require(got == [expected] and regular["guards"] == [{"block": "b5", "condition": guard, "taken": True}],
            "actual HIA export does not use immediate definition successor")
    expected_last = (out, w, V("v95"), 1, S(start, 64), S(G(w, 1021952), start), 2)
    require([args for _, name, args in last["calls"] if name == "f20"] == [expected_last]
            and last["guards"] == [{"block": "b5", "condition": guard, "taken": False}],
            "actual HIA last-definition fallback")
    packed = symbolic_path(by_name["f20"], ["b0"])
    first = E("bit.or", E("bit.or", E("bit.or", V("v2"), 18 << 32),
                          E("int.shl.checked", V("v6"), 40)),
              E("int.shl.checked", V("v3"), 48))
    require([(name, args) for _, name, args in packed["calls"]] == [
        ("f70", (V("v0"), V("v1"), first)),
        ("f70", (V("v0"), V("v1"), V("v4"))),
        ("f70", (V("v0"), V("v1"), V("v5")))], "actual symbol value/size serialization")
    beginning = symbolic_path(by_name["f65"], ["b2"])
    wb = V("v9")
    stores = [(i, args) for i, (_, name, args) in enumerate(beginning["calls"]) if name == "f50"]
    require(stores and stores[0][1] == (wb, A(4096, M(G(wb, 72), 320)), G(wb, 56)),
            "function start table write")
    first_emit = next(i for i, (_, n, _) in enumerate(beginning["calls"]) if n in ("f68", "f69", "f70", "f71"))
    require(stores[0][0] < first_emit, "start must precede prologue emission")
    order = symbolic_path(by_name["f8"], ["b0", "b1", "b2", "b4"])
    wo, so = V("v2"), V("v0")
    discovered = ("call", "f43", so, wo, 1)
    require(order["guards"][:2] == [
        {"block": "b0", "condition": E("compare.ne", discovered, G(wo, 64)), "taken": False},
        {"block": "b2", "condition": E("compare.ge", discovered, 128), "taken": False}],
        "definition ordinal/capacity guard")
    writes = [args for _, name, args in order["calls"] if name == "f50"]
    require(writes[:2] == [(wo, 72, discovered), (wo, 64, A(discovered, 1))],
            "definition table counter is not incremented once")
    return {"schema": "private-successor-symbolic-expressions-v1",
            "method": "finite SSA expression substitution, not HIA execution",
            "actual_hia_function_pins": {n: pin(by_name[n]["raw"]) for n in ("f8", "f20", "f21", "f43", "f65")},
            "successor_symbol_arguments": expected, "last_symbol_arguments": expected_last,
            "successor_guard": guard, "start_record_arguments": stores[0][1],
            "definition_ordinal_writes": writes[:2],
            "rule": "value=start[f]-64; size=(start[f+1] if f+1<count else body_end)-start[f]",
            "primitive_call_semantics_assumed": ["f43 exact name table", "f50 put64", "f51 get64", "f70 emit64"]}

def definition(text, name):
    matches_ = list(re.finditer(r"^def " + re.escape(name) + r"\(", text, re.M))
    require(len(matches_) == 1, "source definition not unique: " + name)
    start = matches_[0].start()
    end = text.find("\ndef ", start)
    return text[start:end if end >= 0 else len(text)].strip() + "\n"

def literal(text, name):
    values = [n.value for n in ast.parse(text).body if isinstance(n, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    require(len(values) == 1, "literal not unique: " + name)
    return ast.literal_eval(values[0])

def source_rule_excerpts(sources):
    scalar = literal(sources["tools/generate_hia_scalar_module_object.py"].decode(), "SOURCE")
    finish = definition(scalar, "module_finish")
    exact = """        end = get(w, MBASE + 64)
        if f + 1 < get(w, 64):
            end = get(w, FBASE + (f + 1) * FSTRIDE)
        module_symbol(o, w, string_size, 1, get(w, fb) - 64, end - get(w, fb), 2)
"""
    require(finish.count(exact) == 1, "original emitter successor expression changed")
    require(finish.index("put(w, MBASE + 64, get(w, 56))") < finish.index("export_wrapper(o, w,")
            < finish.index("text = get(w, 56) - 64") < finish.index("align8(o, w)"),
            "body end, wrapper, text extent and alignment ordering")
    support = literal(sources["tools/hia_scalar_module_support.py"].decode(), "SUPPORT")
    name_reader = definition(support, "read_function_name")
    require("f = byte(w, 64)" in name_reader and "same_identifier(s, w, base + 240) != 1" in name_reader,
            "exact definition discovery/replay")
    current = literal(sources["tools/generate_hia_selfhost.py"].decode(), "SOURCE")
    begin = definition(current, "function_start")
    require(begin.index("put(w, fb, get(w, 56))") < begin.index("emit8(o, w,"),
            "record function start before first instruction")
    loop = literal(sources["tools/generate_hia_current_budgeted_loop_object.py"].decode(), "FUNCTION")
    require("if f != get(w, 64) or f >= 128:" in loop and "put(w, 64, f + 1)" in loop,
            "ordered bounded source definition table")
    return {"original_module_finish": finish, "original_module_symbol": definition(scalar, "module_symbol"),
            "original_module_exports": definition(scalar, "module_exports"),
            "exact_name_reader": name_reader, "current_function_start": begin,
            "current_module_function": definition(loop, "module_function"),
            "semantics_not_claimed": "These are source/data correspondences, not a proof of the producer compiler."}

def inspect_actual(root, read):
    """All archive/source identities are checked before interpreting metadata."""
    manifest_raw = read("transport/MANIFEST.json")
    require(pin(manifest_raw)["git_blob"] == "eab219a83317b3aee6d9ca571bd808717c0c69ef", "custody manifest pin")
    manifest = json.loads(manifest_raw)
    listed = {r["path"]: r for r in manifest["files"]}
    require(len(listed) == len(manifest["files"]) == 491, "complete custody member inventory")
    require(manifest["source_commit"] == "00497314c77a1858587cfc55431694d509295824", "actual source identity")
    def member(name):
        require(name in listed, "unlisted original member")
        raw = read("recovered/" + name)
        require(matches(raw, listed[name]), "original member pin: " + name)
        return raw
    cfg = json.loads(member("observer/inline8724/INPUTS.json"))
    require(cfg["component_producer_source_candidate"] == "e3b71fa442da4b67fffe3ef33875f86c86098b13"
            and cfg["component_producer_source_tree"] == "93e15105ca96e5981b6f1c7407b4e63082ab0578",
            "historical producer source must be distinct from current candidate")
    source_rows = json.loads(read("PRODUCER_SOURCE.json"))
    require(source_rows["source_commit"] == cfg["component_producer_source_candidate"]
            and source_rows["source_tree"] == cfg["component_producer_source_tree"], "producer source table identity")
    sources = {}
    for row in source_rows["selected"]:
        path = row["path"]
        require(path.startswith(("tools/", "examples/hia_bootstrap/")) and ".." not in Path(path).parts,
                "invalid source path")
        raw = member("inputs/source/" + path)
        require(row["type"] == "blob" and row["mode"] == "100644"
                and row["size"] == len(raw) and row["sha"] == pin(raw)["git_blob"], "historical source blob mismatch")
        require(path not in sources, "duplicate producer source")
        sources[path] = raw
    require(len(sources) == 11, "producer-source closure subset")
    role = cfg["roles"]["object"]
    require(role["role"] == "current-budgeted-core-object" and role["producer_label"] == "object-flat", "actual object role")
    require(role["source_path"] == "examples/hia_bootstrap/current_budgeted_core_object.hepta", "actual HIA author path")
    hia = sources[role["source_path"]]
    require(matches(hia, role["source_pin"]), "producer HIA/source input")
    report_raw = read("PRODUCER_RESULT.json")
    require(matches(report_raw, PRODUCER_REPORT) and role["producer_report_pin"] == PRODUCER_REPORT, "original producer report")
    report = json.loads(report_raw)
    require(report["status"] == "NATIVE_CORE_OWNER_EMISSION_PASS"
            and report["source_candidate"] == cfg["component_producer_source_candidate"]
            and report["source_tree"] == cfg["component_producer_source_tree"], "actual producer outcome/source")
    calls = {r["label"]: r for r in report["calls"]}
    require(len(calls) == len(report["calls"]), "duplicate producer call label")
    selected_call = calls[role["producer_label"]]
    require(selected_call["returncode"] == 0 and not selected_call["timed_out"]
            and selected_call["root_reaped"] and not selected_call["group_present_after_cleanup"], "original object-flat call failed")
    require(selected_call["stdout"] == role["image_pin"] and selected_call["image"] == "v1", "actual output image/selected compiler")
    program = report["programs"]["object"]
    require(program["hia"] == role["source_pin"] and program["flat_machine_code"] == role["image_pin"]
            and program["actual_compiler_image"] == role["compiler_pin"], "normal producer program relationship")
    selected_image = member("actual/inline8724/selected-components/object.flat")
    selected_manifest = member("actual/inline8724/selected-components/object.manifest.json")
    require(matches(selected_image, role["image_pin"]) and matches(selected_manifest, role["manifest_pin"])
            and json.loads(selected_manifest) == role["manifest"], "actual selected role image/manifest")
    raw_packet = member("actual/inline8724/02-frontend1/output.bin")
    assembly = member("actual/inline8724/02-frontend1/packet-assembly.hepta")
    obj_raw = member("actual/inline8724/04-object1/output.bin")
    elf = member("actual/inline8724/06-inspect/linked-image.elf")
    actual_call = json.loads(member("actual/inline8724/04-object1/CHILD_RESULT.json"))
    frontend_call = json.loads(member("actual/inline8724/02-frontend1/CHILD_RESULT.json"))
    require(actual_call["success"] and actual_call["native_component_calls"] == 1
            and actual_call["native_call_returned"] and not actual_call["target_executed"], "actual object call outcome")
    require(actual_call["input_pin"] == pin(raw_packet) == frontend_call["output_pin"]
            and actual_call["output_pin"] == pin(obj_raw) and actual_call["whole_packet_passed_without_repacking"],
            "actual packet to object input/output relationship")
    actual_producer = actual_call["actual_component_producer"]
    require(all(actual_producer[k] == role[k] for k in ("compiler_pin", "image_pin", "producer_label",
                "producer_report_pin", "source_path", "source_pin")), "actual call producer identity")
    require(actual_call["selected_identity"]["image_sha256"] == pin(selected_image)["sha256"]
            and actual_call["selected_identity"]["source_sha256"] == pin(hia)["sha256"], "loaded identity record")
    expressions = verify_emitter_expressions(hia)
    excerpts = source_rule_excerpts(sources)
    pkt, obj = packet(raw_packet), object_metadata(obj_raw)
    require(pkt["assembly"] == assembly, "complete actual frontend body")
    relation = derive_boundaries(pkt, obj)
    span = linked_span(elf, obj["text"], relation["start"], relation["end"])
    require(span["target_bytes"] == PROOF_BYTES, "derived private range differs from proven 227-byte code")
    target_body = next(f["raw"] for f in pkt["functions"] if f["name"] == relation["target"])
    expected_body = b'''fn f127(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:usize = int.cast(v1) {"mode":"wrap"}
  v3:u64 = buffer.load.u64.le(v0,v2)
  v4:u64 = const() {"value":4294967295}
  v5:u64 = bit.and(v3,v4)
  ret(v5)
end
'''
    require(target_body == expected_body, "private source slice differs from modeled operation")
    return {"schema": "hia.private-function-location-certificate.v1",
            "status": "PASS", "actual_producer_source": cfg["component_producer_source_candidate"],
            "actual_packet_source": manifest["source_commit"], "actual_producer": role,
            "packet_pin": pin(raw_packet), "object_pin": pin(obj_raw), "linked_elf_pin": pin(elf),
            "source_relation": relation, "linked_relation": span, "emitter_expressions": expressions,
            "source_rule_excerpts": excerpts, "target_source": target_body.decode(),
            "all_object_text_relocations": obj["rela_count"],
            "source_function_to_private_offset_checked_under_emitter_contract": True,
            "source_function_to_private_offset_proved": False,
            "unconditional_compiler_refinement_proved": False,
            "remaining_trust": ["HIA parser and name-discovery semantics", "get64/put64/emit64 semantics",
                                "normal compiler preserves this producer HIA", "recorded native image executes its source"],
            "target_executed": False, "new_hia_calls": 0, "new_lean_calls": 0,
            "old_proofs_reexecuted": False, "normal_or_cold_qualification_granted": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic_ns()
    before, after, errors, cache = {}, {}, {}, {}
    result = {"status": "FAIL", "schema": "private-offset-data-observation.v1"}
    def read(relative):
        if relative not in cache:
            raw, record = capture(args.root / relative)
            before[relative] = record
            cache[relative] = raw
        return cache[relative]
    try:
        read("check_private_successor.py")
        result = inspect_actual(args.root, read)
    except BaseException:
        errors["analysis"] = traceback.format_exc()
    finally:
        for name in before:
            try:
                _, after[name] = capture(args.root / name)
            except BaseException:
                errors["after:" + name] = traceback.format_exc()
        if before != after:
            errors["immutability"] = "complete data/source pins or physical identity changed"
        result.update({"reader_mode": "pure standard-library data only", "new_physical_observation": True,
                       "historical_physical_identity_inherited": False, "before": before, "after": after,
                       "read_inputs": len(before), "errors": errors,
                       "elapsed_ns": time.monotonic_ns() - started})
        if errors:
            result["status"] = "FAIL"
        (args.output / "RESULT.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": result["status"], "inputs": len(before), "errors": list(errors),
                      "elapsed_ns": result["elapsed_ns"]}, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
