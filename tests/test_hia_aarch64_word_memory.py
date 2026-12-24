"""Independent supplied-ELF checks for explicit direct Linux A64 v9 words.

The decoder below is deliberately limited to the new guard and payload window;
it does not infer a whole-program ISA refinement from the hosted emitter.
"""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import struct
import unittest

from hepta.hia_program import verify_program, HIAProgramRejected
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_core_api import build_profiles
from tools.hia_word_memory_cases import (
    SCHEMA, ORDERS, WORD_OPS, block, param, ret, literal, instruction, owned_program,
    foreign_program)

ROOT = Path(__file__).resolve().parents[1]


def elf_rows(raw):
    """Decode actual ET_REL container, text, symbol extents and CALL26 targets."""
    if raw[:7] != b"\x7fELF\x02\x01\x01":
        raise ValueError("not little-endian ELF64")
    kind, machine = struct.unpack_from("<HH", raw, 16)
    if (kind, machine) != (1, 183):
        raise ValueError("not A64 ET_REL")
    shoff, entsize, count, names_i = (struct.unpack_from("<Q", raw, 40)[0],
                                    *struct.unpack_from("<HHH", raw, 58))
    assert entsize == 64 and shoff + count * 64 == len(raw)
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, shoff + i*64)
                for i in range(count)]
    def data(row):
        off, size = row[4:6]
        assert 0 <= off <= off+size <= shoff
        return raw[off:off+size]
    names = data(sections[names_i])
    def endstr(b, i):
        return b[i:b.index(0,i)].decode("ascii")
    by_name = {endstr(names, sh[0]): (i,sh) for i,sh in enumerate(sections)}
    text_i, text_sh = by_name[".text"]
    syms_i, sym_sh = by_name[".symtab"]
    rela_i, rela_sh = by_name[".rela.text"]
    assert text_sh[2]==6 and sym_sh[9]==24 and rela_sh[9]==24
    assert rela_sh[6:8]==(syms_i,text_i)
    text, names = data(text_sh),data(sections[sym_sh[6]])
    rows=[]
    for entry in struct.iter_unpack("<IBBHQQ",data(sym_sh)):
        name,info,vis,section,offset,size=entry
        rows.append((endstr(names,name),info,vis,section,offset,size))
    functions={r[0]:(r[4],r[5],r[1]>>4) for r in rows if r[3]==text_i and r[1]&15==2}
    assert all(n and off%4==size%4==0 and size>0 and off+size<=len(text)
               for n,(off,size,_) in functions.items())
    ranges=sorted((off,off+size) for off,size,_ in functions.values())
    assert all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:]))
    calls={}
    for off,info,addend in struct.iter_unpack("<QQq",data(rela_sh)):
        assert off%4==0 and off+4<=len(text) and (info&0xffffffff,addend)==(283,0)
        assert off not in calls and bytes(text[off:off+4])==b"\0\0\0\x94"
        calls[off]=rows[info>>32][0]
    return text,functions,calls


def b_target(word, pc):
    if word>>26 != 5:
        raise ValueError("not ordinary B26")
    imm=word&0x3ffffff
    return pc+4*(imm-(1<<26) if imm&(1<<25) else imm)


def slot_access(words,j,reg,*,store=False):
    """Decode both reviewed FP-negative slot-address encodings independently."""
    w=words[j]
    if w & 0xffc003ff == 0xd10003b0:
        displacement=(w>>10)&0xfff
        j+=1
    elif w&0xffe0001f==0xd2800010:
        displacement=(w>>5)&0xffff
        j+=1
        while words[j]&0xff80001f==0xf2800010:
            w=words[j];shift=((w>>21)&3)*16
            displacement=(displacement & ~(0xffff<<shift))|(((w>>5)&0xffff)<<shift)
            j+=1
        if words[j]!=0xcb3063b0 or not 4096<=displacement<65536:
            raise ValueError("wrong large frame slot address")
        j+=1
    else:
        raise ValueError("wrong frame slot address")
    if words[j] != (0xf9000200 if store else 0xf9400200)|reg:
        raise ValueError("wrong frame slot access")
    return j+1,-displacement


