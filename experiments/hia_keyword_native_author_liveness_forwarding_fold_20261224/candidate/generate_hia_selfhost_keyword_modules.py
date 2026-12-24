"""Author separate immutable-keyword initializer and semantic compiler images.

Python is only an authoring aid. Successor compilation consumes the generated
HIA sources. The HIA packer writes a fixed adapter with exactly two native calls.
"""
from __future__ import annotations
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as legacy
from tools.hia_selfhost_limits import MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 1 << 20
TABLE_START = 1016592
HEADER_BYTES, BUCKET_COUNT, BUCKET_BYTES = 64, 33, 16
KEYWORD_LIMIT, RECORD_BYTES, RECORD_COUNT = 32, 48, 103
RECORD_START = TABLE_START + HEADER_BYTES + BUCKET_COUNT * BUCKET_BYTES
TABLE_BYTES = HEADER_BYTES + BUCKET_COUNT * BUCKET_BYTES + RECORD_COUNT * RECORD_BYTES
TABLE_END = TABLE_START + TABLE_BYTES
TABLE_MAGIC = int.from_bytes(b"HIAKWT01", "little")
FRAME_MAGIC = int.from_bytes(b"HIAKWB01", "little")
LAYOUT_VERSION = 1
SOURCE_PATHS = {
    "initializer": "examples/hia_bootstrap/selfhost_keyword_table.hepta",
    "semantic": "examples/hia_bootstrap/selfhost_keyword_core.hepta",
    "packer": "examples/hia_bootstrap/selfhost_keyword_bundle_packer.hepta",
}
HEADER_WORDS = (TABLE_MAGIC, LAYOUT_VERSION, TABLE_START, TABLE_END,
                BUCKET_COUNT, RECORD_COUNT, RECORD_BYTES, KEYWORD_LIMIT)
WORKSPACE_REGIONS = (
    ("function_records",4096,128*320), ("block_records",45056,1536*320),
    ("SSA_records",536576,2048*16), ("argument_vector",569344,1024),
    ("relative_relocations",570368,12000*24), ("call_graph",858368,128*128),
    ("call_marks",874752,128*8), ("capability_records",875776,2048*24),
    ("loan_pending",924928,1536), ("loan_scratch",926464,16),
    ("loan_queue",926480,2048), ("formal_origins",928528,2048),
    ("block_origins",930576,1536*16), ("SSA_names",955152,2048*24),
    ("block_names",1004304,256*24), ("explicit_exports",1010448,128*48),
    ("scalar_literal_values",legacy.LITERAL_VALUES,2048*8),
    ("scalar_literal_flags",legacy.LITERAL_FLAGS,2048),
    ("last_RAX_value",legacy.RAX_VALUE,8), ("last_RAX_position",legacy.RAX_POSITION,8),
    ("schema_version",legacy.SCHEMA_STATE,8),
)


def table_bytes():
    words = legacy.W
    if len(words) != RECORD_COUNT or set(words.values()) != set(range(300,403)):
        raise ValueError("explicit keyword-table v1 inventory changed")
    if TABLE_BYTES != 5536 or TABLE_END != 1022128 or TABLE_END > LIMIT:
        raise ValueError("keyword table exceeds unchanged workspace layout")
    if any(start < 0 or start + size > LIMIT or
           (start < TABLE_END and start + size > TABLE_START)
           for _,start,size in WORKSPACE_REGIONS):
        raise ValueError("maximal workspace region overlaps keyword table")
    data = bytearray(TABLE_BYTES)
    struct.pack_into("<8Q", data, 0, *HEADER_WORDS)
    cursor = RECORD_START
    for size in range(BUCKET_COUNT):
        members = [(word,token) for word,token in words.items() if len(word.encode("ascii")) == size]
        struct.pack_into("<2Q",data,HEADER_BYTES+size*BUCKET_BYTES,cursor,len(members))
        for word,token in members:
            raw = word.encode("ascii")
            if not 0 < len(raw) <= KEYWORD_LIMIT or b"\0" in raw:
                raise ValueError("keyword violates unchanged 32-byte ASCII policy")
            struct.pack_into("<2Q",data,cursor-TABLE_START,size,token)
            data[cursor-TABLE_START+16:cursor-TABLE_START+RECORD_BYTES] = raw.ljust(32,b"\0")
            cursor += RECORD_BYTES
    if cursor != TABLE_END:
        raise ValueError("keyword table has wrong exact extent")
    return bytes(data)


