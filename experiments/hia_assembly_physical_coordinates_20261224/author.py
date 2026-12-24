"""Author a pure HIA streaming physical coordinate stepper (not source admission)."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import argparse,ast,json,sys
from hashlib import sha256
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE_OWNER_SHA="a999df4459c54b26f1d38a94bb4ff69c8754b3f196f1bd112cd4a462bddfea8a"
LOCATION_OWNER_SHA="58847a084ef70b034833561c87cfe1c31c32624b31fd42dee22d262d7835c126"
AUTHOR_BUILDER_SHA="46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce"
EXPORTS=["coordinate_start","coordinate_step","coordinate_query","coordinate_finish"]
# State = 1 + line0 + raw-line-byte-count * 2^14 + completed scalar
# count * 2^29 + mode * 2^44. Mode 10 is a physically consumed CR pending LF.
# The raw byte offset is the relay's enumerated input index, not authenticated
# state. A stream's observations are meaningful only after complete replay.
SOURCE=r'''
def state_pack(line:u64,bytes_seen:u64,scalars:u64,mode:u64) -> u64:
    return 1 + line + bytes_seen * 16384 + scalars * 536870912 + mode * 17592186044416

def state_valid(state:u64) -> bool:
    if state == 0 or state > 281474976710656:
        return False
    x = state - 1
    bytecol = (x >> 14) & 32767
    scalarcol = (x >> 29) & 32767
    mode = x >> 44
    if bytecol > 16384 or scalarcol > bytecol or mode > 10:
        return False
    if mode == 10:
        return scalarcol > 0
    if mode != 0:
        return bytecol > scalarcol
    return True

def coordinate_start() -> u64:
    return 1

def coordinate_step(state:u64,byte:u64,offset:u64) -> u64:
    if state_valid(state) == False or byte > 255 or offset >= 1048576:
        return 0
    x = state - 1
    line = x & 16383
    bytecol = (x >> 14) & 32767
    scalarcol = (x >> 29) & 32767
    mode = x >> 44
    if mode == 10 or mode == 0:
        if byte == 10:
            if line == 16383:
                return 0
            return state_pack(line + 1,0,0,0)
    if mode == 10 or bytecol == 16384:
        return 0
    bytecol = bytecol + 1
    if mode == 0:
        if byte == 13:
            return state_pack(line,bytecol,scalarcol + 1,10)
        if byte == 9 or (byte >= 32 and byte < 128):
            return state_pack(line,bytecol,scalarcol + 1,0)
        if byte >= 194 and byte <= 223:
            return state_pack(line,bytecol,scalarcol,1)
        if byte == 224:
            return state_pack(line,bytecol,scalarcol,4)
        if byte == 237:
            return state_pack(line,bytecol,scalarcol,5)
        if byte == 239:
            return state_pack(line,bytecol,scalarcol,8)
        if (byte >= 225 and byte <= 236) or byte == 238:
            return state_pack(line,bytecol,scalarcol,2)
        if byte == 240:
            return state_pack(line,bytecol,scalarcol,6)
        if byte >= 241 and byte <= 243:
            return state_pack(line,bytecol,scalarcol,3)
        if byte == 244:
            return state_pack(line,bytecol,scalarcol,7)
        return 0
    if byte < 128 or byte > 191:
        return 0
    if mode == 1:
        return state_pack(line,bytecol,scalarcol + 1,0)
    if mode == 2 or mode == 3:
        return state_pack(line,bytecol,scalarcol,mode - 1)
    if mode == 4:
        if byte < 160:
            return 0
        return state_pack(line,bytecol,scalarcol,1)
    if mode == 5:
        if byte > 159:
            return 0
        return state_pack(line,bytecol,scalarcol,1)
    if mode == 6:
        if byte < 144:
            return 0
        return state_pack(line,bytecol,scalarcol,2)
    if mode == 7:
        if byte > 143:
            return 0
        return state_pack(line,bytecol,scalarcol,2)
    if mode == 8:
        if byte == 187:
            return state_pack(line,bytecol,scalarcol,9)
        return state_pack(line,bytecol,scalarcol,1)
    if mode == 9:
        if byte == 191:
            return 0
        return state_pack(line,bytecol,scalarcol + 1,0)
    return 0

def coordinate_query(state:u64,selector:u64) -> u64:
    if state_valid(state) == False:
        return 0
    x = state - 1
    mode = x >> 44
    if mode != 0 and mode != 10:
        return 0
    if selector == 1:
        return (x & 16383) + 1
    if selector == 2:
        return ((x >> 14) & 32767) + 1
    if selector == 3:
        return ((x >> 29) & 32767) + 1
    return 0

def coordinate_finish(state:u64,byte_length:u64) -> u64:
    if state_valid(state) == False or byte_length > 1048576:
        return 0
    if ((state - 1) >> 44) != 0:
        return 0
    return 1
'''
def sha(raw):return sha256(raw).hexdigest()
def generate(root):
    for name,identity in (("hepta/hia_agent_assembly.py",SOURCE_OWNER_SHA),("tools/hia_source_locations.py",LOCATION_OWNER_SHA),("tools/generate_hia_selfhost.py",AUTHOR_BUILDER_SHA)):
        assert sha((root/name).read_bytes())==identity
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
    nodes=ast.parse(SOURCE).body
    signatures={node.name:([arg.annotation.id for arg in node.args.args],node.returns.id) for node in nodes}
    names={node.name:node.name for node in nodes};total=total_scalar_functions(nodes)
    functions=[]
    for node in nodes:
        b=Builder(node,names,signatures,total);b.statements(node.body)
        functions.append({"name":node.name,"params":[b.param(x) for x in b.params],"returns":[b.returns],
                          "effects":["trap"] if node.name in ("state_valid","coordinate_step","coordinate_query","coordinate_finish") else [],
                          "entry":"b0","blocks":b.blocks})
    doc=compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"assembly_physical_coordinates_v1","exports":EXPORTS,"functions":functions})
    return render_assembly(doc).encode("utf-8")
def main():
    a=argparse.ArgumentParser();a.add_argument("--source-root",type=Path,required=True);a.add_argument("--check",action="store_true");n=a.parse_args()
    data=generate(n.source_root.resolve(strict=True));p=HERE/"coordinates.hepta"
    if n.check:assert p.read_bytes()==data
    else:
        with p.open("xb") as f:f.write(data)
    print(json.dumps({"source_sha256":sha(data),"source_bytes":len(data)},sort_keys=True))
if __name__=="__main__":main()