def window(words, i, begin, trap, ins, slots):
    """Decode actual conditions, failure destinations, operands and access.

    CMP X10,X2 compares the source offset/length slots. Both branches
    finish before loading the source pointer or forming its payload address.
    """
    if tuple(words[i:i+2]) != (0xeb02015f,0x54000049):
        raise ValueError("wrong offset compare/unsigned LS")
    args=ins["args"]
    matched=0
    for j in range(max(0,i-10),i-3):
        try:
            k,length=slot_access(words,j,2)
            k,offset=slot_access(words,k,10)
        except (ValueError,IndexError):
            continue
        if (k,length,offset)==(i,slots[args[0]]+8,slots[args[1]]):
            matched+=1
    if matched!=1:
        raise ValueError("wrong input length/offset slot binding")
    if b_target(words[i+2],begin+4*(i+2))!=trap:
        raise ValueError("wrong first fail target")
    if tuple(words[i+3:i+7])!=(0xeb0a0042,0xd280010c,0xeb0c005f,0x54000042):
        raise ValueError("wrong subtract/remaining-size/unsigned CS")
    if b_target(words[i+7],begin+4*(i+7))!=trap:
        raise ValueError("wrong second fail target")
    p,base=slot_access(words,i+8,9)
    if base!=slots[args[0]] or words[p]!=0xab0a0129:
        raise ValueError("wrong payload base slot+offset")
    p+=1
    if words[p]==0xf9400129:
        reverse=words[p+1]==0xdac00d29
        op="buffer.load.u64."+("be" if reverse else "le")
        if op!=ins["op"]:
            raise ValueError("wrong load endian")
        _,result=slot_access(words,p+1+int(reverse),9,store=True)
        if result!=slots[ins["out"][0]["name"]]:
            raise ValueError("wrong load result slot")
        return op
    p,value=slot_access(words,p,10)
    if len(args)!=3 or value!=slots[args[2]]:
        raise ValueError("wrong store value slot")
    reverse=words[p]==0xdac00d4a
    p+=int(reverse)
    if words[p]!=0xf900012a:
        raise ValueError("wrong payload store")
    return "buffer.store.u64."+("be" if reverse else "le")