WORD_HELPERS = '''
def read_word(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def put_word(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0

def put_four(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 4:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0
'''


def initializer_source():
    data = table_bytes()
    values = [(TABLE_START+i,struct.unpack_from("<Q",data,i)[0]) for i in range(8,len(data),8)]
    chunks = [values[i:i+128] for i in range(0,len(values),128)]
    lines = ["def initialize(s:readbuf, o:mutbuf, w:mutbuf) -> u32:",
             f"    if length(w) < {LIMIT}:", "        return 4294967294",
             f"    put_word(w, {TABLE_START}, 0)"]
    lines += [f"    chunk_{i}(w)" for i in range(len(chunks))]
    lines += [f"    put_word(w, {TABLE_START}, {TABLE_MAGIC})",f"    return {TABLE_BYTES}",""]
    for index,chunk in enumerate(chunks):
        lines += [f"def chunk_{index}(w:mutbuf) -> u64:"]
        lines += [f"    put_word(w, {at}, {value})" for at,value in chunk]
        lines += ["    return 0",""]
    writer = next(n for n in ast.parse(WORD_HELPERS).body if n.name=="put_word")
    return "\n".join(lines)+"\n"+ast.unparse(writer)+"\n"


def keyword_source():
    return f'''
def keyword(s:readbuf, w:mutbuf, begin:u64, size:u64) -> u64:
    if size > 32:
        return 0
    a = 0
    b = 0
    c = 0
    d = 0
    i = 0
    value = 0
    while i < size:
        value = byte(s, begin + i)
        if i < 8:
            a = a | (value << (i * 8))
        else:
            if i < 16:
                b = b | (value << ((i - 8) * 8))
            else:
                if i < 24:
                    c = c | (value << ((i - 16) * 8))
                else:
                    d = d | (value << ((i - 24) * 8))
        i = i + 1
    bucket = {TABLE_START+HEADER_BYTES} + size * {BUCKET_BYTES}
    at = get(w, bucket)
    count = get(w, bucket + 8)
    i = 0
    while i < count:
        if get(w, at) == size:
            if get(w, at + 16) == a:
                if get(w, at + 24) == b:
                    if get(w, at + 32) == c:
                        if get(w, at + 40) == d:
                            return get(w, at + 8)
        at = at + {RECORD_BYTES}
        i = i + 1
    return 0
'''


def initialization_guard():
    comparisons = "\n".join(
        f"keyword_bad = keyword_bad | choose(get(w, {TABLE_START+i*8}) != {v}, 1, 0)"
        for i,v in enumerate(HEADER_WORDS))
    return f'''
keyword_bad = 0
{comparisons}
if keyword_bad != 0:
    return 4294967295
keyword_size = 0
keyword_cursor = {RECORD_START}
keyword_count = 0
keyword_record = 0
while keyword_size < {BUCKET_COUNT}:
    if get(w, {TABLE_START+HEADER_BYTES} + keyword_size * {BUCKET_BYTES}) != keyword_cursor:
        return 4294967295
    keyword_count = get(w, {TABLE_START+HEADER_BYTES+8} + keyword_size * {BUCKET_BYTES})
    if keyword_count > {RECORD_COUNT}:
        return 4294967295
    if keyword_cursor + keyword_count * {RECORD_BYTES} > {TABLE_END}:
        return 4294967295
    keyword_record = 0
    while keyword_record < keyword_count:
        keyword_bad = choose(get(w, keyword_cursor) != keyword_size, 1, 0)
        keyword_bad = keyword_bad | choose(get(w, keyword_cursor + 8) < 300, 1, 0)
        keyword_bad = keyword_bad | choose(get(w, keyword_cursor + 8) > 402, 1, 0)
        if keyword_bad != 0:
            return 4294967295
        keyword_cursor = keyword_cursor + {RECORD_BYTES}
        keyword_record = keyword_record + 1
    keyword_size = keyword_size + 1
if keyword_cursor != {TABLE_END}:
    return 4294967295
'''


