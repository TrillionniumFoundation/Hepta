"""Prove and emulate the actual linked static JNI paths. No device required."""
from __future__ import annotations

import argparse
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent)]
import build
import image
from image import digest, require
from encoder12 import encode
from pair12_model import MASK, compare, meaning, machine
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_pair8 import request_for
from hepta.hia_program import execute_program
import unicorn as uc
from unicorn import arm64_const as reg
import z3 as z

EDGE = (0,1,2,0x7fffffff,0x80000000,0x80000001,0xfffffffe,MASK)
HIGH = ((0,0),(MASK,0),(0,MASK),(0xa5a5a5a5,0x5a5a5a5a))
X = [getattr(reg, "UC_ARM64_REG_X"+str(i)) for i in range(31)]
D = [getattr(reg, "UC_ARM64_REG_D"+str(i)) for i in range(8,16)]
EXIT, STACK, BIAS = 0x400000, 0x300000, 0x100000


def vm(core, x, y):
    result = execute_program(core,"calculate",[x&MASK,y&MASK],max_steps=8,max_heap_bytes=0,max_call_depth=1)
    require(result["status"] == "returned" and result["program_sha256"] == core.sha256, "bad Core replay")
    return result["result"]


class Emulator:
    def __init__(self, data, linked):
        self.entries = linked["subjects"]
        self.engine = m = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
        start = BIAS+linked["rx_address"]
        offset, size = linked["rx_offset"], linked["rx_size"]
        base = start & ~4095
        span = (start+size-base+4095)&~4095
        m.mem_map(base,span,uc.UC_PROT_READ|uc.UC_PROT_WRITE)
        m.mem_write(start,data[offset:offset+size])
        m.mem_protect(base,span,uc.UC_PROT_READ|uc.UC_PROT_EXEC)
        self.trace = []
        m.hook_add(uc.UC_HOOK_CODE,lambda _,pc,n,__ : self.trace.append((pc,n)))
        m.hook_add(uc.UC_HOOK_MEM_READ|uc.UC_HOOK_MEM_WRITE,lambda *_:self.trace.append("data"))
        self.initial = {r:0x123456789ab00000+i for i,r in enumerate(X[2:]+D)}
        self.initial.update({X[30]:EXIT,reg.UC_ARM64_REG_SP:STACK})

    def run(self,key,x,y):
        entry = self.entries[key]
        addr = BIAS+entry["entry"]
        target = BIAS+entry["target"]
        m = self.engine
        self.trace.clear()
        self.initial.update({X[2]:x,X[3]:y})
        for r,v in self.initial.items():
            m.reg_write(r,v)
        m.reg_write(X[0],0x11111111)
        m.reg_write(X[1],0x22222222)
        m.reg_write(reg.UC_ARM64_REG_NZCV, ((x^y)&15)<<28)
        m.emu_start(addr,EXIT,count=6)
        wanted = [(pc+step,4) for pc in (addr,target) for step in (0,4,8)]
        require(m.reg_read(reg.UC_ARM64_REG_PC) == EXIT and self.trace == wanted,
                "wrong JNI instruction trace or data access")
        require(all(m.reg_read(r) == v for r,v in self.initial.items()), "register contract changed")
        return m.reg_read(X[0])


def refused(data, fixtures):
    try:
        image.inspect(data,fixtures)
    except ValueError:
        return
    raise ValueError("admitted a changed ELF")


def negative(data, linked, fixtures):
    flips = labels = 0
    for key,row in linked["subjects"].items():
        for where in ("entry_offset","leaf_offset"):
            for bit in range(96):
                altered = bytearray(data)
                altered[row[where]+bit//8] ^= 1 << (bit%8)
                refused(bytes(altered),fixtures)
                flips += 1
        for wrong in image.KEYS:
            if key != wrong:
                altered = bytearray(data)
                pos = row["leaf_offset"]
                altered[pos:pos+12] = fixtures[wrong]["code"]
                refused(bytes(altered),fixtures)
                labels += 1
    for bad in (data[:64],data[:-1],data[:18]+b"\x3e\0"+data[20:],
                data.replace(image.PREFIX.encode(),b"Z"+image.PREFIX[1:].encode(),1)):
        refused(bad,fixtures)
    require((flips,labels) == (2304,132), "incomplete negative controls")
    return {"single_bit_refusals":flips,"wrong_leaf_refusals":labels,"other_elf_refusals":4}


def prove(data, fixtures):
    require(z.get_version_string() == "4.15.4" and uc.__version__ == "2.1.4", "unexpected solver/emulator")
    linked = image.inspect(data,fixtures)
    emulator = Emulator(data,linked)
    cores, leaves, proof = {}, {}, {}
    for key,item in fixtures.items():
        core, name, descriptor = request_for(assemble_program(item["source"]))
        require(core.sha256 == item["core"] and name == "calculate" and descriptor.hex() == key,
                "different admitted Core")
        off = linked["subjects"][key]["leaf_offset"]
        leaf = data[off:off+12]
        require(encode(*descriptor) == leaf == item["code"], "VM encoder differs")
        cores[key], leaves[key] = core, leaf
        # inspect() has checked MOV W0,W2, MOV W1,W3 and the unconditional
        # tail branch to this exact literal. Model that data transfer before
        # decoding the supplied leaf with the independent ISA model.
        x,y = z.BitVecs("jni_x2 jni_x3",64)
        regs = [z.ZeroExt(32,z.Extract(31,0,w)) for w in (x,y)]
        solver = z.SolverFor("QF_BV")
        solver.set(timeout=5000)
        solver.add(meaning(core,(x,y)) != machine(leaf,regs))
        query = solver.to_smt2()
        require(solver.check() == z.unsat, "JNI result can differ from Core or proof incomplete")
        for a,b in product(EDGE,repeat=2):
            result = vm(core,a,b)
            for higha,highb in HIGH:
                actual = emulator.run(key, a | (higha<<32), b | (highb<<32))
                require(actual == result, "JNI emulation differs from Core")
        proof[key] = {"core_sha256":core.sha256,"original_sha256":digest(item["original"]),
                      "renamed_sha256":digest(item["renamed"]),"leaf":leaf.hex(),
                      "query_sha256":digest(query.encode()),"different_output":"unsat"}
    matrix = json.loads(image.pinned(image.ARM/"matrix.json",image.MATRIX))
    expected = {(row["core"],row["arm"]):row["different_output"] for row in matrix["matrix"]}
    equal = different = 0
    for left,right in product(image.KEYS,repeat=2):
        witness = compare(cores[left],leaves[right])
        require(expected[left,right] == ("sat" if witness else "unsat"), "different matrix classification")
        if witness:
            different += 1
            result = emulator.run(right,*witness)
            require(result == vm(cores[right],*witness) != vm(cores[left],*witness), "counterexample failed")
        else:
            equal += 1
    require((equal,different) == (40,104), "wrong comparison inventory")
    return {"schema":"hia.pair12.jni.local.v1", "elf":linked,"subjects":proof,
            "negative":negative(data,linked,fixtures),"solver":z.get_version_string(),"unicorn":uc.__version__,
            "all_domain_diagonal":len(proof), "equal_matrix_cells":equal, "replayed_witnesses":different,
            "emulated_boundary_calls":len(proof)*len(EDGE)**2*len(HIGH),
            "art_execution":False,"device_execution":False,"deployment_authority":False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image",type=Path,required=True)
    parser.add_argument("--apk",type=Path)
    args = parser.parse_args()
    data = args.image.read_bytes()
    report = prove(data,image.subjects())
    if args.apk:
        report["package"] = build.packaged(args.apk,data)
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
