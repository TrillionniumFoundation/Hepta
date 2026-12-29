"""Check frame indexing, byte loads/stores and return restoration in a local model."""
from hashlib import sha256
import json
from pathlib import Path
import z3 as z


def run():
    ptr,depth,disp,other,x = z.BitVecs("entry depth disp other value",64)
    memory = z.Array("memory",z.BitVecSort(64),z.BitVecSort(8))
    # The caller offers at most 64 KiB below RSP and a valid return
    # address. Arithmetic here assumes flat, accessible byte memory.
    valid = [z.UGE(ptr,65536),z.ULE(ptr,2**64-8),
             depth&7==0,z.UGT(depth,0),z.ULE(depth,65536),
             disp&7==0,z.ULT(disp,depth)]
    facts,controls = {},{}
    def query(name,bad,extra=(),negative=False):
        solver = z.SolverFor("QF_AUFBV")
        solver.set(timeout=45000)
        solver.add(*valid,*extra,bad)
        result = solver.check()
        expect = z.sat if negative else z.unsat
        if result!=expect:
            raise ValueError(name+" "+str(result))
        (controls if negative else facts)[name] = str(result)

    def load(m,addr):
        return z.Concat(*[z.Select(m,addr+i) for i in reversed(range(8))])
    def put(m,addr,v):
        for i in range(8):
            m = z.Store(m,addr+i,z.Extract(8*i+7,8*i,v))
        return m
    def imm(v):
        return z.SignExt(32,z.Extract(31,0,v))
    sp = ptr-depth
    addr = sp+imm(disp)
    slot = z.LShR(depth,3)-1-z.LShR(disp,3)
    stored = put(memory,addr,x)
    different = [other&7==0,z.ULT(other,depth),other!=disp]
    query("nonempty",z.BoolVal(True),different,True)
    query("disp32",imm(disp)!=disp)
    query("private_word",z.Or(z.ULT(addr,sp),z.UGE(addr+7,ptr)))
    query("index",z.Or(z.UGE(slot,z.LShR(depth,3)),addr!=ptr-8*(slot+1)))
    query("new_top_is_last",slot!=z.LShR(depth,3)-1,[disp==0])
    query("old_index_after_push",addr!=(sp-8)+imm(disp+8),[z.ULT(depth,65536)])
    query("little_endian",load(stored,addr)!=x)
    query("other_slot",load(stored,sp+other)!=load(memory,sp+other),different)
    query("return_slot",load(stored,ptr)!=load(memory,ptr))
    query("restore_rsp",sp+imm(depth)!=ptr)
    query("missing_word",sp+imm(depth-8)!=ptr,negative=True)
    query("reverse_word_order",load(stored,sp+depth-8-disp)!=x,[depth==16,disp==0],True)
    return dict(schema="hepta.hia.spill-model.v1",z3=z.get_version_string(),
                driver=sha256(Path(__file__).read_bytes()).hexdigest(),
                upper_bound_bytes=65536,rules=facts,controls=controls)


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