def semantic_nodes():
    nodes = ast.parse(legacy.source_program()).body
    index = next(i for i,n in enumerate(nodes) if n.name=="keyword")
    if index != 33:
        raise ValueError("review required: keyword identity moved")
    nodes[index] = ast.parse(keyword_source()).body[0]
    scanner = next(n for n in nodes if n.name=="next_token")
    calls = [n for n in ast.walk(scanner) if isinstance(n,ast.Call)
             and isinstance(n.func,ast.Name) and n.func.id=="keyword"]
    if len(calls)!=1 or len(calls[0].args)!=3:
        raise ValueError("review required: keyword call site changed")
    calls[0].args.insert(1,ast.Name(id="w",ctx=ast.Load()))
    other = [n for fn in nodes if fn.name not in ("keyword","next_token") for n in ast.walk(fn)
             if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="keyword"]
    if other:
        raise ValueError("review required: additional keyword caller")
    entry = nodes[0]
    if entry.name!="compile" or not (isinstance(entry.body[5],ast.Expr)
            and isinstance(entry.body[5].value,ast.Call) and entry.body[5].value.func.id=="fill_range"):
        raise ValueError("review required: original length checks changed")
    # Preserve original length checks before table reads, and all original
    # scanner/state initialization and CFG replay after this initialization guard.
    entry.body[5:5] = ast.parse(initialization_guard()).body
    return nodes


