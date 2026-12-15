"""Author the explicit HIASET native wheel streaming profile.

The fixed carrier captures one immutable request and owns private work state.
HIA validates all volumes and members, binds three independent identities, and
produces every ZIP header, metadata and RECORD byte. Payload spans refer only
to those already admitted immutable bytes. No second full archive buffer is
needed, and no legacy HIAREL owner or transport is changed.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import ast
import copy

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document
from tools import generate_hia_native_wheel_archive as legacy
from tools import generate_hia_release_collection as collection

ROOT = Path(__file__).resolve().parents[1]
WORK_BYTES = 262144
SET_LIMIT = 1073872896
DISPATCH_LIMIT = 4194304
REQUEST_LIMIT = 128 + SET_LIMIT + DISPATCH_LIMIT
OUTPUT_BYTES = 4096
CTX = 240000
SET_TABLE = 180000
SET_STATE = 221000
SET_VOLUMES = 220000
TABLE = 8192
ROW = 96
RECORD = 65536
NAME = 4096
META = 4608
DIGEST = 1280
INVALID = 4294967295
SPACE = 4294967294
IDENTITY = 4294967293
REQUEST_MAGIC = int.from_bytes(b"HIAWSC01", "little")
SPAN_MAGIC = int.from_bytes(b"HIAWSO01", "little")
STATE_MAGIC = int.from_bytes(b"HIAWSB01", "little")

ENTRY = r'''
def archive(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) != WORK_BYTES or length(o) < OUTPUT_BYTES:
        return SPACE
    if length(s) < 128 or length(s) > REQUEST_LIMIT:
        return INVALID
    if word_load(s,0) != REQUEST_MAGIC or word_load(s,8) != 1:
        return INVALID
    if word_load(w,CTX) == 0:
        status = prepare(s,w)
        if status != 0:
            return status
    if word_load(w,CTX) != STATE_MAGIC or word_load(w,CTX+8) != length(s):
        return INVALID
    i = 0
    while i < 128:
        if word_load(w,CTX+256+i) != word_load(s,i):
            return IDENTITY
        i = i+8
    return emit(s,o,w)

def prepare(s:readbuf,w:mutbuf) -> u64:
    plen = word_load(s,16)
    newsize = word_load(s,24)
    if plen < 64 or plen > SET_LIMIT or newsize < 176 or newsize > DISPATCH_LIMIT:
        return INVALID
    if plen+newsize != length(s)-128:
        return INVALID
    if elf_signature(s,128+plen,newsize) == 0:
        return INVALID
    status = admit_set(s,w,128,plen)
    if status != 0:
        return status
    count = word_load(s,152)
    sha_read(s,128,plen,w)
    if digest_equal(s,32,w) == 0:
        return IDENTITY
    sha_read(s,128+plen,newsize,w)
    if digest_equal(s,96,w) == 0:
        return IDENTITY
    index = 0
    found = 0
    while index < count:
        src = SET_TABLE+index*ROW
        row = TABLE+index*ROW
        name = word_load(w,src)
        n = word_load(w,src+8)
        mode = word_load(w,src+16)
        size = word_load(w,src+24)
        data = word_load(w,src+48)
        if name_ok(s,name,n) == 0:
            return INVALID
        if mode == 320 and elf_signature(s,data,size) == 0:
            return INVALID
        set_copy_within(w,src+64,row+64,32)
        if n == 3 and byte(s,name) == 104 and byte(s,name+1) == 105 and byte(s,name+2) == 97:
            if found != 0 or mode != 320 or size < 176:
                return INVALID
            if set_same_digest(s,64,w,src+64) == 0:
                return IDENTITY
            found = 1
            data = 128+plen
            size = newsize
            copy_read(s,96,w,row+64,32)
        word_store(w,row,name)
        word_store(w,row+8,n)
        word_store(w,row+16,data)
        word_store(w,row+24,size)
        word_store(w,row+32,mode)
        index = index+1
    if found != 1:
        return INVALID
    total = make_zip_plan(s,w,count)
    if total >= IDENTITY:
        return total
    word_store(w,CTX,STATE_MAGIC)
    word_store(w,CTX+8,length(s))
    word_store(w,CTX+16,count)
    word_store(w,CTX+48,0)
    word_store(w,CTX+56,0)
    word_store(w,CTX+64,0)
    word_store(w,CTX+72,0)
    copy_read(s,0,w,CTX+256,128)
    return 0

def emit(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    count = word_load(w,CTX+16)
    total = word_load(w,CTX+40)
    if count == 0 or count > MEMBER_LIMIT or total == 0 or total > ZIP_LIMIT:
        return INVALID
    section = word_load(w,CTX+56)
    index = word_load(w,CTX+64)
    sub = word_load(w,CTX+72)
    if section > 3 or sub > 1 or index > count+4:
        return INVALID
    kind = 0
    at = 0
    size = 0
    if section == 0:
        if index >= count+4:
            return INVALID
        row = TABLE+index*ROW
        if sub == 0:
            n = member_name(s,w,count,index)
            size = 30+n
            if size > OUTPUT_BYTES-64:
                return INVALID
            zip_local(o,64,n,word_load(w,row+24),word_load(w,row+48))
            copy_work(w,NAME,o,94,n)
            kind = 1
            at = 64
            word_store(w,CTX+72,1)
        else:
            size = word_load(w,row+24)
            if index < count:
                kind = 2
                at = word_load(w,row+16)
            else:
                kind = 3
                if index < count+3:
                    if metadata(s,w,count,index-count) != size:
                        return INVALID
                    at = META
                else:
                    at = RECORD
            word_store(w,CTX+72,0)
            index = index+1
            word_store(w,CTX+64,index)
            if index == count+4:
                word_store(w,CTX+56,1)
                word_store(w,CTX+64,0)
    elif section == 1:
        if index >= count+4 or sub != 0:
            return INVALID
        row = TABLE+index*ROW
        n = member_name(s,w,count,index)
        size = 46+n
        if size > OUTPUT_BYTES-64:
            return INVALID
        zip_central(o,64,n,word_load(w,row+24),word_load(w,row+48),word_load(w,row+40),word_load(w,row+32))
        copy_work(w,NAME,o,110,n)
        kind = 1
        at = 64
        index = index+1
        word_store(w,CTX+64,index)
        if index == count+4:
            word_store(w,CTX+56,2)
            word_store(w,CTX+64,0)
    elif section == 2:
        if index != 0 or sub != 0:
            return INVALID
        zip_end(o,64,count+4,word_load(w,CTX+32),word_load(w,CTX+24))
        kind = 1
        at = 64
        size = 22
        word_store(w,CTX+56,3)
    else:
        if index != 0 or sub != 0 or word_load(w,CTX+48) != total:
            return INVALID
    if kind == 2:
        if at > length(s) or size > length(s)-at:
            return INVALID
    if kind == 3:
        if at > length(w) or size > length(w)-at:
            return INVALID
    used = word_load(w,CTX+48)
    if used > total or size > total-used:
        return INVALID
    word_store(w,CTX+48,used+size)
    word_store(o,0,SPAN_MAGIC)
    word_store(o,8,kind)
    word_store(o,16,at)
    word_store(o,24,size)
    word_store(o,32,total)
    word_store(o,40,count+4)
    word_store(o,48,0)
    word_store(o,56,0)
    if kind == 1:
        return 64+size
    return 64

def elf_signature(s:readbuf,at:u64,size:u64) -> u64:
    if size < 7:
        return 0
    if byte(s,at) != 127 or byte(s,at+1) != 69 or byte(s,at+2) != 76 or byte(s,at+3) != 70:
        return 0
    if byte(s,at+4) != 2 or byte(s,at+5) != 1 or byte(s,at+6) != 1:
        return 0
    return 1

def digest_equal(s:readbuf,at:u64,w:mutbuf) -> u64:
    i = 0
    while i < 32:
        if byte(s,at+i) != byte(w,DIGEST+i):
            return 0
        i = i+1
    return 1

def metadata(s:readbuf,w:mutbuf,count:u64,kind:u64) -> u64:
    if kind == 0:
        return literal_5(w,META)-META
    if kind == 1:
        return literal_6(w,META)-META
    at = literal_7(w,META)
    at = digest_hex(s,32,w,at)
    at = literal_8(w,at)
    at = decimal(w,at,word_load(s,16))
    at = literal_9(w,at)
    at = decimal(w,at,count)
    at = literal_13(w,at)
    at = decimal(w,at,word_load(s,144))
    at = literal_14(w,at)
    at = digest_hex(s,64,w,at)
    at = literal_15(w,at)
    at = digest_hex(s,96,w,at)
    at = literal_16(w,at)
    return literal_10(w,at)-META

def digest_hex(s:readbuf,base:u64,w:mutbuf,at:u64) -> u64:
    i = 0
    while i < 32:
        value = byte(s,base+i)
        store(w,at+i*2,hex_digit(value>>4))
        store(w,at+i*2+1,hex_digit(value&15))
        i = i+1
    return at+64
'''

ADMIT = r'''
def admit_set(s:readbuf,w:mutbuf,base:u64,extent:u64) -> u64:
    if extent < 64 or extent > SET_LIMIT:
        return INVALID
    if word_load(s,base) != SET_MAGIC or word_load(s,base+8) != 1 or word_load(s,base+56) != 0:
        return INVALID
    volumes = word_load(s,base+16)
    count = word_load(s,base+24)
    manifest = word_load(s,base+32)
    if volumes == 0 or volumes > 4 or count == 0 or count > MEMBER_LIMIT:
        return INVALID
    if word_load(s,base+40) != extent or manifest > 131072 or manifest > extent:
        return INVALID
    if manifest < 64+volumes*64+count*73:
        return INVALID
    word_store(w,SET_STATE,0)
    word_store(w,SET_STATE+8,0)
    at = manifest
    index = 0
    while index < volumes:
        declared = base+64+index*64
        if word_load(s,declared) != at or word_load(s,declared+16) != word_load(w,SET_STATE):
            return INVALID
        size = word_load(s,declared+8)
        if at > extent or size > extent-at:
            return INVALID
        if set_scan_volume(s,w,base+at,size,index) == 0:
            return INVALID
        row = SET_VOLUMES+index*64
        if word_load(s,declared+24) != word_load(w,row+24):
            return INVALID
        if set_same_digest(s,declared+32,w,row+32) == 0:
            return IDENTITY
        at = at+size
        index = index+1
    if at != extent or word_load(w,SET_STATE) != count or word_load(s,base+48) != word_load(w,SET_STATE+8):
        return INVALID
    if set_manifest_size(w,count,volumes) != manifest:
        return INVALID
    at = 64+volumes*64
    index = 0
    while index < count:
        row = SET_TABLE+index*ROW
        n = word_load(w,row+8)
        if at > manifest or manifest-at < 72 or n > manifest-at-72:
            return INVALID
        if word_load(s,base+at) != n or word_load(s,base+at+8) != word_load(w,row+16):
            return INVALID
        if word_load(s,base+at+16) != word_load(w,row+24) or word_load(s,base+at+24) != word_load(w,row+32):
            return INVALID
        if word_load(s,base+at+32) != word_load(w,row+40):
            return INVALID
        if set_same_digest(s,base+at+40,w,row+64) == 0:
            return IDENTITY
        if set_same_name(s,base+at+72,word_load(w,row),n) == 0:
            return INVALID
        at = at+72+n
        index = index+1
    if at != manifest:
        return INVALID
    return 0
'''


def literal(index, raw):
    text = f"\ndef literal_{index}(o:mutbuf,at:u64) -> u64:\n"
    for offset in range(0, len(raw), 8):
        piece = raw[offset:offset+8]
        if len(piece) == 8:
            text += f"    word_store(o,at+{offset},{int.from_bytes(piece,'little')})\n"
        else:
            for j, byte in enumerate(piece):
                text += f"    store(o,at+{offset+j},{byte})\n"
    return text + f"    return at+{len(raw)}\n"


def source_program():
    old = ast.parse(legacy.source_program())
    archive = next(n for n in old.body if isinstance(n, ast.FunctionDef) and n.name == "archive")
    start = next(i for i,n in enumerate(archive.body)
                 if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)
                 and isinstance(n.value.func,ast.Name) and n.value.func.id == "crc_init")
    end = next(i for i,n in enumerate(archive.body)
               if isinstance(n,ast.If) and ast.unparse(n.test) == "word_load(s, 8) == 0")
    plan_body = copy.deepcopy(archive.body[start:end])
    loop = next(n for n in plan_body if isinstance(n,ast.While))
    branch = next(n for n in loop.body if isinstance(n,ast.If) and ast.unparse(n.test) == "i < count")
    hashes = [i for i,n in enumerate(branch.body) if isinstance(n,ast.Expr)
              and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name)
              and n.value.func.id == "sha_read"]
    assert len(hashes) == 1
    branch.body[hashes[0]] = ast.parse("set_copy_within(w,row+64,1280,32)").body[0]
    ending = ast.parse(f"""
