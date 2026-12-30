# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Initial HIALOW01 transitions and a separate synthetic in-shard continuation."""
from pathlib import Path
import sys
from support import q,need

START = dict(core_lowering=266,core_emitter=251,byte_wrapper=214,machine_object=357,execution_observation=315)
PINS = {"units.py":"7ee4c1084cac853e164d613bbd66ed80b494150f0535c8ac649e2fbdcecb0b59",
        "samples.py":"4a04f8d42a7f753dacc7bf089545967388dcaf1893585722e179859b47c2b304",
        "packing.py":"38af388858fff590ccb83841524f2fb672b4ea93733315b9ad6108eeab2c18f4"}


def continuation(t,idx,doc,entries,ir,shard):
    # Exercise a real effect position in the selected shard. The state is
    # deliberately synthetic. No primitive is dispatched to the host.
    ins = next(op for op in ir[shard*64:(shard+1)*64] if op["kind"] == "effect")
    pc = ins["pc"]
    entry = entries[ins["function"]]
    mode = entry["mode"]
    magic = doc["protocol_magic"]
    out,work = doc["output_bytes"],doc["workspace_bytes"]
    state = bytearray(work)
    state[:40] = q(magic,2,1,pc,mode)
    state[88:96] = q(shard)
    handles = [doc["literal_count"]+i+1 for i in range(entry["slots"])]
    state[1024:1024+len(handles)*8] = q(*handles)

    def value(ref):
        if hasattr(ref,"value"):
            return ref.value
        return ref.index+1 if ref.kind == "constant" else handles[ref.index]

    args = list(map(value,ins["arguments"]))
    vec = list(map(value,ins.get("vector",())))
    dst = [1024+v.index*8 for v in ins["destinations"]]
    request = q(magic,2,1,shard).ljust(128,b"\0")
    head = q(magic,2,ins["opcode"],len(args),len(vec),len(dst),pc,0,*args)
    expected = (head.ljust(128,b"\0")+q(*vec)).ljust(out,b"\0")
    after = state.copy()
    after[:64] = q(magic,1,2,pc+1,mode,0,ins["opcode"],len(dst))
    after[64:88] = q(*dst).ljust(24,b"\0")
    n,a,w = t.call(idx,"pc-"+str(pc),request,out,work,bytes(state),kind="synthetic")
    need(n == 1 and a == expected and w == after,(idx,"IR effect request"))


def compiler(t):
    source = t.root/"experiments/hia_meaningful_entries"
    for path,key in PINS.items():
        t.c.pin(source/path,key)
    sys.path.insert(0,str(source))
    import units
    for name,first in START.items():
        doc,entries,ir,pool = units.metadata(name,t.root)
        starts = {(v["pc"]-1)//64 for v in entries.values()}
        total = (len(ir)+63)//64
        handed = {}
        for shard in range(total):
            idx = "h"+str(first+shard)
            path = f"examples/hia_bootstrap/{name}_{shard:03d}.hepta"
            need(t.paths[idx] == path,"ordered module")
            if shard in starts:
                for f in units.cases(path,t.root):
                    mode = entries[f.label]["mode"]
                    if shard:
                        need(f.initial == handed[mode],"workspace from module zero")
                    n,a,w = t.call(idx,f.label,f.data,f.out,f.work,f.initial,
                                   kind="forward" if shard else "mode")
                    need(n == f.code and a == f.expected and w == f.expected_state,(idx,f.label,"initial step"))
                    if n == 2:
                        handed[mode] = w
            if shard:
                continuation(t,idx,doc,entries,ir,shard)
        idx = "h"+str(first+total)
        need(t.paths[idx] == f"examples/hia_bootstrap/{name}_pool.hepta","pool")
        n,a,w = t.empty(idx,len(pool))
        need(n == len(pool) and a == pool and w == b"","literal pool")
        n,a,w = t.call(idx,"extra-data",b"nonempty",len(pool),0,negative=True)
        need(n == 0xfffffffd and not any(a),"non-empty argument to a pool")