def lower(nodes,module):
    names = {n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures = {n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total = legacy.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        b = legacy.Builder(node,names,signatures,total)
        b.statements(node.body)
        functions.append({"name":names[node.name],"params":[b.param(v) for v in b.params],
                          "returns":[b.returns],"effects":["read","write","trap"],
                          "entry":"b0","blocks":b.blocks})
    return legacy.fold_authoring_constants(legacy.compact_authoring_cfg(
        {"schema":legacy.AUTHORING_SCHEMA,"module":module,"functions":functions}))


def adapter_template():
    """Fixed SysV entry: disjoint buffers, one scratch clear, two native calls."""
    code,labels,branches,holes = bytearray(),{},[],{}
    def emit(value): code.extend(bytes.fromhex(value))
    def word(value): code.extend(struct.pack("<I",value))
    def branch(op,target):
        emit(op); branches.append((len(code),target)); word(0)
    def label(name): labels[name]=len(code)
    def restore():
        emit("48 8b 7d f8 48 8b 75 f0 48 8b 55 e8 48 8b 4d e0 4c 8b 45 d8 4c 8b 4d d0")
    emit("55 48 89 e5 48 83 ec 60")
    emit("48 89 7d f8 48 89 75 f0 48 89 55 e8 48 89 4d e0 4c 89 45 d8 4c 89 4d d0")
    emit("49 81 f9"); word(LIMIT); branch("0f 82","space")
    emit("48 81 fe"); word(LIMIT); branch("0f 87","invalid")
    emit("48 81 f9"); word(LIMIT); branch("0f 87","space")
    ranges=((0xf8,0xf0,0xc8),(0xe8,0xe0,0xc0),(0xd8,0xd0,0xb8))
    for begin,size,end in ranges:
        emit(f"48 8b 45 {begin:02x} 4c 8b 55 {size:02x} 4c 01 d0")
        branch("0f 82","invalid")
        emit(f"48 89 45 {end:02x}")
    for index,(left,right) in enumerate(((0,1),(0,2),(1,2))):
        a,b=ranges[left],ranges[right]
        target=f"disjoint_{index}"
        for row in (a,b):
            emit(f"48 8b 45 {row[1]:02x} 48 85 c0"); branch("0f 84",target)
        emit(f"48 8b 45 {a[2]:02x} 48 3b 45 {b[0]:02x}"); branch("0f 86",target)
        emit(f"48 8b 45 {b[2]:02x} 48 3b 45 {a[0]:02x}"); branch("0f 87","invalid")
        label(target)
    emit("48 8b 7d d8 31 c0 b9"); word(LIMIT); emit("fc f3 aa")
    restore(); emit("e8"); holes["initializer"]=len(code); word(0)
    emit("3d"); word(TABLE_BYTES); branch("0f 85","invalid")
    restore(); emit("e8"); holes["semantic"]=len(code); word(0)
    emit("c9 c3")
    label("invalid"); emit("b8"); word(0xffffffff); emit("c9 c3")
    label("space"); emit("b8"); word(0xfffffffe); emit("c9 c3")
    for at,target in branches:
        struct.pack_into("<i",code,at,labels[target]-at-4)
    return bytes(code),holes


def packer_source():
    from tools.hia_selfhost_keyword_delivery import delivery_packer_source
    return delivery_packer_source(*adapter_template())


def document(component):
    if component=="initializer":
        return lower(ast.parse(initializer_source()).body,"selfhost_keyword_table")
    if component=="semantic":
        return lower(semantic_nodes(),"selfhost_keyword_core")
    if component=="packer":
        return lower(ast.parse(packer_source()).body,"selfhost_keyword_bundle_packer")
    raise ValueError("unknown keyword component")


def counts(doc):
    rows=[]
    for fn in doc["functions"]:
        names={p["name"] for b in fn["blocks"] for p in b["params"]}
        names.update(p["name"] for b in fn["blocks"] for op in b["ops"] for p in op["out"])
        rows.append({"function":fn["name"],"SSA_names":len(names),"blocks":len(fn["blocks"]),
                     "instructions":sum(len(b["ops"]) for b in fn["blocks"])})
    return {"functions":len(rows),"blocks":sum(r["blocks"] for r in rows),
            "instructions":sum(r["instructions"] for r in rows),
            "maximum_SSA_names_per_function":max(r["SSA_names"] for r in rows),
            "per_function":rows}


def generate(check=False):
    result={}
    for component,path in SOURCE_PATHS.items():
        doc=document(component); inventory=counts(doc)
        if (inventory["functions"]>MAX_FUNCTIONS or inventory["blocks"]>MAX_BLOCKS
                or inventory["instructions"]>MAX_INSTRUCTIONS
                or inventory["maximum_SSA_names_per_function"]>2048
                or any(r["blocks"]>256 for r in inventory["per_function"])):
            raise ValueError(f"{component} exceeds unchanged limits: {inventory}")
        raw=render_assembly(doc).encode(); target=ROOT/path
        if check:
            if target.read_bytes()!=raw:
                raise ValueError("generated component differs: "+path)
        else:
            target.write_bytes(raw)
        result[component]={"path":path,"source_sha256":sha256(raw).hexdigest(),
                           "source_bytes":len(raw),**inventory}
    result["table"]={"start":TABLE_START,"end":TABLE_END,"bytes":TABLE_BYTES,
                     "keyword_count":RECORD_COUNT,"length_policy":KEYWORD_LIMIT,
                     "table_sha256":sha256(table_bytes()).hexdigest()}
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--report",type=Path)
    args=parser.parse_args(); result=generate(args.check)
    if args.report:
        args.report.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps({key:{k:v for k,v in value.items() if k!="per_function"}
                      for key,value in result.items()},sort_keys=True))



def lower_native_liveness_fold(nodes,module,*,liveness_manifest,liveness_manifest_sha256,
        fold_manifest,fold_manifest_sha256):
    """Explicit developer author route only; original lower() is unchanged."""
    from hepta.hia_author_liveness_native import _admit as admit_liveness
    from hepta.hia_author_constant_fold_native import _admit as admit_fold, fold_authoring_constants_native
    admit_liveness(liveness_manifest,liveness_manifest_sha256)
    admit_fold(fold_manifest,fold_manifest_sha256)
    names = {n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures = {n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total = legacy.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        b = legacy.Builder(node,names,signatures,total)
        b.statements(node.body)
        functions.append({"name":names[node.name],"params":[b.param(v) for v in b.params],
                          "returns":[b.returns],"effects":["read","write","trap"],
                          "entry":"b0","blocks":b.blocks})
    raw = {"schema":legacy.AUTHORING_SCHEMA,"module":module,"functions":functions}
    receipts=[]
    compact=legacy.compact_authoring_cfg(raw,liveness_manifest=liveness_manifest,
        liveness_manifest_sha256=liveness_manifest_sha256,_liveness_receipts=receipts)
    folded,fold_receipt=fold_authoring_constants_native(compact,manifest=fold_manifest,
        manifest_sha256=fold_manifest_sha256)
    return folded,tuple(receipts),fold_receipt


def document_native_liveness_fold(component,*,liveness_manifest,liveness_manifest_sha256,
        fold_manifest,fold_manifest_sha256):
    """Fixed author component inventory only, never ordinary document()."""
    if component=="initializer":
        nodes,module=ast.parse(initializer_source()).body,"selfhost_keyword_table"
    elif component=="semantic":
        nodes,module=semantic_nodes(),"selfhost_keyword_core"
    elif component=="packer":
        nodes,module=ast.parse(packer_source()).body,"selfhost_keyword_bundle_packer"
    else:
        raise ValueError("unknown keyword component")
    return lower_native_liveness_fold(nodes,module,liveness_manifest=liveness_manifest,
        liveness_manifest_sha256=liveness_manifest_sha256,fold_manifest=fold_manifest,
        fold_manifest_sha256=fold_manifest_sha256)


def generate_native_liveness_fold(*,root,liveness_manifest,liveness_manifest_sha256,
        fold_manifest,fold_manifest_sha256):
    """Explicit read-only exact-source developer check with actual native receipts."""
    result={};sources={};receipts={}
    for component,path in SOURCE_PATHS.items():
        doc,live,fold=document_native_liveness_fold(component,liveness_manifest=liveness_manifest,
            liveness_manifest_sha256=liveness_manifest_sha256,fold_manifest=fold_manifest,
            fold_manifest_sha256=fold_manifest_sha256)
        inventory=counts(doc)
        if (inventory["functions"]>MAX_FUNCTIONS or inventory["blocks"]>MAX_BLOCKS
                or inventory["instructions"]>MAX_INSTRUCTIONS
                or inventory["maximum_SSA_names_per_function"]>2048
                or any(r["blocks"]>256 for r in inventory["per_function"])):
            raise ValueError(f"{component} exceeds unchanged limits: {inventory}")
        raw=render_assembly(doc).encode();target=Path(root)/path
        if target.read_bytes()!=raw:
            raise ValueError("generated component differs: "+path)
        result[component]={"path":path,"source_sha256":sha256(raw).hexdigest(),
                           "source_bytes":len(raw),**inventory}
        sources[component]=raw;receipts[component]={"liveness":live,"fold":fold}
    result["table"]={"start":TABLE_START,"end":TABLE_END,"bytes":TABLE_BYTES,
                     "keyword_count":RECORD_COUNT,"length_policy":KEYWORD_LIMIT,
                     "table_sha256":sha256(table_bytes()).hexdigest()}
    return result,sources,receipts


def lower_native_liveness_forwarding_fold(nodes,module,*,liveness_manifest,liveness_manifest_sha256,
        forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256):
    """Explicit developer author route only; original lower() is unchanged."""
    from hepta.hia_author_liveness_native import _admit as admit_liveness
    from hepta.hia_author_forwarding_native import compact_authoring_cfg_native_forwarding, _admit as admit_forward
    from hepta.hia_author_constant_fold_native import _admit as admit_fold, fold_authoring_constants_native
    admit_liveness(liveness_manifest,liveness_manifest_sha256)
    admit_forward(forward_manifest,forward_manifest_sha256)
    admit_fold(fold_manifest,fold_manifest_sha256)
    names = {n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures = {n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total = legacy.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        b = legacy.Builder(node,names,signatures,total)
        b.statements(node.body)
        functions.append({"name":names[node.name],"params":[b.param(v) for v in b.params],
                          "returns":[b.returns],"effects":["read","write","trap"],
                          "entry":"b0","blocks":b.blocks})
    raw = {"schema":legacy.AUTHORING_SCHEMA,"module":module,"functions":functions}
    compact,receipts,forward_receipt=compact_authoring_cfg_native_forwarding(raw,liveness_manifest=liveness_manifest,
        liveness_manifest_sha256=liveness_manifest_sha256,forward_manifest=forward_manifest,
        forward_manifest_sha256=forward_manifest_sha256)
    folded,fold_receipt=fold_authoring_constants_native(compact,manifest=fold_manifest,
        manifest_sha256=fold_manifest_sha256)
    return folded,tuple(receipts),forward_receipt,fold_receipt


def document_native_liveness_forwarding_fold(component,*,liveness_manifest,liveness_manifest_sha256,
        forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256):
    """Fixed author component inventory only, never ordinary document()."""
    if component=="initializer":
        nodes,module=ast.parse(initializer_source()).body,"selfhost_keyword_table"
    elif component=="semantic":
        nodes,module=semantic_nodes(),"selfhost_keyword_core"
    elif component=="packer":
        nodes,module=ast.parse(packer_source()).body,"selfhost_keyword_bundle_packer"
    else:
        raise ValueError("unknown keyword component")
    return lower_native_liveness_forwarding_fold(nodes,module,liveness_manifest=liveness_manifest,
        liveness_manifest_sha256=liveness_manifest_sha256,forward_manifest=forward_manifest,
        forward_manifest_sha256=forward_manifest_sha256,fold_manifest=fold_manifest,
        fold_manifest_sha256=fold_manifest_sha256)


def generate_native_liveness_forwarding_fold(*,root,liveness_manifest,liveness_manifest_sha256,
        forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256):
    """Explicit read-only exact-source developer check with actual native receipts."""
    result={};sources={};receipts={}
    for component,path in SOURCE_PATHS.items():
        doc,live,forwarding,fold=document_native_liveness_forwarding_fold(component,liveness_manifest=liveness_manifest,
            liveness_manifest_sha256=liveness_manifest_sha256,forward_manifest=forward_manifest,
        forward_manifest_sha256=forward_manifest_sha256,fold_manifest=fold_manifest,
            fold_manifest_sha256=fold_manifest_sha256)
        inventory=counts(doc)
        if (inventory["functions"]>MAX_FUNCTIONS or inventory["blocks"]>MAX_BLOCKS
                or inventory["instructions"]>MAX_INSTRUCTIONS
                or inventory["maximum_SSA_names_per_function"]>2048
                or any(r["blocks"]>256 for r in inventory["per_function"])):
            raise ValueError(f"{component} exceeds unchanged limits: {inventory}")
        raw=render_assembly(doc).encode();target=Path(root)/path
        if target.read_bytes()!=raw:
            raise ValueError("generated component differs: "+path)
        result[component]={"path":path,"source_sha256":sha256(raw).hexdigest(),
                           "source_bytes":len(raw),**inventory}
        sources[component]=raw;receipts[component]={"liveness":live,"forwarding":forwarding,"fold":fold}
    result["table"]={"start":TABLE_START,"end":TABLE_END,"bytes":TABLE_BYTES,
                     "keyword_count":RECORD_COUNT,"length_policy":KEYWORD_LIMIT,
                     "table_sha256":sha256(table_bytes()).hexdigest()}
    return result,sources,receipts

if __name__=="__main__":
    main()