if total > {SET_LIMIT+DISPATCH_LIMIT+1048576}:
    return {INVALID}
word_store(w,{CTX+24},local_n)
word_store(w,{CTX+32},central_n)
word_store(w,{CTX+40},total)
return total
""").body
    plan = ast.parse("def make_zip_plan(s:readbuf,w:mutbuf,count:u64) -> u64:\n    return 0\n").body[0]
    plan.body = plan_body + ending
    helpers = [n for n in old.body if isinstance(n,ast.FunctionDef)
               and n.name not in {"archive","metadata","literal_6","literal_7"}]
    common = ast.parse(collection.COMMON)
    names = {n.name for n in common.body if isinstance(n,ast.FunctionDef)}
    constants = {**collection.CONSTANTS,
                 "STATE":SET_STATE,"TABLE":SET_TABLE,"VOL_TABLE":SET_VOLUMES,
                 **{n:int.from_bytes(v.encode("ascii"),"little") for n,v in collection.MAGICS.items()}}
    class Common(ast.NodeTransformer):
        def visit_FunctionDef(self,node):
            node.name = "set_" + node.name
            return self.generic_visit(node)
        def visit_Name(self,node):
            if node.id in names:
                return ast.copy_location(ast.Name(id="set_"+node.id,ctx=node.ctx),node)
            if node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]),node)
            return node
    common = Common().visit(common)
    literals = literal(6, legacy.LITERALS[6].replace(b"hepta.hia.native-wheel.v1",b"hepta.hia.native-wheel-set.v1"))
    literals += literal(7,b'{"schema":"hepta.hia.native-wheel-set-package.v1","package_sha256":"')
    literals += literal(13,b',"volumes":')
    literals += literal(14,b',"original_dispatcher_sha256":"')
    literals += literal(15,b'","wheel_dispatcher_sha256":"')
    literals += literal(16,b'"')
    tree = ast.parse(ENTRY + ADMIT + literals)
    tree.body += [plan,*helpers,*common.body]
    limit = collection.CONSTANTS["MEMBER_LIMIT"]
    if (SET_TABLE+limit*ROW > SET_VOLUMES or SET_VOLUMES+4*64 > SET_STATE
            or TABLE+(limit+4)*ROW > RECORD or RECORD+(limit+4)*224 > SET_TABLE):
        raise ValueError("wheel tables overlap")
    values = dict(MEMBER_LIMIT=limit,WORK_BYTES=WORK_BYTES,OUTPUT_BYTES=OUTPUT_BYTES,SET_LIMIT=SET_LIMIT,
                  DISPATCH_LIMIT=DISPATCH_LIMIT,REQUEST_LIMIT=REQUEST_LIMIT,
                  CTX=CTX,SET_TABLE=SET_TABLE,SET_STATE=SET_STATE,SET_VOLUMES=SET_VOLUMES,
                  TABLE=TABLE,ROW=ROW,RECORD=RECORD,NAME=NAME,META=META,DIGEST=DIGEST,
                  INVALID=INVALID,SPACE=SPACE,IDENTITY=IDENTITY,
                  REQUEST_MAGIC=REQUEST_MAGIC,SPAN_MAGIC=SPAN_MAGIC,STATE_MAGIC=STATE_MAGIC,
                  ZIP_LIMIT=SET_LIMIT+DISPATCH_LIMIT+1048576,
                  SET_MAGIC=int.from_bytes(b"HIASET01","little"))
    class Constants(ast.NodeTransformer):
        def visit_Name(self,node):
            if node.id in values:
                return ast.copy_location(ast.Constant(values[node.id]),node)
            return node
    tree = ast.fix_missing_locations(Constants().visit(tree))
    function_names = [n.name for n in tree.body]
    assert len(function_names) == len(set(function_names))
    return ast.unparse(tree) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    program = document(source_program(),"native_wheel_collection")
    raw = render_assembly(program).encode()
    path = ROOT/"examples/hia_bootstrap/native_wheel_collection.hepta"
    if args.check:
        assert path.read_bytes() == raw
    else:
        path.write_bytes(raw)
    print(path,len(raw),sha256(raw).hexdigest(),flush=True)

if __name__ == "__main__":
    main()