def inspect_word_rows(text, funcs, calls, checked):
    """Check each original source word op in independently decoded actual rows."""
    originals=checked.as_dict()["functions"]
    observed=Counter()
    for num, fn in enumerate(originals):
        source_ops=[o for b in fn["blocks"] for o in b["ops"] if o["op"] in WORD_OPS]
        cursor=8;slots={}
        for b in fn["blocks"]:
            for v in b["params"]+[v for o in b["ops"] for v in o["out"]]:
                cursor+=16 if v["type"] in {"buffer","readbuf","mutbuf"} else 8
                slots[v["name"]]=-cursor
        begin,size,_ = funcs["__hia_aarch64_fn_"+str(num)]
        words=struct.unpack_from("<"+"I"*(size//4),text,begin)
        trap=begin+size-12
        assert calls[trap]=="abort" and words[-3:]==(0x94000000,0xaa0003e9,0xd4200000)
        candidates=[i for i in range(len(words)-7) if words[i]==0xeb02015f
                    and words[i+3:i+6]==(0xeb0a0042,0xd280010c,0xeb0c005f)]
        if len(candidates)!=len(source_ops):
            raise ValueError("word window count differs from original Core function: "+fn["name"])
        decoded=[window(words,i,begin,trap,ins,slots) for i,ins in zip(candidates,source_ops)]
        if decoded!=[o["op"] for o in source_ops]:
            raise ValueError("word windows differ from original Core function: "+fn["name"])
        observed.update(decoded)
    return observed


def inspect_word_windows(raw, checked):
    """Linux/Android ELF source gate. Mac supplies actual Mach-O rows separately."""
    return inspect_word_rows(*elf_rows(raw),checked)


def micro_source():
    functions=[]
    for mode in ("load","store"):
        for order in ORDERS:
            name=mode+"_"+order
            args=[param("view","readbuf" if mode=="load" else "mutbuf"),param("offset","usize")]
            if mode=="load":
                ops=[instruction("buffer.load.u64."+order,["view","offset"],[("answer","u64")])]
                returns=["u64"]
            else:
                args.append(param("value","u64"))
                ops=[instruction("buffer.store.u64."+order,["view","offset","value"]),
                     literal("answer","u32",0)]
                returns=["u32"]
            functions.append({"name":name,"params":args,"returns":returns,
                "effects":["read" if mode=="load" else "write","trap"],"entry":"entry",
                "blocks":[block("entry",args,ops,ret("answer"))]})
    functions.append({"name":"anchor","params":[],"returns":["u32"],"effects":[],
        "entry":"entry","blocks":[block("entry",[],[literal("answer","u32",17)],ret("answer"))]})
    return {"schema":SCHEMA,"module":"word_window","functions":functions}


class AArch64WordMemoryTests(unittest.TestCase):
    def test_actual_word_guard_endian_and_refusal_targets(self):
        checked=verify_program(micro_source())
        image=emit_program_aarch64_direct(checked)
        self.assertEqual(inspect_word_windows(image.object_bytes,checked),Counter(WORD_OPS))
        text,functions,calls=elf_rows(image.object_bytes)
        self.assertEqual(text,image.text_bytes)
        self.assertEqual(set(calls.values()),{"abort","__hia_aarch64_fn_4"})
        start,size,_=functions["__hia_aarch64_fn_1"]
        words=struct.unpack_from("<"+"I"*(size//4),text,start)
        base=image.object_bytes.index(text)
        for before,after in [(0x54000049,0x54000048),(0x54000042,0x54000043),
                             (0xd280010c,0xd28000ec),(0xdac00d29,0xd503201f),
                             (0xf9400129,0xf9400149),(0xd10043b0,0xd10063b0)]:
            index=(words.index(0xeb02015f)-4 if before==0xd10043b0 else words.index(before))
            altered=bytearray(image.object_bytes)
            struct.pack_into("<I",altered,base+start+4*index,after)
            with self.subTest(before=hex(before)),self.assertRaises(ValueError):
                inspect_word_windows(bytes(altered),checked)
        # Alter a legal failure B destination while retaining the encoding.
        i=words.index(0x54000049)+1
        altered=bytearray(image.object_bytes)
        struct.pack_into("<I",altered,base+start+4*i,words[i]+1)
        with self.assertRaises(ValueError):
            inspect_word_windows(bytes(altered),checked)

    def test_all_input_integer_guard_and_endian_semantics(self):
        import z3
        self.assertEqual(z3.get_version_string(),"4.15.4")
        n,o=z3.BitVecs("length offset",64)
        good=z3.And(z3.ULE(o,n),z3.UGE(n-o,z3.BitVecVal(8,64)))
        # Reference performs full precision addition, not wrapping offset+8.
        reference=z3.ULE(z3.ZeroExt(1,o)+8,z3.ZeroExt(1,n))
        s=z3.Solver();s.add(good!=reference);self.assertEqual(s.check(),z3.unsat)
        s=z3.Solver();s.add(good,z3.UGT(n-o,n));self.assertEqual(s.check(),z3.unsat)
        x=z3.BitVec("word",64)
        byte=[z3.Extract(8*i+7,8*i,x) for i in range(8)]
        rev=z3.Concat(*byte)
        for i in range(8):
            s=z3.Solver();s.add(z3.Extract(8*i+7,8*i,rev)!=byte[7-i])
            self.assertEqual(s.check(),z3.unsat)
        s=z3.Solver();s.add(z3.Concat(*[z3.Extract(8*i+7,8*i,rev) for i in range(8)])!=x)
        self.assertEqual(s.check(),z3.unsat)
        for wrong in (z3.UGE(n-o,8),z3.ULE(o+8,n),z3.And(z3.ULE(o,n),z3.UGT(n-o,8)),
                      z3.And(o<=n,z3.UGE(n-o,8))):
            s=z3.Solver();s.add(good!=wrong);self.assertEqual(s.check(),z3.sat)
        s=z3.Solver();s.add(rev!=x);self.assertEqual(s.check(),z3.sat)

    def test_prior_actual_v8_bytes_and_primitive_version_boundary(self):
        previous={
          "scalar_add": ((),"c690c4d8d04b7d811c50932f8324181af191c711e6582c707128775ab0a24498"),
          "read_byte": ((("read_byte",64),),"063892b9c72c492b658ec6722549d7706980a7ffa4dec87a2a6ba679dc8a427d"),
          "guarded_update": ((("update_byte",64),),"2219d1fa22e1c4998b56081ffc21b72e0fb48ac3f0e829759167e47b9495ccea")}
        for name,(exports,expected) in previous.items():
            source=json.loads((ROOT/"examples/hia_safe_core"/(name+".core.hepta")).read_bytes())
            obj=emit_program_aarch64_direct(verify_program(source),foreign_buffer_exports=exports)
            self.assertEqual(obj.sha256,expected)
        for version in range(1,9):
            wrong=micro_source();wrong["schema"]="hepta.hia.program.v"+str(version)
            with self.assertRaises(HIAProgramRejected):
                verify_program(wrong)
        for name in ("aarch64-direct",):
            p=build_profiles()[name]
            self.assertIn(SCHEMA,p["core_schemas"])
            self.assertTrue(set(WORD_OPS)<=set(p["opcodes"]))

    def test_original_owned_and_foreign_v9_word_programs(self):
        for src,exports in [(owned_program(),()),(foreign_program(),(("run",64),))]:
            p=verify_program(src)
            if exports:
                # The original fixture's public entry name is taken from the
                # exact declaration, not a substitute word-operation body.
                fn=src["functions"][0]["name"]
                exports=((fn,64),)
            m=emit_program_aarch64_direct(p,foreign_buffer_exports=exports)
            observed=inspect_word_windows(m.object_bytes,p)
            expected=Counter(o["op"] for f in p.as_dict()["functions"] for b in f["blocks"]
                             for o in b["ops"] if o["op"] in WORD_OPS)
            self.assertEqual(observed,expected)


class ExperimentalNDUOwnerBoundaryTests(unittest.TestCase):
    def test_both_selected_experimental_profiles_refuse_before_assembly_admission(self):
        import os
        from unittest.mock import patch
        from hepta import hia_native_helpers as helpers
        from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE
        from hepta.hia_program_aarch64_direct import HIAProgramAArch64DirectRejected
        from experiments.hia_android_ndu_word_object_20261224 import emit as android
        from experiments.hia_macos_ndu_word_object_20261224 import emit as macos

        # Valid digest selection substitutes a tiny inert source so this control
        # exercises the guard without fetching the separately pinned full input.
        raw, wire = b"inert source", b"{}"
        clean = {k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        for module in (android, macos):
            with self.subTest(module=module.__name__), patch.dict(os.environ, clean, clear=True), \
                 patch.object(module, "SOURCE_SHA", sha256(raw).hexdigest()), \
                 patch.object(module, "MANIFEST_SHA", sha256(wire).hexdigest()), \
                 patch.object(module, "assemble_program", side_effect=AssertionError("selected assembly entered")) as assembly, \
                 patch.object(module, "verify_program", side_effect=AssertionError("selected Core entered")) as core:
                with patch.dict(os.environ, {"HEPTA_HIA_TEST_MANIFEST":"selected"}):
                    with self.assertRaisesRegex(HIAProgramAArch64DirectRejected, "native helper selections"):
                        module.emit(raw, wire)
                with helpers.native_helpers_scope(), patch.object(helpers, "_CORE_ARM64_BUILD", object()):
                    with self.assertRaisesRegex(HIAProgramAArch64DirectRejected, "native Core ARM64 composition"):
                        module.emit(raw, wire)
                token = MODULE_CORE_JSON_INTAKE.set(object())
                try:
                    with self.assertRaisesRegex(HIAProgramAArch64DirectRejected, "private module Core JSON intake"):
                        module.emit(raw, wire)
                finally:
                    MODULE_CORE_JSON_INTAKE.reset(token)
                assembly.assert_not_called()
                core.assert_not_called()


if __name__=="__main__":
    unittest.main()
